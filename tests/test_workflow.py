from io import BytesIO
import json
from zipfile import ZipFile

import pytest
from docx import Document
from fastapi.testclient import TestClient
from openpyxl import Workbook

from backend import db
from backend.app import app, password_hash
from backend.documents import fill_template


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    with TestClient(app) as client:
        with db.connection() as connection:
            for name, role in [("001", "student"), ("002", "student"), ("admin", "admin"),
                               ("first", "reviewer"), ("last", "final_reviewer")]:
                connection.execute("INSERT INTO users(id,role,password) VALUES(?,?,?)",
                                   (name, role, password_hash("test-password")))
        headers = {}
        for name in ["001", "002", "admin", "first", "last"]:
            response = client.post("/api/login", json={"username": name, "password": "test-password"})
            assert response.status_code == 200
            headers[name] = {"Authorization": "Bearer " + response.json()["token"]}
        document = Document()
        table = document.add_table(rows=0, cols=2)
        for field in ["学号", "姓名", "综测成绩"]:
            row = table.add_row().cells
            row[0].text = field
            row[1].text = "{{" + field + "}}"
        output = BytesIO()
        document.save(output)
        template = output.getvalue()
        workbook = Workbook()
        workbook.active.append(["学号", "姓名", "综测成绩"])
        workbook.active.append(["001", "示例甲", 89.5])
        workbook.active.append(["002", "示例乙", 0])
        output = BytesIO()
        workbook.save(output)
        response = client.post("/api/tasks", headers=headers["admin"],
            data={"title": "测试任务", "mapping": json.dumps({k: k for k in ["学号", "姓名", "综测成绩"]})},
            files={"template": ("template.docx", template), "roster": ("roster.xlsx", output.getvalue())})
        assert response.status_code == 201, response.text
        task_id = response.json()["id"]
        assert client.post(f"/api/tasks/{task_id}/publish", headers=headers["admin"]).status_code == 200
        yield client, headers, task_id, template


def test_lifecycle_permissions_and_versions(setup):
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "80"})
    response = client.post(f"/api/tasks/{task_id}/submissions", headers=headers["001"],
                           files={"document": ("student.docx", doc)})
    assert response.status_code == 200, response.text
    sid = response.json()["id"]
    assert client.get(f"/api/submissions/{sid}", headers=headers["002"]).status_code == 404
    assert client.get(f"/api/submissions/{sid}/versions/1", headers=headers["002"]).status_code == 404
    assert client.post(f"/api/tasks/{task_id}/generate", headers=headers["001"]).status_code == 403
    detail = client.get(f"/api/submissions/{sid}", headers=headers["001"]).json()
    assert detail["issues"][0]["field"] == "综测成绩"
    decision = {"expected_version": 1, "stage": "initial", "decision": "return", "opinion": "修正成绩"}
    assert client.post(f"/api/submissions/{sid}/reviews", headers=headers["001"], json=decision).status_code == 403
    assert client.post(f"/api/submissions/{sid}/reviews", headers=headers["first"], json=decision).status_code == 200
    assert client.post(f"/api/submissions/{sid}/reviews", headers=headers["first"], json=decision).status_code == 409
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "89.50"})
    assert client.post(f"/api/tasks/{task_id}/submissions", headers=headers["001"],
        data={"expected_version": 1}, files={"document": ("student.docx", doc)}).status_code == 200
    assert client.post(f"/api/tasks/{task_id}/submissions", headers=headers["001"],
        data={"expected_version": 1}, files={"document": ("student.docx", doc)}).status_code == 409
    for stage, reviewer in [("initial", "first"), ("final", "last")]:
        response = client.post(f"/api/submissions/{sid}/reviews", headers=headers[reviewer],
            json={"expected_version": 2, "stage": stage, "decision": "approve"})
        assert response.status_code == 200, response.text
    detail = client.get(f"/api/submissions/{sid}", headers=headers["001"]).json()
    assert detail["status"] == "approved"
    assert len(detail["versions"]) == 2
    assert len(detail["reviews"]) == 3
    assert detail["issues"] == []
    assert client.get(f"/api/submissions/{sid}/versions/1", headers=headers["001"]).content != doc
    assert client.get(f"/api/tasks/{task_id}/export", headers=headers["admin"]).status_code == 200


