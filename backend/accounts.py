"""账号注册、用户目录与管理员创建。

注册只产生 student，角色不取自请求体；用户目录只给管理员，且只返回公开字段。
app 在静态挂载前 include_router，这里对 app 的依赖一律在端点内部导入，避免循环。
"""

import json
import re
import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from .db import connection

router = APIRouter()

USERNAME = re.compile(r"[A-Za-z0-9_.-]{1,64}")
PASSWORD_MIN, PASSWORD_MAX = 8, 128
NAME_MAX = 64


def _current_user(request: Request):
    from .app import current_user
    return current_user(request)


def _username(value):
    text = (value or "").strip()
    if not text:
        raise ValueError("请填写用户名")
    if not USERNAME.fullmatch(text):
        raise ValueError("用户名只能使用字母、数字、下划线、短横线和点，长度 1-64")
    return text


def _text(value, label):
    text = (value or "").strip()
    if not text:
        raise ValueError(f"请填写{label}")
    if len(text) > NAME_MAX:
        raise ValueError(f"{label}不能超过 {NAME_MAX} 个字符")
    return text


def _password(value):
    if not PASSWORD_MIN <= len(value or "") <= PASSWORD_MAX:
        raise ValueError(f"密码长度需在 {PASSWORD_MIN}-{PASSWORD_MAX} 之间")
    return value


def _escape(value):
    """转义 LIKE 的通配符，让搜索词按字面匹配。"""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


UNASSIGNED = "__unassigned"


def _query_users(db, group_name=None, search=None):
    """名录与导出共用的查询：只取学生，筛选规则只写在这里一处。"""
    clauses, params = ["role = 'student'"], []
    # 未传或空串按「全部」处理；__unassigned 单独筛未分组的账号。
    group = (group_name or "").strip()
    if group == UNASSIGNED:
        clauses.append("(group_name = '' OR group_name IS NULL)")
    elif group:
        clauses.append("group_name = ?")
        params.append(group)
    keyword = (search or "").strip()
    if keyword:
        pattern = "%" + _escape(keyword) + "%"
        clauses.append(r"(id LIKE ? ESCAPE '\' OR display_name LIKE ? ESCAPE '\')")
        params += [pattern, pattern]
    rows = db.execute("SELECT id, display_name, group_name FROM users WHERE "
                      + " AND ".join(clauses) + " ORDER BY group_name, id", params).fetchall()
    return [dict(row) for row in rows]


class Register(BaseModel):
    username: str = ""
    display_name: str = ""
    password: str = ""
    group_name: str = ""


@router.post("/api/register", status_code=201)
def register(body: Register):
    from .app import password_hash
    username = _username(body.username)
    display_name = _text(body.display_name, "姓名")
    group_name = _text(body.group_name, "班级或小组")
    password = _password(body.password)
    # 角色写死为 student：请求体里带什么都不会被采纳。
    with connection() as db:
        try:
            db.execute("INSERT INTO users (id, role, password, display_name, group_name) "
                       "VALUES (?, 'student', ?, ?, ?)",
                       (username, password_hash(password), display_name, group_name))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "用户名已被占用") from exc
    return {"id": username, "display_name": display_name, "group_name": group_name}


@router.get("/api/users")
def users(group_name: str | None = Query(None), search: str | None = Query(None),
          user=Depends(_current_user)):
    from .app import require
    require(user, ["admin"])
    with connection() as db:
        return _query_users(db, group_name, search)


class AdministratorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = ""
    display_name: str = ""
    password: str = ""
    group_name: str = ""


@router.get("/api/admin-accounts")
def administrators(user=Depends(_current_user)):
    from .app import require
    require(user, ["admin"])
    with connection() as db:
        return [dict(row) for row in db.execute(
            "SELECT id,display_name,group_name FROM users WHERE role='admin' ORDER BY id"
        ).fetchall()]


@router.post("/api/admin-accounts", status_code=201)
def create_administrator(body: AdministratorCreate, user=Depends(_current_user)):
    from .app import password_hash, require
    require(user, ["admin"])
    username = _username(body.username)
    display_name = _text(body.display_name, "管理员姓名")
    group_name = body.group_name.strip()
    if group_name:
        group_name = _text(group_name, "部门或小组")
    password = _password(body.password)
    with connection() as db:
        try:
            db.execute("INSERT INTO users (id,role,password,display_name,group_name) "
                       "VALUES (?, 'admin', ?, ?, ?)",
                       (username, password_hash(password), display_name, group_name))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "用户名已被占用，请换一个新账号") from exc
    return {"id": username, "display_name": display_name, "group_name": group_name}


@router.get("/api/users/export")
def export_users(group_name: str | None = Query(None), search: str | None = Query(None),
                 user=Depends(_current_user)):
    from .app import require
    from .documents import export_xlsx
    require(user, ["admin"])
    with connection() as db:
        rows = _query_users(db, group_name, search)
    sheet = [["用户编号", "姓名", "班级/小组"]]
    sheet += [[row["id"], row["display_name"], row["group_name"]] for row in rows]
    return Response(export_xlsx(sheet),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="users.xlsx"'})


class AccountChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=0)


class NameChange(AccountChange):
    display_name: str


