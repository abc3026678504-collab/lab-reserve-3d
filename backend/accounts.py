"""账号注册与用户目录。

注册只产生 student，角色不取自请求体；用户目录只给管理员，且只返回公开字段。
app 在静态挂载前 include_router，这里对 app 的依赖一律在端点内部导入，避免循环。
"""

import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel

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
