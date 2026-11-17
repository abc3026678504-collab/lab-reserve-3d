import hashlib
import hmac
import json
import secrets
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from io import BytesIO
from zipfile import ZipFile

from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel, Field, ConfigDict

from .db import connection, initialize, decode_task
from .uploads import prepare_submission
from .workflow import manages, inspects, review_stage, validate_reviewers
from .documents import (read_roster, template_fields, fill_template, read_fields,
                        compare_fields, export_xlsx, MAX_SIZE)


def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1)
    return salt + ":" + digest.hex()


def now():
    return datetime.now(timezone.utc).isoformat()


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(title="班审通业务接口", version="0.1.0", lifespan=lifespan)


@app.exception_handler(ValueError)
async def invalid_input(request, exc):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


def current_user(request: Request):
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    with connection() as db:
        row = db.execute(
            "SELECT users.id,users.role,users.display_name,users.group_name FROM sessions JOIN users ON users.id=sessions.user_id "
            "WHERE token=? AND expires>?", (token, time.time())).fetchone()
    if row is None:
        raise HTTPException(401, "请登录")
    return dict(row)


def require(user, roles):
    if user["role"] not in roles:
        raise HTTPException(403, "当前角色无此权限")


def task_for(db, task_id, user):
    row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "任务不存在")
    task = decode_task(row)
    if task["archived"]:
        raise HTTPException(404, "任务已移入已删除任务列表")
    if inspects(task, user):
        return task
    if user["role"] == "student":
        if not task["published"] or not any(r["学号"] == user["id"] for r in task["roster"]):
            raise HTTPException(404, "任务不存在")
    else:
        raise HTTPException(403, "未被指派处理此任务")
    return task