class PasswordChange(AccountChange):
    password: str


class AccountDelete(AccountChange):
    confirmation: Literal["删除用户"]


def _managed_account(db, identity, user, revision=None):
    from .app import require
    require(user, ["admin"])
    row = db.execute("SELECT id,role,display_name,group_name,account_revision FROM users WHERE id=?", (identity,)).fetchone()
    if row is None:
        raise HTTPException(404, "用户不存在")
    if row["role"] != "student":
        raise HTTPException(403, "此入口仅管理普通用户账号")
    if revision is not None and row["account_revision"] != revision:
        raise HTTPException(409, "用户信息已变化，请刷新后操作")
    return {key: row[key] for key in ("id", "display_name", "group_name", "account_revision")}


@router.get("/api/users/{identity}")
@router.get("/api/user-account")
def account_detail(identity: str, user=Depends(_current_user)):
    with connection() as db:
        return _managed_account(db, identity, user)


@router.patch("/api/users/{identity}")
@router.patch("/api/user-account")
def rename_account(identity: str, body: NameChange, user=Depends(_current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        _managed_account(db, identity, user, body.expected_revision)
        name = _text(body.display_name, "姓名")
        db.execute("UPDATE users SET display_name=?,account_revision=account_revision+1 WHERE id=?", (name, identity))
        # Update directory copies, never rewrite imported Excel evidence.
        for task in db.execute("SELECT id,roster FROM tasks WHERE collection_mode='files'").fetchall():
            roster = json.loads(task["roster"])
            if any(row.get("学号") == identity for row in roster):
                for row in roster:
                    if row.get("学号") == identity:
                        row["姓名"] = name
                db.execute("UPDATE tasks SET roster=?,files_revision=files_revision+1 WHERE id=?",
                           (json.dumps(roster, ensure_ascii=False), task["id"]))
    return {"id": identity, "display_name": name, "account_revision": body.expected_revision + 1}


@router.post("/api/users/{identity}/password")
@router.post("/api/user-account/password")
def reset_password(identity: str, body: PasswordChange, user=Depends(_current_user)):
    from .app import password_hash
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        _managed_account(db, identity, user, body.expected_revision)
        hashed = password_hash(_password(body.password))
        db.execute("UPDATE users SET password=?,account_revision=account_revision+1 WHERE id=?", (hashed, identity))
        db.execute("DELETE FROM sessions WHERE user_id=?", (identity,))
    return {"id": identity, "account_revision": body.expected_revision + 1}


@router.delete("/api/users/{identity}")
@router.delete("/api/user-account")
def delete_account(identity: str, body: AccountDelete, user=Depends(_current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        _managed_account(db, identity, user, body.expected_revision)
        if db.execute("SELECT 1 FROM tasks WHERE owner=?", (identity,)).fetchone():
            raise HTTPException(409, "此账号仍拥有管理任务，请先移交任务")
        reviewed_tasks = {row[0] for row in db.execute(
            "SELECT DISTINCT s.task_id FROM reviews r JOIN submissions s ON s.id=r.submission_id WHERE r.actor=?", (identity,))}
        for task in db.execute("SELECT * FROM tasks").fetchall():
            roster = json.loads(task["roster"])
            remaining = [row for row in roster if row.get("学号") != identity]
            assigned = identity in (task["initial_reviewer_id"], task["final_reviewer_id"])
            # A deleted approver cannot leave an in-progress review stuck at a
            # stage whose reviewer or approval evidence no longer exists.
            handover = assigned or task["id"] in reviewed_tasks
            if len(remaining) != len(roster) or handover:
                db.execute("UPDATE tasks SET roster=?,files_revision=files_revision+1,publication_revision=publication_revision+1 WHERE id=?",
                           (json.dumps(remaining, ensure_ascii=False), task["id"]))
            if handover:
                db.execute("UPDATE tasks SET review_mode='admin',initial_reviewer_id=NULL,final_reviewer_id=NULL,"
                           "review_revision=review_revision+1 WHERE id=?", (task["id"],))
                db.execute("UPDATE submissions SET status='pending_admin' WHERE task_id=? AND status IN "
                           "('pending_admin','pending_initial','pending_final')", (task["id"],))
        db.execute("DELETE FROM ai_checks WHERE user_id=? OR submission_id IN (SELECT id FROM submissions WHERE student_id=?)", (identity, identity))
        for table in ("bundle_checks", "user_files", "file_drafts", "sessions"):
            db.execute(f"DELETE FROM {table} WHERE user_id=?", (identity,))
        db.execute("DELETE FROM drafts WHERE student_id=?", (identity,))
        db.execute("DELETE FROM reviews WHERE actor=?", (identity,))
        for table in ("version_files", "reviews", "versions"):
            db.execute(f"DELETE FROM {table} WHERE submission_id IN (SELECT id FROM submissions WHERE student_id=?)", (identity,))
        db.execute("DELETE FROM submissions WHERE student_id=?", (identity,))
        db.execute("DELETE FROM review_config_history WHERE actor=?", (identity,))
        db.execute("DELETE FROM task_publication_history WHERE actor=?", (identity,))
        db.execute("DELETE FROM users WHERE id=?", (identity,))
    return {"deleted": identity}