def test_batch_and_personal_data(setup):
    client, headers, task_id, _ = setup
    detail = client.get(f"/api/tasks/{task_id}", headers=headers["001"]).json()
    assert len(detail["roster"]) == 1
    assert detail["roster"][0]["学号"] == "001"
    response = client.post(f"/api/tasks/{task_id}/generate", headers=headers["admin"])
    assert response.status_code == 200
    with ZipFile(BytesIO(response.content)) as archive:
        results = json.loads(archive.read("results.json"))
        assert len(results) == 2
        assert all(row["status"] == "success" for row in results)
        assert len(archive.namelist()) == 3

def test_draft_revision_and_reference(setup):
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "80"})
    endpoint = f"/api/tasks/{task_id}/draft"
    response = client.put(endpoint, headers=headers["001"], files={"document": ("a.docx", doc)})
    assert response.status_code == 200
    assert client.get(endpoint, headers=headers["001"]).json()["revision"] == 1
    assert client.get(endpoint, headers=headers["002"]).status_code == 404
    assert client.put(endpoint, headers=headers["001"], files={"document": ("a.docx", doc)}).status_code == 409
    assert client.put(endpoint + "/reference", headers=headers["001"],
                      files={"reference": ("a.docx", doc)}).status_code == 200
    assert client.get(endpoint, headers=headers["001"]).json()["has_reference"] == 1

def test_ai_unconfigured_and_confirmation(setup, monkeypatch):
    client, headers, task_id, template = setup
    monkeypatch.delenv("BANSHEN_AI_KEY", raising=False)
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "80"})
    endpoint = f"/api/tasks/{task_id}/draft"
    client.put(endpoint, headers=headers["001"], files={"document": ("a.docx", doc)})
    result = client.post(endpoint + "/suggest", headers=headers["001"], json={"requirement": "修改成绩"})
    assert result.status_code == 200
    assert result.json()["available"] is False
    payload = {"expected_revision": 1, "changes": {"综测成绩": "89.5"}, "font_size": 12}
    assert client.post(endpoint + "/apply", headers=headers["001"], json=payload).status_code == 200
    assert client.post(endpoint + "/apply", headers=headers["001"], json=payload).status_code == 409
    payload = {"expected_revision": 2, "changes": {"学号": "002"}}
    assert client.post(endpoint + "/apply", headers=headers["001"], json=payload).status_code == 422

def test_final_cannot_skip_initial(setup):
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "80"})
    sid = client.post(f"/api/tasks/{task_id}/submissions", headers=headers["001"],
                      files={"document": ("a.docx", doc)}).json()["id"]
    decision = {"expected_version": 1, "stage": "final", "decision": "approve"}
    assert client.post(f"/api/submissions/{sid}/reviews", headers=headers["last"], json=decision).status_code == 409
    assert client.post(f"/api/submissions/{sid}/reviews", headers=headers["first"], json=decision).status_code == 403

def test_excel_upload_normal_entrypoints(setup):
    client, headers, task_id, template = setup
    workbook = Workbook()
    workbook.active.append(["学号", "姓名", "综测成绩"])
    workbook.active.append(["001", "示例甲", 89.5])
    output = BytesIO()
    workbook.save(output)
    data = output.getvalue()
    base = f"/api/tasks/{task_id}"
    assert client.put(base + "/draft", headers=headers["001"],
                      files={"document": ("mine.xlsx", data)}).status_code == 200
    fields = client.get(base + "/draft/fields", headers=headers["001"]).json()
    assert fields["fields"]["综测成绩"] == "89.5"
    assert client.post(base + "/precheck", headers=headers["001"],
                       files={"document": ("mine.xlsx", data)}).json()["issues"] == []
    assert client.post(base + "/submissions", headers=headers["001"],
                       files={"document": ("mine.xlsx", data)}).status_code == 200
    assert client.put(base + "/draft", headers=headers["002"],
                      files={"document": ("mine.xlsx", data)}).status_code == 422