def submission_for(db, submission_id, user):
    row = db.execute("SELECT * FROM submissions WHERE id=?", (submission_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "提交不存在")
    task = task_for(db, row["task_id"], user)
    if not inspects(task, user) and row["student_id"] != user["id"]:
        raise HTTPException(404, "提交不存在")
    return dict(row)


async def read_upload(file):
    data = await file.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise HTTPException(413, "文件超过 10 MB")
    return data


class Login(BaseModel):
    username: str
    password: str


@app.post("/api/login")
def login(body: Login):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM users WHERE id=?", (body.username,)).fetchone()
        if row is None or not hmac.compare_digest(
                row["password"], password_hash(body.password, row["password"].split(":")[0])):
            raise HTTPException(401, "账号或密码错误")
        token = secrets.token_urlsafe(32)
        db.execute("INSERT INTO sessions VALUES(?,?,?)", (token, row["id"], time.time() + 28800))
    return {"token": token, "user": {"id": row["id"], "role": row["role"],
                                    "display_name": row["display_name"], "group_name": row["group_name"]}}


@app.get("/api/me")
def me(user=Depends(current_user)):
    with connection() as db:
        return {**user, "can_operate_tasks": can_operate_tasks(db, user)}


def can_operate_tasks(db, user):
    return user["role"] == "admin" or bool(db.execute(
        "SELECT 1 FROM tasks WHERE review_mode='two_stage' AND (initial_reviewer_id=? OR final_reviewer_id=?) LIMIT 1",
        (user["id"], user["id"])).fetchone())


@app.get("/api/tasks")
def tasks(archived: bool = False, user=Depends(current_user)):
    with connection() as db:
        if archived and not can_operate_tasks(db, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可查看已删除任务")
        result = []
        for row in db.execute("SELECT * FROM tasks"):
            task = decode_task(row)
            if bool(task["archived"]) != archived or (archived and not inspects(task, user)):
                continue
            if not inspects(task, user) and not (user["role"] == "student" and task["published"]
                    and any(r["学号"] == user["id"] for r in task["roster"])):
                continue
            result.append({"id": task["id"], "title": task["title"],
                           "requirements": task["requirements"], "published": bool(task["published"]),
                           "withdrawn": bool(task["withdrawn"]), "publication_revision": task["publication_revision"],
                           "archived": bool(task["archived"]), "can_manage": manages(task, user), "can_operate": inspects(task, user)})
    return result


@app.post("/api/tasks/preview")
async def preview(template: UploadFile = File(...), roster: UploadFile = File(...),
                  user=Depends(current_user)):
    require(user, ["admin"])
    fields = template_fields(await read_upload(template))
    headers, rows, issues = read_roster(await read_upload(roster))
    return {"fields": fields, "columns": headers, "rows": rows, "issues": issues,
            "suggestedMapping": {field: field for field in fields if field in headers}}


@app.post("/api/tasks", status_code=201)
async def create_task(title: str = Form(...), requirements: str = Form(""),
                      mapping: str = Form(...), template: UploadFile = File(...),
                      roster: UploadFile = File(...), user=Depends(current_user)):
    require(user, ["admin"])
    document = await read_upload(template)
    fields = template_fields(document)
    labels = read_fields(document)
    if any(field not in labels or labels[field] != "{{" + field + "}}" for field in fields):
        raise ValueError("模板需为两列表格，左侧字段名须与右侧占位符对应")
    headers, rows, issues = read_roster(await read_upload(roster))
    field_map = json.loads(mapping)
    if not isinstance(field_map, dict) or set(field_map) != set(fields):
        raise ValueError("每个模板字段必须有列映射")
    identity_fields = {"用户编号", "学号"} & set(fields)
    if not identity_fields:
        raise ValueError("模板必须包含用户编号或学号字段")
    identity_column = "用户编号" if "用户编号" in headers else "学号"
    if any(field_map[field] != identity_column for field in identity_fields):
        raise ValueError("身份字段必须映射到汇总表的用户编号或学号列")
    if any(column not in headers for column in field_map.values()):
        raise ValueError("映射引用了不存在的列")
    if any(issue.get("severity") != "warning" for issue in issues):
        raise HTTPException(422, {"message": "请修正汇总表后重试", "issues": issues})
    task_id = secrets.token_hex(12)
    with connection() as db:
        db.execute("INSERT INTO tasks(id,title,requirements,owner,template,mapping,roster,published) VALUES(?,?,?,?,?,?,?,0)",
                   (task_id, title, requirements, user["id"], document,
                    json.dumps(field_map, ensure_ascii=False), json.dumps(rows, ensure_ascii=False)))
        from .file_migration import migrate_files
        migrate_files(db)
    return {"id": task_id, "published": False}


class ReviewConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: str
    initial_reviewer_id: str | None = None
    final_reviewer_id: str | None = None
    expected_revision: int = Field(ge=0)


@app.get("/api/tasks/{task_id}/reviewers")
def reviewer_candidates(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        if not manages(task, user):
            raise HTTPException(403, "仅任务管理员可指派审核人")
        submitters = {r["学号"] for r in task["roster"]}
        return [dict(r) for r in db.execute("SELECT id,display_name,role FROM users ORDER BY id")
                if r["id"] not in submitters]


@app.put("/api/tasks/{task_id}/review-config")
def configure_review(task_id: str, body: ReviewConfig, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        if not manages(task, user):
            raise HTTPException(403, "仅任务管理员可修改审核方式")
        if task["review_revision"] != body.expected_revision:
            raise HTTPException(409, "审核配置已更新，请刷新")
        validate_reviewers(db, task, body.mode, body.initial_reviewer_id, body.final_reviewer_id)
        previous = {key: task[key] for key in ("review_mode", "initial_reviewer_id", "final_reviewer_id")}
        current = {"review_mode": body.mode, "initial_reviewer_id": body.initial_reviewer_id,
                   "final_reviewer_id": body.final_reviewer_id}
        if previous == current:
            return {**current, "review_revision": task["review_revision"]}
        db.execute("UPDATE tasks SET review_mode=?,initial_reviewer_id=?,final_reviewer_id=?,"
                   "review_revision=review_revision+1 WHERE id=?",
                   (body.mode, body.initial_reviewer_id, body.final_reviewer_id, task_id))
        if task["review_mode"] != body.mode:
            status = "pending_admin" if body.mode == "admin" else "pending_initial"
            db.execute("UPDATE submissions SET status=? WHERE task_id=? AND status IN "
                       "('pending_admin','pending_initial','pending_final')", (status, task_id))
        db.execute("INSERT INTO review_config_history(task_id,actor,previous,current,created) VALUES(?,?,?,?,?)",
                   (task_id, user["id"], json.dumps(previous), json.dumps(current), now()))
    return {**current, "review_revision": task["review_revision"] + 1}


class PublicationChange(BaseModel):
    expected_revision: int = Field(ge=0)


class TaskSettings(PublicationChange):
    title: str = Field(min_length=1, max_length=200)
    requirements: str = Field(max_length=10000)
    recipients: list[str] = Field(min_length=1)
    expected_files_revision: int = Field(ge=0)


@app.get("/api/tasks/{task_id}/recipient-options")
def recipient_options(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可编辑接收用户")
        return [dict(row) for row in db.execute("SELECT id,display_name,group_name FROM users WHERE role='student' ORDER BY group_name,id")]


@app.patch("/api/tasks/{task_id}/settings")
def edit_task_settings(task_id: str, body: TaskSettings, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可修改任务")
        if task["published"]:
            raise HTTPException(409, "请先撤回任务再修改")
        if task["publication_revision"] != body.expected_revision or task["files_revision"] != body.expected_files_revision:
            raise HTTPException(409, "任务已变化，请刷新后修改")
        if not body.title.strip() or len(set(body.recipients)) != len(body.recipients):
            raise ValueError("任务名称不能为空，接收用户不能重复")
        previous = {row['学号']: row for row in task['roster']}
        if task['collection_mode'] == 'structured' and set(body.recipients) != set(previous):
            raise ValueError('旧版结构化任务保留原汇总名单，请创建通用任务调整接收用户')
        roster = []
        for identity in body.recipients:
            person = db.execute("SELECT id,display_name,group_name FROM users WHERE id=? AND role='student'", (identity,)).fetchone()
            if person is None:
                raise ValueError("所选接收用户不存在，请刷新名录")
            roster.append(previous[identity] if task['collection_mode'] == 'structured' else
                          {'学号': identity, '用户编号': identity, '姓名': person['display_name'], '班级/小组': person['group_name']})
        validate_reviewers(db, {**task, 'roster': roster}, task['review_mode'], task['initial_reviewer_id'], task['final_reviewer_id'])
        db.execute("UPDATE tasks SET title=?,requirements=?,roster=?,files_revision=files_revision+1,publication_revision=publication_revision+1 WHERE id=?",
                   (body.title.strip(), body.requirements, json.dumps(roster, ensure_ascii=False), task_id))
    return {'published': False, 'publication_revision': body.expected_revision + 1, 'files_revision': body.expected_files_revision + 1}


@app.post("/api/tasks/{task_id}/publish")
def publish(task_id: str, body: PublicationChange | None = None, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可发布")
        if body and task["publication_revision"] != body.expected_revision:
            raise HTTPException(409, "任务发布状态已变化，请刷新")
        validate_reviewers(db, task, task["review_mode"], task["initial_reviewer_id"], task["final_reviewer_id"])
        registered = {r["id"] for r in db.execute("SELECT id FROM users WHERE role='student'")}
        missing = [r["学号"] for r in task["roster"] if r["学号"] not in registered]
        if missing:
            raise HTTPException(422, {"message": "用户账号未创建", "studentIds": missing})
        if not task["published"]:
            db.execute("UPDATE tasks SET published=1,withdrawn=0,publication_revision=publication_revision+1 WHERE id=?", (task_id,))
            db.execute("INSERT INTO task_publication_history(task_id,actor,action,revision,created) VALUES(?,?,?,?,?)",
                       (task_id, user["id"], "publish", task["publication_revision"] + 1, now()))
        current_revision = task["publication_revision"] + int(not task["published"])
    return {"published": True, "withdrawn": False, "publication_revision": current_revision}


@app.post("/api/tasks/{task_id}/withdraw")
def withdraw(task_id: str, body: PublicationChange, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可撤回任务")
        if task["publication_revision"] != body.expected_revision or not task["published"]:
            raise HTTPException(409, "任务已撤回或发布状态已变化，请刷新")
        db.execute("UPDATE tasks SET published=0,withdrawn=1,publication_revision=publication_revision+1 WHERE id=?", (task_id,))
        db.execute("INSERT INTO task_publication_history(task_id,actor,action,revision,created) VALUES(?,?,?,?,?)",
                   (task_id, user["id"], "withdraw", body.expected_revision + 1, now()))
    return {"published": False, "withdrawn": True, "publication_revision": body.expected_revision + 1}


@app.post("/api/tasks/{task_id}/delete")
def delete_task(task_id: str, body: PublicationChange, user=Depends(current_user)):
    return change_task_archive(task_id, body, user, True)


@app.post("/api/tasks/{task_id}/restore")
def restore_task(task_id: str, body: PublicationChange, user=Depends(current_user)):
    return change_task_archive(task_id, body, user, False)


def change_task_archive(task_id, body, user, archive):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "任务不存在")
        task = decode_task(row)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可删除或恢复任务")
        if task["publication_revision"] != body.expected_revision or bool(task["archived"]) == archive:
            raise HTTPException(409, "任务状态已变化，请刷新")
        db.execute("UPDATE tasks SET archived=?,published=0,withdrawn=1,publication_revision=publication_revision+1 WHERE id=?",
                   (int(archive), task_id))
        db.execute("INSERT INTO task_publication_history(task_id,actor,action,revision,created) VALUES(?,?,?,?,?)",
                   (task_id, user["id"], "delete" if archive else "restore", body.expected_revision + 1, now()))
    return {"archived": archive, "published": False, "withdrawn": True, "publication_revision": body.expected_revision + 1}


@app.get("/api/tasks/{task_id}")
def detail(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
    task.pop("template")
    task["can_operate"] = inspects(task, user)
    task["can_manage"] = manages(task, user)
    task["can_inspect"] = inspects(task, user)
    if not inspects(task, user):
        task["roster"] = [r for r in task["roster"] if r["学号"] == user["id"]]
    return task


@app.get("/api/tasks/{task_id}/template")
def download_template(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
    return Response(task["template"], media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": 'attachment; filename="template.docx"'})


def mapped_values(task, student_id):
    row = next((r for r in task["roster"] if r["学号"] == student_id), None)
    if row is None:
        raise HTTPException(404, "用户不在任务名单")
    return {field: row[column] for field, column in task["mapping"].items()}


@app.post("/api/tasks/{task_id}/generate")
def generate(task_id: str, user=Depends(current_user)):
    require(user, ["admin"])
    output, results = BytesIO(), []
    with connection() as db:
        task = task_for(db, task_id, user)
        if not manages(task, user):
            raise HTTPException(403, "仅任务管理员可批量生成")
    with ZipFile(output, "w") as archive:
        for index, row in enumerate(task["roster"], 1):
            try:
                document = fill_template(task["template"], mapped_values(task, row["学号"]))
                filename = f"student-{index:04d}.docx"
                archive.writestr(filename, document)
                results.append({"studentId": row["学号"], "file": filename, "status": "success"})
            except ValueError as exc:
                results.append({"studentId": row["学号"], "status": "failed", "error": str(exc)})
        archive.writestr("results.json", json.dumps(results, ensure_ascii=False, indent=2))
    return Response(output.getvalue(), media_type="application/zip",
                    headers={"Content-Disposition": 'attachment; filename="documents.zip"'})


@app.post("/api/tasks/{task_id}/precheck")
async def precheck(task_id: str, document: UploadFile = File(...), user=Depends(current_user)):
    require(user, ["student"])
    with connection() as db:
        task = task_for(db, task_id, user)
    data = prepare_submission(await read_upload(document), document.filename, task, user["id"])
    actual = read_fields(data)
    return {"issues": compare_fields(actual, mapped_values(task, user["id"])), "source": "rules"}


@app.post("/api/tasks/{task_id}/submissions")
async def submit(task_id: str, document: UploadFile = File(...),
                 expected_version: int = Form(0), user=Depends(current_user)):
    require(user, ["student"])
    data = await read_upload(document)
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        mapped_values(task, user["id"])
        data = prepare_submission(data, document.filename, task, user["id"])
        return persist_submission(db, task_id, user["id"], data, expected_version)


def persist_submission(db, task_id, user_id, data, expected_version):
    publication = db.execute("SELECT published,review_mode FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not publication["published"]:
        raise HTTPException(409, "任务未发布或已撤回，暂不能提交")
    mode = publication["review_mode"]
    status = "pending_admin" if mode == "admin" else "pending_initial"
    old = db.execute("SELECT * FROM submissions WHERE task_id=? AND student_id=?",
                     (task_id, user_id)).fetchone()
    if old and (old["status"] != "returned" or old["version"] != expected_version):
        raise HTTPException(409, "提交状态或版本已变化，请刷新")
    if not old and expected_version != 0:
        raise HTTPException(409, "提交版本不匹配")
    submission_id = old["id"] if old else secrets.token_hex(12)
    version = expected_version + 1
    if old:
        db.execute("UPDATE submissions SET status=?,version=? WHERE id=?",
                   (status, version, submission_id))
    else:
        db.execute("INSERT INTO submissions VALUES(?,?,?,?,?)",
                   (submission_id, task_id, user_id, status, version))
    db.execute("INSERT INTO versions VALUES(?,?,?,?)", (submission_id, version, data, now()))
    return {"id": submission_id, "version": version, "status": status}

@app.get("/api/tasks/{task_id}/submissions")
def submissions(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        rows = db.execute("SELECT * FROM submissions WHERE task_id=?", (task_id,)).fetchall()
    return [dict(row) for row in rows if inspects(task, user) or row["student_id"] == user["id"]]


@app.get("/api/submissions/{submission_id}")
def submission_detail(submission_id: str, user=Depends(current_user)):
    with connection() as db:
        item = submission_for(db, submission_id, user)
        item["versions"] = [dict(r) for r in db.execute(
            "SELECT version,created FROM versions WHERE submission_id=? ORDER BY version", (submission_id,))]
        for version in item["versions"]:
            version["files"] = [dict(r) for r in db.execute(
                "SELECT file_id,name,mime,length(document) AS size FROM version_files WHERE submission_id=? AND version=? ORDER BY file_id",
                (submission_id, version["version"]))]
            version["bundle"] = bool(version["files"])
        item["reviews"] = [dict(r) for r in db.execute(
            "SELECT * FROM reviews WHERE submission_id=? ORDER BY id", (submission_id,))]
        document = db.execute("SELECT document FROM versions WHERE submission_id=? AND version=?",
                              (submission_id, item["version"])).fetchone()["document"]
        task = task_for(db, item["task_id"], user)
        item["allowed_review_stage"] = review_stage(task, user, item["status"])
        item["review_revision"] = task["review_revision"]
        item["is_bundle"] = bool(item["versions"][-1]["bundle"])
        item["issues"] = [] if item["is_bundle"] else compare_fields(read_fields(document), mapped_values(task, item["student_id"]))
        check = db.execute("SELECT result,created FROM ai_checks WHERE submission_id=? AND version=? "
                           "ORDER BY id DESC LIMIT 1", (submission_id, item["version"])).fetchone()
        item["ai_check"] = {"result": json.loads(check["result"]), "created": check["created"]} if check else None
    return item


@app.get("/api/submissions/{submission_id}/versions/{version}")
def version_download(submission_id: str, version: int, user=Depends(current_user)):
    with connection() as db:
        submission_for(db, submission_id, user)
        row = db.execute("SELECT document FROM versions WHERE submission_id=? AND version=?",
                         (submission_id, version)).fetchone()
        if row is None:
            raise HTTPException(404, "版本不存在")
        bundle = db.execute("SELECT 1 FROM version_files WHERE submission_id=? AND version=? LIMIT 1", (submission_id, version)).fetchone()
    return Response(row["document"], media_type="application/zip" if bundle else "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="version-{version}.{"zip" if bundle else "docx"}"'})


class Review(BaseModel):
    expected_version: int = Field(ge=1)
    stage: str
    decision: str
    opinion: str = ""
    expected_review_revision: int = Field(default=0, ge=0)


@app.post("/api/submissions/{submission_id}/reviews")
def review(submission_id: str, body: Review, user=Depends(current_user)):
    if body.stage not in ["admin", "initial", "final"] or body.decision not in ["approve", "return"]:
        raise HTTPException(422, "审核阶段或决定无效")
    if body.decision == "return" and not body.opinion.strip():
        raise HTTPException(422, "退回必须填写意见")
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        item = submission_for(db, submission_id, user)
        task = task_for(db, item["task_id"], user)
        if not task["published"]:
            raise HTTPException(409, "任务已撤回，重新发布后可继续审核")
        expected_actor = task["owner"] if body.stage == "admin" else task[body.stage + "_reviewer_id"]
        if (user["id"] != expected_actor or user["id"] == item["student_id"]
                or (body.stage == "admin") != (task["review_mode"] == "admin")):
            raise HTTPException(403, "未被指派执行本阶段审核")
        if task["review_revision"] != body.expected_review_revision:
            raise HTTPException(409, "审核方式或指派人员已变化，请刷新")
        if body.stage == "final" and db.execute(
                "SELECT 1 FROM reviews WHERE submission_id=? AND version=? AND stage='initial' "
                "AND decision='approve' AND actor=?", (submission_id, item["version"], user["id"])).fetchone():
            raise HTTPException(403, "同一版本的初审与终审不能由同一人完成")
        if item["status"] != "pending_" + body.stage or item["version"] != body.expected_version:
            raise HTTPException(409, "审核状态或版本已变化")
        status = "returned" if body.decision == "return" else (
            "pending_final" if body.stage == "initial" else "approved")
        db.execute("UPDATE submissions SET status=? WHERE id=?", (status, submission_id))
        db.execute("INSERT INTO reviews(submission_id,version,actor,stage,decision,opinion,created) "
                   "VALUES(?,?,?,?,?,?,?)",
                   (submission_id, item["version"], user["id"], body.stage, body.decision, body.opinion, now()))
    return {"status": status, "version": item["version"]}


@app.get("/api/tasks/{task_id}/export")
def export(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "无权导出审核汇总")
        rows = [["用户编号", "审核状态", "版本", "审核意见"]]
        for student in task["roster"]:
            item = db.execute("SELECT * FROM submissions WHERE task_id=? AND student_id=?",
                              (task_id, student["学号"])).fetchone()
            opinions = [] if item is None else [
                r["opinion"] for r in db.execute("SELECT opinion FROM reviews WHERE submission_id=? ORDER BY id",
                                                (item["id"],))]
            rows.append([student["学号"], item["status"] if item else "unsubmitted",
                         item["version"] if item else 0, "\n".join(opinions)])
    return Response(export_xlsx(rows), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": 'attachment; filename="summary.xlsx"'})


@app.get("/health")
def health():
    return {"status": "ok"}

@app.put("/api/tasks/{task_id}/draft")
async def save_draft(task_id: str, document: UploadFile = File(...),
                     expected_revision: int = Form(0), user=Depends(current_user)):
    require(user, ["student"])
    data = await read_upload(document)
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        mapped_values(task, user["id"])
        data = prepare_submission(data, document.filename, task, user["id"])
        submission = db.execute("SELECT status FROM submissions WHERE task_id=? AND student_id=?",
                                (task_id, user["id"])).fetchone()
        if submission and submission["status"] != "returned":
            raise HTTPException(409, "当前提交处于审核中或已通过")
        draft = db.execute("SELECT revision FROM drafts WHERE task_id=? AND student_id=?",
                           (task_id, user["id"])).fetchone()
        revision = draft["revision"] if draft else 0
        if expected_revision != revision:
            raise HTTPException(409, "草稿已更新，请刷新")
        db.execute("INSERT INTO drafts(task_id,student_id,document,revision,updated) VALUES(?,?,?,?,?) "
                   "ON CONFLICT(task_id,student_id) DO UPDATE SET document=excluded.document,"
                   "revision=excluded.revision,updated=excluded.updated",
                   (task_id, user["id"], data, revision + 1, now()))
        from .file_migration import sync_legacy_draft
        sync_legacy_draft(db, task_id, user["id"], data, now())
    return {"revision": revision + 1, "status": "draft"}


@app.get("/api/tasks/{task_id}/draft")
def draft_info(task_id: str, user=Depends(current_user)):
    require(user, ["student"])
    with connection() as db:
        task_for(db, task_id, user)
        row = db.execute("SELECT revision,updated,reference IS NOT NULL AS has_reference "
                         "FROM drafts WHERE task_id=? AND student_id=?", (task_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "尚未保存草稿")
    return dict(row)


@app.get("/api/tasks/{task_id}/draft/document")
def draft_document(task_id: str, user=Depends(current_user)):
    require(user, ["student"])
    with connection() as db:
        task_for(db, task_id, user)
        row = db.execute("SELECT document FROM drafts WHERE task_id=? AND student_id=?",
                         (task_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "尚未保存草稿")
    return Response(row["document"], media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": 'attachment; filename="draft.docx"'})


@app.put("/api/tasks/{task_id}/draft/reference")
async def save_reference(task_id: str, reference: UploadFile = File(...),
                         user=Depends(current_user)):
    require(user, ["student"])
    data = await read_upload(reference)
    if (reference.filename or "").lower().endswith(".xlsx"):
        _, rows, issues = read_roster(data)
        if issues or len(rows) != 1 or rows[0]["学号"] != user["id"]:
            raise HTTPException(422, "个人参考表必须只包含本人一行有效数据")
        values = rows[0]
    else:
        values = read_fields(data)
        if values.get("用户编号", values.get("学号")) != user["id"]:
            raise HTTPException(422, "个人参考材料的用户编号必须与本人一致")
    with connection() as db:
        task_for(db, task_id, user)
        result = db.execute("UPDATE drafts SET reference=?,updated=? WHERE task_id=? AND student_id=?",
                            (json.dumps(values, ensure_ascii=False), now(), task_id, user["id"]))
        if result.rowcount != 1:
            raise HTTPException(409, "请先保存草稿")
    return {"fields": list(values), "saved": True}


class AIRequest(BaseModel):
    requirement: str = Field(min_length=1, max_length=2000)


@app.post("/api/tasks/{task_id}/draft/suggest")
async def draft_suggest(task_id: str, body: AIRequest, user=Depends(current_user)):
    from .ai import suggest
    require(user, ["student"])
    with connection() as db:
        task = task_for(db, task_id, user)
        draft = db.execute("SELECT * FROM drafts WHERE task_id=? AND student_id=?",
                           (task_id, user["id"])).fetchone()
        if draft is None:
            raise HTTPException(404, "尚未保存草稿")
        reference = json.loads(draft["reference"]) if draft["reference"] else mapped_values(task, user["id"])
    result = await suggest(body.requirement, read_fields(draft["document"]), reference)
    return {"revision": draft["revision"], **result}


class ConfirmChanges(BaseModel):
    expected_revision: int = Field(ge=1)
    changes: dict[str, str]
    font_size: int | None = Field(default=None, ge=8, le=24)


@app.post("/api/tasks/{task_id}/draft/apply")
def confirm_changes(task_id: str, body: ConfirmChanges, user=Depends(current_user)):
    from .documents import apply_changes
    require(user, ["student"])
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task_for(db, task_id, user)
        submission = db.execute("SELECT status FROM submissions WHERE task_id=? AND student_id=?",
                                (task_id, user["id"])).fetchone()
        if submission and submission["status"] != "returned":
            raise HTTPException(409, "当前提交处于审核中或已通过")
        draft = db.execute("SELECT * FROM drafts WHERE task_id=? AND student_id=?",
                           (task_id, user["id"])).fetchone()
        if draft is None or draft["revision"] != body.expected_revision:
            raise HTTPException(409, "草稿已变化，请刷新后确认")
        updated = apply_changes(draft["document"], body.changes, body.font_size)
        db.execute("UPDATE drafts SET document=?,revision=revision+1,updated=? "
                   "WHERE task_id=? AND student_id=?", (updated, now(), task_id, user["id"]))
        from .file_migration import sync_legacy_draft
        sync_legacy_draft(db, task_id, user["id"], updated, now())
    return {"revision": body.expected_revision + 1}


class ReviewAIRequest(AIRequest):
    expected_version: int = Field(ge=1)


@app.post("/api/submissions/{submission_id}/ai-check")
async def ai_check(submission_id: str, body: ReviewAIRequest, user=Depends(current_user)):
    from .ai import suggest
    from .approval import approval_scope
    with connection() as db:
        item = submission_for(db, submission_id, user)
        if item["version"] != body.expected_version:
            raise HTTPException(409, "材料版本已变化，请重新打开材料")
        task = task_for(db, item["task_id"], user)
        if not inspects(task, user):
            raise HTTPException(403, "无权审查此任务")
        if not task["published"]:
            raise HTTPException(409, "任务已撤回，重新发布后可继续审核")
        document = db.execute("SELECT document FROM versions WHERE submission_id=? AND version=?",
                              (submission_id, item["version"])).fetchone()["document"]
        snapshot = {"task_id": item["task_id"], "student_id": item["student_id"],
                    "revision": item["version"], "document": document}
        scope, expected = approval_scope(task, snapshot, item["student_id"], item["version"])
    actual = read_fields(document)
    suggestion = await suggest(body.requirement, actual, expected)
    with connection() as db:
        latest = submission_for(db, submission_id, user)
        latest_task = task_for(db, item["task_id"], user)
        latest_document = db.execute("SELECT document FROM versions WHERE submission_id=? AND version=?",
                                     (submission_id, latest["version"])).fetchone()["document"]
        latest_snapshot = {**snapshot, "revision": latest["version"], "document": latest_document}
        latest_scope, _ = approval_scope(latest_task, latest_snapshot, latest["student_id"], latest["version"])
        if latest_scope != scope or latest["status"] != item["status"]:
            raise HTTPException(409, "审查期间材料或管理员依据已变化，请重新审查")
    return {"version": item["version"], "issues": compare_fields(actual, expected),
            "binding": scope, "ai": suggestion}


@app.get("/api/tasks/{task_id}/generation-preview")
def generation_preview(task_id: str, user=Depends(current_user)):
    require(user, ["admin"])
    with connection() as db:
        task = task_for(db, task_id, user)
        if not manages(task, user):
            raise HTTPException(403, "仅任务管理员可批量生成")
    results = []
    for row in task["roster"]:
        values = mapped_values(task, row["学号"])
        missing = [field for field, value in values.items() if not value]
        results.append({"userId": row["学号"], "values": values,
                        "status": "failed" if missing else "ready",
                        "error": "缺少字段 " + "、".join(missing) if missing else ""})
    return results


@app.get("/api/tasks/{task_id}/draft/fields")
def draft_fields(task_id: str, user=Depends(current_user)):
    require(user, ["student"])
    with connection() as db:
        task_for(db, task_id, user)
        row = db.execute("SELECT document,revision FROM drafts WHERE task_id=? AND student_id=?",
                         (task_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "尚未保存草稿")
    return {"fields": read_fields(row["document"]), "revision": row["revision"]}



class AISubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    expected_version: int = Field(default=0, ge=0)


@app.post("/api/tasks/{task_id}/draft/ai-submit")
async def ai_submit(task_id: str, body: AISubmit, user=Depends(current_user)):
    from .ai import check_compliance
    from .approval import approval_scope, approval_evidence
    require(user, ["student"])
    with connection() as db:
        task = task_for(db, task_id, user)
        draft = db.execute("SELECT * FROM drafts WHERE task_id=? AND student_id=?",
                           (task_id, user["id"])).fetchone()
        if draft is None or draft["revision"] != body.expected_revision:
            raise HTTPException(409, "草稿已变化，请刷新后重新检查")
        existing = db.execute("SELECT version,status FROM submissions WHERE task_id=? AND student_id=?",
                              (task_id, user["id"])).fetchone()
        if existing and (existing["status"] != "returned" or existing["version"] != body.expected_version):
            raise HTTPException(409, "当前材料已提交或状态变化，请刷新")
        if not existing and body.expected_version != 0:
            raise HTTPException(409, "提交版本不匹配")
        scope, expected = approval_scope(task, draft, user["id"], body.expected_version)
    actual = read_fields(draft["document"])
    differences = compare_fields(actual, expected)
    request_id = secrets.token_hex(16)
    template_labels = set(read_fields(task["template"]))
    if set(actual) != template_labels:
        result = {"available": True, "passed": False, "source": "rules",
                  "summary": "材料字段与当前任务模板不一致，请确认上传了本任务的文件",
                  "issues": [{"field": "材料模板", "message": "缺少字段：" +
                              "、".join(sorted(template_labels - set(actual))) + "；额外字段：" +
                              "、".join(sorted(set(actual) - template_labels))}]}
    elif differences:
        result = {"available": True, "passed": False, "source": "rules",
                  "summary": "材料与管理员参考数据不一致，请修改后重新检查",
                  "issues": [{"field": issue["field"], "message": "当前值：" +
                              (issue["actual"] or "未填写") + "；参考值：" + issue["expected"]}
                             for issue in differences]}
    else:
        evidence = approval_evidence(task, draft, scope, request_id)
        result = await check_compliance(task["requirements"], actual, expected, evidence)
    result["binding"] = scope
    result["requestId"] = request_id
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        current_task = task_for(db, task_id, user)
        latest = db.execute("SELECT * FROM drafts WHERE task_id=? AND student_id=?",
                            (task_id, user["id"])).fetchone()
        if latest is None or latest["revision"] != body.expected_revision:
            raise HTTPException(409, "检查期间材料已修改，请对新版草稿重新检查")
        current_scope, _ = approval_scope(current_task, latest, user["id"], body.expected_version)
        if current_scope != scope:
            raise HTTPException(409, "检查期间材料或管理员依据已变化，请刷新后重新检查")
        current_submission = db.execute(
            "SELECT version,status FROM submissions WHERE task_id=? AND student_id=?",
            (task_id, user["id"])).fetchone()
        if ((dict(current_submission) if current_submission else None)
                != (dict(existing) if existing else None)):
            raise HTTPException(409, "检查期间提交状态已变化，请刷新")
        submitted = None
        if result.get("available") and result.get("passed"):
            submitted = persist_submission(db, task_id, user["id"], draft["document"], body.expected_version)
        db.execute("INSERT INTO ai_checks(task_id,user_id,revision,result,submission_id,version,created) "
                   "VALUES(?,?,?,?,?,?,?)",
                   (task_id, user["id"], body.expected_revision, json.dumps(result, ensure_ascii=False),
                    submitted["id"] if submitted else None, submitted["version"] if submitted else None, now()))
    return {**result, "submitted": bool(submitted), "submission": submitted}


@app.get("/api/tasks/{task_id}/draft/ai-result")
def ai_result(task_id: str, user=Depends(current_user)):
    from .approval import approval_scope
    require(user, ["student"])
    with connection() as db:
        task = task_for(db, task_id, user)
        row = db.execute("SELECT revision,result,created,submission_id,version FROM ai_checks WHERE task_id=? AND user_id=? "
                         "ORDER BY id DESC LIMIT 1", (task_id, user["id"])).fetchone()
        draft = db.execute("SELECT * FROM drafts WHERE task_id=? AND student_id=?",
                           (task_id, user["id"])).fetchone()
        if row is None or draft is None:
            return None
        binding = json.loads(row["result"]).get("binding")
        if not binding:
            return None  # Historical results without source fingerprints are not reusable.
        try:
            current_scope, _ = approval_scope(task, draft, user["id"], binding["submissionVersion"])
        except ValueError:
            return None
        if current_scope != binding:
            return None
        if row["submission_id"]:
            submitted = db.execute("SELECT version,status FROM submissions WHERE id=? AND task_id=? AND student_id=?",
                                   (row["submission_id"], task_id, user["id"])).fetchone()
            if not submitted or submitted["version"] != row["version"] or submitted["status"] == "returned":
                return None
    return {"revision": row["revision"], "created": row["created"],
            "result": json.loads(row["result"])} if row else None


from .accounts import router as accounts_router
app.include_router(accounts_router)
from .files import router as files_router
app.include_router(files_router)
from .purge import router as purge_router
app.include_router(purge_router)

from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend", html=True), name="web")
