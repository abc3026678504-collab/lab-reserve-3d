"""Multiple original files, explicit source roles and immutable submission bundles."""
import json
import secrets
from io import BytesIO
from urllib.parse import quote
from zipfile import ZipFile, ZIP_DEFLATED

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from .db import connection
from .approval import digest
from .workflow import manages, inspects

router = APIRouter(prefix="/api")
ROLES = {"template", "reference", "instruction"}
MAX_BATCH = 100 * 1024 * 1024


def current_user(request: Request):
    from .app import current_user as authenticate
    return authenticate(request)


def task_for(db, task_id, user):
    from .app import task_for as authorized_task
    return authorized_task(db, task_id, user)


def now():
    from .app import now as timestamp
    return timestamp()


def participant(task, user):
    if user["role"] != "student" or not task["published"] or not any(r["学号"] == user["id"] for r in task["roster"]):
        raise HTTPException(403, "当前账号不是本任务的材料提交人")


def editable(db, task, user):
    participant(task, user)
    item = db.execute("SELECT * FROM submissions WHERE task_id=? AND student_id=?", (task["id"], user["id"])).fetchone()
    if item and item["status"] != "returned":
        raise HTTPException(409, "材料已提交审核；退回后可修改文件，历史版本保留")
    return item


def revision(db, task_id, user_id):
    row = db.execute("SELECT revision FROM file_drafts WHERE task_id=? AND user_id=?", (task_id, user_id)).fetchone()
    return row[0] if row else 0


def bump(db, task_id, user_id):
    db.execute("INSERT INTO file_drafts VALUES(?,?,1) ON CONFLICT(task_id,user_id) DO UPDATE SET revision=revision+1",
               (task_id, user_id))


def check_revision(actual, expected):
    if actual != expected:
        raise HTTPException(409, "文件列表已变化，请刷新后重试")


async def read_files(files):
    from .app import read_upload
    from .file_formats import inspect_file
    if not files:
        raise ValueError("请至少选择一份文件")
    results, total = [], 0
    for file in files:
        data = await read_upload(file)
        total += len(data)
        if total > MAX_BATCH:
            raise HTTPException(413, "本次上传总大小超过100 MB，请分批上传")
        results.append((inspect_file(data, file.filename), data))
    return results


def roles_for(raw, length):
    roles = json.loads(raw)
    if not isinstance(roles, list) or len(roles) != length or any(not isinstance(role, str) or role not in ROLES for role in roles):
        raise ValueError("请为每份文件选择模板、汇总数据或公共说明")
    return roles


def metadata(row):
    return {key: row[key] for key in ("id", "name", "mime", "deleted") if key in row.keys()} | {
        "size": len(row["document"]), "sha256": digest(row["document"]),
        **{key: row[key] for key in ("role", "template_id", "legacy") if key in row.keys()}}


def store_task_files(db, task_id, uploads, roles):
    for (info, data), role in zip(uploads, roles):
        db.execute("INSERT INTO task_files(id,task_id,name,mime,document,role,created) VALUES(?,?,?,?,?,?,?)",
                   (secrets.token_hex(12), task_id, info["name"], info["mime"], data, role, now()))


def download_file(row):
    return Response(row["document"], media_type=row["mime"], headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(row["name"], safe=""),
        "X-Content-Type-Options": "nosniff"})