def test_web_entrypoints(setup):
    client, _, _, _ = setup
    assert client.get("/").status_code == 200
    assert "班审通" in client.get("/").text
    assert client.get("/app.js").status_code == 200
    assert client.get("/style.css").status_code == 200

def test_ai_submit_blocks_mismatch_without_sending(setup, monkeypatch):
    from backend import ai
    async def forbidden(*args):
        raise AssertionError("字段不符时无需调用模型")
    monkeypatch.setattr(ai, "check_compliance", forbidden)
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号":"001","姓名":"示例甲","综测成绩":"80"})
    base=f"/api/tasks/{task_id}"
    client.put(base+"/draft", headers=headers["001"],files={"document":("test.docx",doc)})
    result=client.post(base+"/draft/ai-submit",headers=headers["001"],
                       json={"expected_revision":1,"expected_version":0})
    assert result.status_code==200
    assert result.json()["passed"] is False
    assert result.json()["submitted"] is False
    assert result.json()["issues"][0]["field"]=="综测成绩"
    assert client.get(base+"/submissions",headers=headers["001"]).json()==[]
    assert client.get(base+"/draft",headers=headers["001"]).json()["revision"]==1


@pytest.mark.parametrize("mode", ["pass","reject","unavailable","stale"])
def test_ai_submit_result_and_atomicity(setup,monkeypatch,mode):
    from backend import ai
    client,headers,task_id,template=setup
    doc=fill_template(template,{"学号":"001","姓名":"示例甲","综测成绩":"89.5"})
    base=f"/api/tasks/{task_id}"
    client.put(base+"/draft",headers=headers["001"],files={"document":("test.docx",doc)})
    async def check(requirement,actual,reference,evidence):
        assert actual["学号"]=="001"
        assert evidence["runs"]
        if mode=="stale":
            with db.connection() as connection:
                connection.execute("UPDATE drafts SET revision=revision+1 WHERE task_id=?",(task_id,))
        return {"available":mode!="unavailable","passed":mode in ("pass","stale"),
                "summary":"检查结论","issues":[] if mode in ("pass","stale","unavailable") else [{"field":"格式","message":"字号不符"}]}
    monkeypatch.setattr(ai,"check_compliance",check)
    body={"expected_revision":1,"expected_version":0}
    response=client.post(base+"/draft/ai-submit",headers=headers["001"],json=body)
    if mode=="stale":
        assert response.status_code==409
        assert client.get(base+"/submissions",headers=headers["001"]).json()==[]
        return
    assert response.status_code==200
    assert response.json()["submitted"] is (mode=="pass")
    submissions=client.get(base+"/submissions",headers=headers["001"]).json()
    assert len(submissions)==(1 if mode=="pass" else 0)
    if mode=="pass":
        assert submissions[0]["status"]=="pending_initial"
        detail=client.get("/api/submissions/"+submissions[0]["id"],headers=headers["admin"]).json()
        assert detail["ai_check"]["result"]["passed"] is True
        assert client.post(base+"/draft/ai-submit",headers=headers["001"],json=body).status_code==409
    assert client.post(base+"/draft/ai-submit",headers=headers["admin"],json=body).status_code==403


def test_existing_user_schema_migrates(tmp_path,monkeypatch):
    import sqlite3
    monkeypatch.setattr(db,"DATA_DIR",tmp_path)
    connection=sqlite3.connect(tmp_path/"app.sqlite")
    connection.execute("CREATE TABLE users(id TEXT PRIMARY KEY,role TEXT NOT NULL,password TEXT NOT NULL)")
    connection.execute("INSERT INTO users VALUES('legacy','student','existing')")
    connection.commit()
    connection.close()
    db.initialize()
    db.initialize()
    with db.connection() as connection:
        row=connection.execute("SELECT * FROM users WHERE id='legacy'").fetchone()
        assert row["password"]=="existing"
        assert row["group_name"]==""
        assert row["display_name"]==""


