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
                connection.execute("INSERT INTO users VALUES(?,?,?)",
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