@router.post("/collections", status_code=201)
async def create_collection(title: str = Form(...), requirements: str = Form(""),
                            recipients: str = Form(...), roles: str = Form(...),
                            files: list[UploadFile] = File(...), user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "仅管理员可创建收集任务")
    if not title.strip() or len(title) > 200 or len(requirements) > 10000:
        raise ValueError("请填写任务名称（最多200字），要求不超过10000字")
    ids = json.loads(recipients)
    if not isinstance(ids, list) or not ids or any(not isinstance(x, str) for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("请从用户列表选择至少一位提交人，不能重复")
    uploads = await read_files(files)
    role_list = roles_for(roles, len(uploads))
    task_id = secrets.token_hex(12)
    with connection() as db:
        roster = []
        for identity in ids:
            person = db.execute("SELECT id,display_name,group_name FROM users WHERE id=? AND role='student'", (identity,)).fetchone()
            if person is None:
                raise ValueError("所选用户不存在，请刷新用户列表")
            roster.append({"学号": person["id"], "用户编号": person["id"], "姓名": person["display_name"], "班级/小组": person["group_name"]})
        db.execute("INSERT INTO tasks(id,title,requirements,owner,template,mapping,roster,published,collection_mode,files_migrated,files_revision) "
                   "VALUES(?,?,?,?,?,'{}',?,0,'files',1,1)",
                   (task_id, title.strip(), requirements, user["id"], b"", json.dumps(roster, ensure_ascii=False)))
        store_task_files(db, task_id, uploads, role_list)
    return {"id": task_id, "published": False}


@router.get("/tasks/{task_id}/files")
def task_files(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        rows = db.execute("SELECT * FROM task_files WHERE task_id=? ORDER BY created,id", (task_id,)).fetchall()
        return {"revision": task["files_revision"], "files": [metadata(row) for row in rows
                if inspects(task, user) or (not row["deleted"] and (inspects(task, user) or row["role"] != "reference"))]}


@router.post("/tasks/{task_id}/files")
async def add_task_files(task_id: str, files: list[UploadFile] = File(...), roles: str = Form(...),
                         expected_revision: int = Form(...), user=Depends(current_user)):
    uploads = await read_files(files)
    role_list = roles_for(roles, len(uploads))
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可管理发布文件")
        check_revision(task["files_revision"], expected_revision)
        store_task_files(db, task_id, uploads, role_list)
        db.execute("UPDATE tasks SET files_revision=files_revision+1 WHERE id=?", (task_id,))
    return {"revision": expected_revision + 1}


class FileChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=0)
    action: str
    role: str | None = None
    template_id: str | None = None


@router.patch("/task-files/{file_id}")
def change_task_file(file_id: str, body: FileChange, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM task_files WHERE id=?", (file_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "文件不存在")
        task = task_for(db, row["task_id"], user)
        if not inspects(task, user):
            raise HTTPException(403, "仅任务管理员或已指派审批员可管理发布文件")
        check_revision(task["files_revision"], body.expected_revision)
        if body.action in ("delete", "restore"):
            db.execute("UPDATE task_files SET deleted=? WHERE id=?", (int(body.action == "delete"), file_id))
        elif body.action == "role" and body.role in ROLES:
            db.execute("UPDATE task_files SET role=? WHERE id=?", (body.role, file_id))
        else:
            raise ValueError("无效文件操作")
        db.execute("UPDATE tasks SET files_revision=files_revision+1 WHERE id=?", (task["id"],))
    return {"revision": body.expected_revision + 1}


@router.get("/task-files/{file_id}/download")
def download_task_file(file_id: str, user=Depends(current_user)):
    with connection() as db:
        row = db.execute("SELECT * FROM task_files WHERE id=? AND deleted=0", (file_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "文件不存在或已删除")
        task = task_for(db, row["task_id"], user)
        if row["role"] == "reference" and not inspects(task, user):
            raise HTTPException(403, "汇总数据仅供管理端使用，不向用户公开其他人的信息")
    return download_file(row)


@router.get("/tasks/{task_id}/my-files")
def my_files(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        participant(task, user)
        rows = db.execute("SELECT * FROM user_files WHERE task_id=? AND user_id=? ORDER BY created,id", (task_id, user["id"])).fetchall()
        return {"revision": revision(db, task_id, user["id"]), "registered_name": user.get("display_name", ""), "files": [metadata(row) for row in rows]}


@router.post("/tasks/{task_id}/my-files")
async def add_my_files(task_id: str, files: list[UploadFile] = File(...), expected_revision: int = Form(...),
                       user=Depends(current_user)):
    uploads = await read_files(files)
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        editable(db, task, user)
        check_revision(revision(db, task_id, user["id"]), expected_revision)
        for info, data in uploads:
            db.execute("INSERT INTO user_files(id,task_id,user_id,name,mime,document,created) VALUES(?,?,?,?,?,?,?)",
                       (secrets.token_hex(12), task_id, user["id"], info["name"], info["mime"], data, now()))
        bump(db, task_id, user["id"])
    return {"revision": expected_revision + 1}


@router.patch("/user-files/{file_id}")
def change_user_file(file_id: str, body: FileChange, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM user_files WHERE id=? AND user_id=?", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "文件不存在")
        task = task_for(db, row["task_id"], user)
        editable(db, task, user)
        check_revision(revision(db, task["id"], user["id"]), body.expected_revision)
        if body.action in ("delete", "restore"):
            deleted = int(body.action == "delete")
            if row["deleted"] == deleted:
                raise HTTPException(409, "文件状态已变化，请刷新")
            db.execute("UPDATE user_files SET deleted=?,deleted_at=? WHERE id=?",
                       (deleted, now() if deleted else None, file_id))
        elif body.action == "link":
            if body.template_id and not db.execute("SELECT 1 FROM task_files WHERE id=? AND task_id=? AND role='template' AND deleted=0",
                                                   (body.template_id, task["id"])).fetchone():
                raise ValueError("只能对应本任务当前有效的模板")
            db.execute("UPDATE user_files SET template_id=? WHERE id=?", (body.template_id, file_id))
        else:
            raise ValueError("无效文件操作")
        bump(db, task["id"], user["id"])
    return {"revision": body.expected_revision + 1}


@router.get("/recycle-bin")
def recycle_bin(user=Depends(current_user)):
    if user["role"] != "student":
        raise HTTPException(403, "回收站仅展示本人提交材料")
    with connection() as db:
        rows = db.execute("SELECT f.id,f.name,f.task_id,f.deleted_at,length(f.document) AS size,t.title AS task_title,"
                          "t.published,t.roster,s.status,coalesce(d.revision,0) AS revision FROM user_files f "
                          "JOIN tasks t ON t.id=f.task_id "
                          "LEFT JOIN file_drafts d ON d.task_id=f.task_id AND d.user_id=f.user_id "
                          "LEFT JOIN submissions s ON s.task_id=f.task_id AND s.student_id=f.user_id "
                          "WHERE f.user_id=? AND f.deleted=1 AND t.archived=0 ORDER BY f.deleted_at DESC,f.created DESC,f.id",
                          (user["id"],)).fetchall()
        return [{"id": r["id"], "name": r["name"], "task_id": r["task_id"], "task_title": r["task_title"],
                 "size": r["size"], "deleted_at": r["deleted_at"], "revision": r["revision"],
                 "can_restore": bool(r["published"] and r["status"] in (None, "returned") and
                                     any(person["学号"] == user["id"] for person in json.loads(r["roster"])))} for r in rows]


@router.get("/recycle-bin/{file_id}/download")
def download_recycled_file(file_id: str, user=Depends(current_user)):
    with connection() as db:
        row = db.execute("SELECT f.* FROM user_files f JOIN tasks t ON t.id=f.task_id WHERE f.id=? AND f.user_id=? AND f.deleted=1 AND t.archived=0", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "回收站文件不存在")
    return download_file(row)


@router.get("/user-files/{file_id}/download")
def download_user_file(file_id: str, user=Depends(current_user)):
    with connection() as db:
        row = db.execute("SELECT * FROM user_files WHERE id=? AND user_id=? AND deleted=0", (file_id, user["id"])).fetchone()
        if row is None:
            raise HTTPException(404, "文件不存在")
        task_for(db, row["task_id"], user)
    return download_file(row)


class BundleSubmit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    expected_version: int = Field(default=0, ge=0)


def bundle_snapshot(db, task, user):
    account = db.execute("SELECT display_name FROM users WHERE id=?", (user["id"],)).fetchone()
    own = [dict(r) for r in db.execute("SELECT * FROM user_files WHERE task_id=? AND user_id=? AND deleted=0 ORDER BY id", (task["id"], user["id"]))]
    sources = [dict(r) for r in db.execute("SELECT * FROM task_files WHERE task_id=? AND deleted=0 ORDER BY id", (task["id"],))]
    binding = {"checkPolicy": 5, "registeredName": account[0] if account else "", "taskId": task["id"], "taskTitle": task["title"], "userId": user["id"],
               "draftRevision": revision(db, task["id"], user["id"]), "filesRevision": task["files_revision"],
               "requirementsSha256": digest(task["requirements"]), "published": task["published"],
               "publicationRevision": task["publication_revision"],
               "reviewConfig": [task[k] for k in ("review_mode", "initial_reviewer_id", "final_reviewer_id", "review_revision")],
               "files": [metadata(r) for r in own], "sources": [metadata(r) for r in sources]}
    binding["documentSha256"] = digest(binding["files"])
    binding["scopeId"] = digest(binding)
    return binding, own, sources


def expect_submission(item, body):
    if (item["version"] if item else 0) != body.expected_version:
        raise HTTPException(409, "提交版本已变化，请刷新")


def persist_bundle(db, task_id, user_id, files, version):
    from .app import persist_submission
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        for index, row in enumerate(files, 1):
            archive.writestr(f"{index:03d}-{row['name']}", row["document"])
    result = persist_submission(db, task_id, user_id, stream.getvalue(), version)
    for row in files:
        db.execute("INSERT INTO version_files VALUES(?,?,?,?,?,?,?)",
                   (result["id"], result["version"], row["id"], row["name"], row["mime"], row["document"], row["template_id"]))
    return result


@router.post("/tasks/{task_id}/files/submit")
def submit_bundle(task_id: str, body: BundleSubmit, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task = task_for(db, task_id, user)
        item = editable(db, task, user)
        expect_submission(item, body)
        check_revision(revision(db, task_id, user["id"]), body.expected_revision)
        _, files, _ = bundle_snapshot(db, task, user)
        if not files:
            raise ValueError("请至少上传一份材料")
        return persist_bundle(db, task_id, user["id"], files, body.expected_version)


@router.get("/submissions/{submission_id}/versions/{version}/files/{file_id}")
def download_version_file(submission_id: str, version: int, file_id: str, user=Depends(current_user)):
    from .app import submission_for
    with connection() as db:
        submission_for(db, submission_id, user)
        row = db.execute("SELECT * FROM version_files WHERE submission_id=? AND version=? AND file_id=?",
                         (submission_id, version, file_id)).fetchone()
        if row is None:
            raise HTTPException(404, "版本文件不存在")
    return download_file(row)


@router.post("/tasks/{task_id}/files/ai-submit")
async def ai_submit_bundle(task_id: str, body: BundleSubmit, user=Depends(current_user)):
    from .bundle_ai import check_bundle
    with connection() as db:
        task = task_for(db, task_id, user)
        item = editable(db, task, user)
        expect_submission(item, body)
        check_revision(revision(db, task_id, user["id"]), body.expected_revision)
        binding, files, sources = bundle_snapshot(db, task, user)
        if not files:
            raise ValueError("请至少上传一份材料")
    result = await check_bundle(task, {**user, "display_name": binding["registeredName"]}, binding, files, sources)
    result["binding"] = binding
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        latest_task = task_for(db, task_id, user)
        latest = editable(db, latest_task, user)
        expect_submission(latest, body)
        current, _, _ = bundle_snapshot(db, latest_task, user)
        if current != binding:
            raise HTTPException(409, "检查期间文件、对应模板或管理员依据已变化，请重新检查")
        submitted = None
        if result.get("available") and result.get("passed"):
            submitted = persist_bundle(db, task_id, user["id"], files, body.expected_version)
            db.execute("INSERT INTO ai_checks(task_id,user_id,revision,result,submission_id,version,created) VALUES(?,?,?,?,?,?,?)",
                       (task_id, user["id"], body.expected_revision, json.dumps(result, ensure_ascii=False), submitted["id"], submitted["version"], now()))
        result.update(submitted=bool(submitted), submission=submitted)
        db.execute("INSERT INTO bundle_checks(task_id,user_id,result,created) VALUES(?,?,?,?)",
                   (task_id, user["id"], json.dumps(result, ensure_ascii=False), now()))
    return result


@router.get("/tasks/{task_id}/files/ai-result")
def bundle_result(task_id: str, user=Depends(current_user)):
    with connection() as db:
        task = task_for(db, task_id, user)
        participant(task, user)
        binding, _, _ = bundle_snapshot(db, task, user)
        row = db.execute("SELECT result FROM bundle_checks WHERE task_id=? AND user_id=? ORDER BY id DESC LIMIT 1", (task_id, user["id"])).fetchone()
        if row:
            result = json.loads(row[0])
            if result.get("binding") == binding:
                if result.get("submitted"):
                    submitted = result.get("submission") or {}
                    item = db.execute("SELECT version,status FROM submissions WHERE id=? AND task_id=? AND student_id=?",
                                      (submitted.get("id"), task_id, user["id"])).fetchone()
                    if not item or item["version"] != submitted.get("version") or item["status"] == "returned":
                        return None
                return result
    return None


class BundleReview(BaseModel):
    expected_version: int = Field(ge=1)
    requirement: str = Field(min_length=1, max_length=2000)


def submitted_snapshot(db, item, task, extra):
    account = db.execute("SELECT display_name FROM users WHERE id=?", (item["student_id"],)).fetchone()
    files = [dict(r) for r in db.execute("SELECT file_id AS id,name,mime,document,template_id FROM version_files "
                                        "WHERE submission_id=? AND version=? ORDER BY file_id", (item["id"], item["version"]))]
    if not files:
        raise HTTPException(422, "该版本不是多文件材料包")
    sources = [dict(r) for r in db.execute("SELECT * FROM task_files WHERE task_id=? AND deleted=0 ORDER BY id", (task["id"],))]
    binding = {"checkPolicy": 5, "registeredName": account[0] if account else "", "taskId": task["id"], "userId": item["student_id"], "submissionId": item["id"], "version": item["version"],
               "status": item["status"], "files": [metadata(r) for r in files], "sources": [metadata(r) for r in sources],
               "publicationRevision": task["publication_revision"], "published": task["published"],
               "filesRevision": task["files_revision"], "reviewRevision": task["review_revision"],
               "requirements": digest(task["requirements"]), "extra": digest(extra)}
    binding["scopeId"] = digest(binding)
    return binding, files, sources


@router.post("/submissions/{submission_id}/files/ai-check")
async def check_submitted_bundle(submission_id: str, body: BundleReview, user=Depends(current_user)):
    from .app import submission_for
    from .bundle_ai import check_bundle
    with connection() as db:
        item = submission_for(db, submission_id, user)
        task = task_for(db, item["task_id"], user)
        if not inspects(task, user):
            raise HTTPException(403, "无权审查此任务")
        if not task["published"]:
            raise HTTPException(409, "任务已撤回，重新发布后可继续审核")
        if item["version"] != body.expected_version:
            raise HTTPException(409, "材料版本已更新，请刷新")
        binding, files, sources = submitted_snapshot(db, item, task, body.requirement)
    review_task = {**task, "requirements": task["requirements"] + "\n补充审查要求：" + body.requirement}
    result = await check_bundle(review_task, {"id": item["student_id"], "display_name": binding["registeredName"]}, binding, files, sources)
    with connection() as db:
        latest = submission_for(db, submission_id, user)
        latest_task = task_for(db, item["task_id"], user)
        current, _, _ = submitted_snapshot(db, latest, latest_task, body.requirement)
        if current != binding:
            raise HTTPException(409, "审查期间材料或依据已变化，请重新检查")
    explanation = result.get("summary", "")
    if result.get("issues"):
        explanation += "\n" + "\n".join(issue["field"] + "：" + issue["message"] for issue in result["issues"])
    return {"version": item["version"], "binding": binding,
            "ai": {**result, "explanation": explanation}}