@pytest.mark.parametrize("changed", ["requirements", "template", "mapping", "roster", "document"])
def test_ai_approval_invalidates_changed_sources(setup, monkeypatch, changed):
    from backend import ai
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "89.5"})
    base = f"/api/tasks/{task_id}/draft"
    client.put(base, headers=headers["001"], files={"document": ("mine.docx", doc)})

    async def check(*args):
        with db.connection() as connection:
            if changed == "document":
                # Even a bad writer forgetting to advance revision cannot reuse the result.
                connection.execute("UPDATE drafts SET document=? WHERE task_id=?", (doc + b"changed", task_id))
            elif changed == "template":
                connection.execute("UPDATE tasks SET template=? WHERE id=?", (template + b"changed", task_id))
            elif changed == "mapping":
                connection.execute("UPDATE tasks SET mapping=? WHERE id=?",
                                   (json.dumps({"学号": "学号", "姓名": "姓名"}), task_id))
            elif changed == "roster":
                roster = json.loads(connection.execute("SELECT roster FROM tasks WHERE id=?", (task_id,)).fetchone()[0])
                roster[0]["姓名"] = "更新后的姓名"
                connection.execute("UPDATE tasks SET roster=? WHERE id=?", (json.dumps(roster), task_id))
            else:
                connection.execute("UPDATE tasks SET requirements='新要求' WHERE id=?", (task_id,))
        return {"available": True, "passed": True, "summary": "旧结果", "issues": []}

    monkeypatch.setattr(ai, "check_compliance", check)
    response = client.post(base + "/ai-submit", headers=headers["001"], json={"expected_revision": 1})
    assert response.status_code == 409, response.text
    with db.connection() as connection:
        assert connection.execute("SELECT count(*) FROM submissions").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM ai_checks").fetchone()[0] == 0


def test_ai_approval_separates_tasks_users_and_personal_references(setup, monkeypatch):
    from backend import ai
    client, headers, task_id, template = setup
    correct = {"学号": "001", "姓名": "示例甲", "综测成绩": "89.5"}
    doc = fill_template(template, correct)
    base = f"/api/tasks/{task_id}/draft"
    client.put(base, headers=headers["001"], files={"document": ("same-name.docx", doc)})
    personal = fill_template(template, {**correct, "姓名": "PERSONAL_REFERENCE_SENTINEL"})
    client.put(base + "/reference", headers=headers["001"], files={"reference": ("mine.docx", personal)})
    with db.connection() as connection:
        connection.execute("INSERT INTO tasks SELECT 'other-task',title,'OTHER_REQUIREMENTS',owner,template,"
                           "mapping,roster,published FROM tasks WHERE id=?", (task_id,))
        connection.execute("INSERT INTO drafts(task_id,student_id,document,revision,updated) VALUES(?,?,?,?,?)",
                           ("other-task", "001", personal, 1, "now"))
        other_user = fill_template(template, {"学号": "002", "姓名": "OTHER_USER_SENTINEL", "综测成绩": "0"})
        connection.execute("INSERT INTO drafts(task_id,student_id,document,revision,updated) VALUES(?,?,?,?,?)",
                           (task_id, "002", other_user, 1, "now"))

    async def check(requirement, actual, reference, evidence):
        assert actual == reference == correct
        assert evidence["scope"]["taskId"] == task_id
        assert evidence["scope"]["userId"] == "001"
        payload = json.dumps([requirement, actual, reference, evidence])
        assert "SENTINEL" not in payload and "OTHER_REQUIREMENTS" not in payload
        return {"available": True, "passed": False, "summary": "仅测试隔离", "issues": []}

    monkeypatch.setattr(ai, "check_compliance", check)
    assert client.post(base + "/ai-submit", headers=headers["001"],
                       json={"expected_revision": 1, "reference": "other-task"}).status_code == 422
    response = client.post(base + "/ai-submit", headers=headers["001"], json={"expected_revision": 1})
    assert response.status_code == 200
    assert client.get(base + "/ai-result", headers=headers["002"]).json() is None
    assert client.get("/api/tasks/other-task/draft/ai-result", headers=headers["001"]).json() is None
    assert client.get(base + "/ai-result", headers=headers["001"]).json()["result"]["binding"]["taskId"] == task_id
    with db.connection() as connection:
        connection.execute("UPDATE tasks SET requirements='新要求' WHERE id=?", (task_id,))
    assert client.get(base + "/ai-result", headers=headers["001"]).json() is None


def test_ai_approval_rejects_ambiguous_roster(setup, monkeypatch):
    from backend import ai
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "89.5"})
    base = f"/api/tasks/{task_id}/draft"
    client.put(base, headers=headers["001"], files={"document": ("mine.docx", doc)})
    with db.connection() as connection:
        roster = json.loads(connection.execute("SELECT roster FROM tasks WHERE id=?", (task_id,)).fetchone()[0])
        roster.append(roster[0])
        connection.execute("UPDATE tasks SET roster=? WHERE id=?", (json.dumps(roster), task_id))
    async def forbidden(*args):
        raise AssertionError("不明确的依据不能发给模型")
    monkeypatch.setattr(ai, "check_compliance", forbidden)
    assert client.post(base + "/ai-submit", headers=headers["001"], json={"expected_revision": 1}).status_code == 422


def test_ai_approval_wrong_template_is_stopped_before_model(setup, monkeypatch):
    from backend import ai
    client, headers, task_id, template = setup
    document = Document(BytesIO(fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "89.5"})))
    row = document.tables[0].add_row().cells
    row[0].text, row[1].text = "另一任务专用字段", "错误文件"
    output = BytesIO()
    document.save(output)
    base = f"/api/tasks/{task_id}/draft"
    client.put(base, headers=headers["001"], files={"document": ("template.docx", output.getvalue())})
    async def forbidden(*args):
        raise AssertionError("不符合本任务模板的文件不能交给模型猜测")
    monkeypatch.setattr(ai, "check_compliance", forbidden)
    response = client.post(base + "/ai-submit", headers=headers["001"], json={"expected_revision": 1})
    assert response.status_code == 200
    assert response.json()["passed"] is False
    assert response.json()["submitted"] is False
    assert "字段与当前任务模板不一致" in response.json()["summary"]


@pytest.mark.parametrize("stale", [False, True])
def test_admin_ai_checks_exact_displayed_version(setup, monkeypatch, stale):
    from backend import ai
    client, headers, task_id, template = setup
    doc = fill_template(template, {"学号": "001", "姓名": "示例甲", "综测成绩": "89.5"})
    sid = client.post(f"/api/tasks/{task_id}/submissions", headers=headers["001"],
                      files={"document": ("mine.docx", doc)}).json()["id"]
    endpoint = f"/api/submissions/{sid}/ai-check"
    assert client.post(endpoint, headers=headers["admin"],
                       json={"requirement": "核对姓名", "expected_version": 2}).status_code == 409

    async def suggest(requirement, actual, reference):
        assert actual["学号"] == reference["学号"] == "001"
        if stale:
            with db.connection() as connection:
                connection.execute("UPDATE tasks SET requirements='管理员新要求' WHERE id=?", (task_id,))
        return {"available": True, "explanation": "一致", "changes": {}}
    monkeypatch.setattr(ai, "suggest", suggest)
    response = client.post(endpoint, headers=headers["admin"],
                           json={"requirement": "核对姓名", "expected_version": 1})
    assert response.status_code == (409 if stale else 200)
    if not stale:
        assert response.json()["binding"]["taskId"] == task_id
        assert response.json()["binding"]["userId"] == "001"
