"""backend/accounts.py 的回归测试。

注册与用户目录是权限体系的地基：注册只许造学生、不许由输入决定角色；
名录只给管理员，且不能把密码带出去。这两条被破坏时别处很难补救。
"""

import sys
import time
from io import BytesIO
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import accounts, db  # noqa: E402
from backend.app import password_hash  # noqa: E402

PASSWORD = "password123"


def _ensure_columns():
    """用户表由 app 侧维护；这里只补本测试需要、且尚未存在的列。"""
    with db.connection() as conn:
        existing = {row["name"] for row in conn.execute("PRAGMA table_info(users)")}
    for name in ("display_name", "group_name"):
        if name not in existing:
            with db.connection() as conn:
                conn.execute(f"ALTER TABLE users ADD COLUMN {name} TEXT NOT NULL DEFAULT ''")


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    db.initialize()
    _ensure_columns()
    api = FastAPI()
    api.include_router(accounts.router)

    @api.exception_handler(ValueError)
    async def invalid_input(request, exc):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    return TestClient(api)


def add_user(username, role="student", display_name="", group_name="", password=PASSWORD):
    with db.connection() as conn:
        conn.execute("INSERT INTO users (id, role, password, display_name, group_name) "
                     "VALUES (?,?,?,?,?)",
                     (username, role, password_hash(password), display_name, group_name))


def token_for(username):
    token = "token-" + username
    with db.connection() as conn:
        conn.execute("INSERT INTO sessions VALUES (?,?,?)", (token, username, time.time() + 3600))
    return token


def auth(username):
    return {"Authorization": "Bearer " + token_for(username)}


def body(**overrides):
    data = {"username": "alice", "display_name": "张三", "password": PASSWORD, "group_name": "二班"}
    data.update(overrides)
    return data


def stored(username):
    with db.connection() as conn:
        return dict(conn.execute("SELECT * FROM users WHERE id=?", (username,)).fetchone())


# --- 注册 -------------------------------------------------------------------

def test_register_creates_student(client):
    response = client.post("/api/register", json=body())
    assert response.status_code == 201
    assert response.json() == {"id": "alice", "display_name": "张三", "group_name": "二班"}
    row = stored("alice")
    assert row["role"] == "student"
    assert row["display_name"] == "张三"
    assert row["group_name"] == "二班"


def test_register_stores_verifiable_password_not_plaintext(client):
    client.post("/api/register", json=body())
    row = stored("alice")
    assert row["password"] != PASSWORD
    salt, digest = row["password"].split(":")
    assert password_hash(PASSWORD, salt).split(":")[1] == digest


def test_register_never_returns_password(client):
    payload = client.post("/api/register", json=body()).json()
    assert "password" not in payload
    assert PASSWORD not in str(payload)


def test_duplicate_username_is_conflict(client):
    assert client.post("/api/register", json=body()).status_code == 201
    response = client.post("/api/register", json=body(display_name="李四"))
    assert response.status_code == 409
    assert stored("alice")["display_name"] == "张三", "重复注册不能改动已有账号"


def test_role_cannot_be_escalated_by_input(client):
    response = client.post("/api/register", json=body(role="admin", is_admin=True))
    assert response.status_code == 201
    assert stored("alice")["role"] == "student"
    assert "role" not in response.json()


@pytest.mark.parametrize("username", ["a", "A" * 64, "user.name", "user_name", "user-name", "u1"])
def test_valid_username_shapes(client, username):
    assert client.post("/api/register", json=body(username=username)).status_code == 201


@pytest.mark.parametrize("username", ["", "  ", "a" * 65, "has space", "中文名", "user@x", "user/name", "user+1"])
def test_invalid_username_shape(client, username):
    assert client.post("/api/register", json=body(username=username)).status_code == 422


def test_username_is_trimmed(client):
    assert client.post("/api/register", json=body(username="  alice  ")).status_code == 201
    assert client.get("/api/users", headers=auth_for_admin()).json()[0]["id"] == "alice"


@pytest.mark.parametrize("password,expected", [("a" * 7, 422), ("a" * 8, 201),
                                               ("a" * 128, 201), ("a" * 129, 422), ("", 422)])
def test_password_length_bounds(client, password, expected):
    assert client.post("/api/register", json=body(password=password)).status_code == expected


@pytest.mark.parametrize("field", ["display_name", "group_name"])
def test_blank_profile_fields_are_rejected(client, field):
    assert client.post("/api/register", json=body(**{field: "   "})).status_code == 422


@pytest.mark.parametrize("field", ["display_name", "group_name"])
def test_profile_field_length_is_capped(client, field):
    assert client.post("/api/register", json=body(**{field: "名" * 64})).status_code == 201
    assert client.post("/api/register", json=body(username="bob", **{field: "名" * 65})).status_code == 422


# --- 用户目录 ---------------------------------------------------------------

def auth_for_admin():
    """按需创建管理员并签发会话；多个用例会调用，重复创建就跳过。"""
    with db.connection() as conn:
        exists = conn.execute("SELECT 1 FROM users WHERE id='admin1'").fetchone()
    if not exists:
        add_user("admin1", role="admin", display_name="管理员", group_name="教研室")
    return auth("admin1")


def test_users_requires_login(client):
    assert client.get("/api/users").status_code == 401


def test_users_forbidden_for_student(client):
    add_user("alice")
    assert client.get("/api/users", headers=auth("alice")).status_code == 403


def test_users_returns_public_fields_only(client):
    add_user("alice", display_name="张三", group_name="二班")
    add_user("admin1", role="admin", display_name="管理员", group_name="教研室")
    response = client.get("/api/users", headers=auth("admin1"))
    assert response.status_code == 200
    rows = response.json()
    assert set(rows[0]) == {"id", "display_name", "group_name"}, "不能带出密码或角色"
    assert PASSWORD not in response.text


def test_users_excludes_admins(client):
    """名录是给学生名单用的，管理员不该混进去。"""
    add_user("alice", group_name="二班")
    add_user("admin1", role="admin", group_name="教研室")
    add_user("admin2", role="admin", group_name="二班")
    rows = client.get("/api/users", headers=auth_for_admin()).json()
    assert [row["id"] for row in rows] == ["alice"]


def test_users_filter_by_group_is_exact(client):
    add_user("alice", group_name="二班")
    add_user("bob", group_name="三班")
    add_user("carol", group_name="")
    headers = auth_for_admin()
    assert [row["id"] for row in client.get("/api/users?group_name=二班", headers=headers).json()] == ["alice"]
    assert client.get("/api/users?group_name=二", headers=headers).json() == []
    # 空串按「全部」处理，兼容前端未选班级时的传参。排序为 group_name, id，
    # SQLite 按字节比中文，空组在前，然后「三班」<「二班」。
    assert [row["id"] for row in client.get("/api/users?group_name=", headers=headers).json()] \
        == ["carol", "bob", "alice"]


def test_users_filter_unassigned_group(client):
    add_user("alice", group_name="二班")
    add_user("carol", group_name="")
    add_user("dave", group_name="   ")
    headers = auth_for_admin()
    rows = client.get("/api/users?group_name=__unassigned", headers=headers).json()
    assert [row["id"] for row in rows] == ["carol"], "空组要能单独筛出来，且不含其他组"


def test_users_unassigned_combines_with_search(client):
    add_user("carol", display_name="张三")
    add_user("cathy", display_name="李四")
    add_user("alice", display_name="王五", group_name="二班")
    headers = auth_for_admin()
    rows = client.get("/api/users?group_name=__unassigned&search=ca", headers=headers).json()
    assert [row["id"] for row in rows] == ["carol", "cathy"]


def test_users_search_matches_username_and_display_name(client):
    add_user("alice", display_name="张三", group_name="二班")
    add_user("bob", display_name="李四", group_name="二班")
    headers = auth_for_admin()
    assert [row["id"] for row in client.get("/api/users?search=ali", headers=headers).json()] == ["alice"]
    assert [row["id"] for row in client.get("/api/users?search=李", headers=headers).json()] == ["bob"]


def test_users_search_is_case_insensitive(client):
    add_user("Alice", display_name="张三")
    headers = auth_for_admin()
    assert [row["id"] for row in client.get("/api/users?search=alice", headers=headers).json()] == ["Alice"]


def test_users_search_escapes_wildcards(client):
    add_user("alice")
    add_user("bob")
    headers = auth_for_admin()
    assert client.get("/api/users?search=%25", headers=headers).json() == [], "% 应按字面匹配"
    assert client.get("/api/users?search=_", headers=headers).json() == [], "_ 应按字面匹配"


def test_users_combines_group_and_search(client):
    add_user("alice", display_name="张三", group_name="二班")
    add_user("alex", display_name="王五", group_name="三班")
    headers = auth_for_admin()
    rows = client.get("/api/users?group_name=二班&search=al", headers=headers).json()
    assert [row["id"] for row in rows] == ["alice"]


# --- 导出 -------------------------------------------------------------------

def sheet_rows(response):
    """把导出响应当成 xlsx 读回二维表。

    空串写进 xlsx 后读回来是 None（空单元格），统一归一成 "" 才好和名录比。
    """
    from openpyxl import load_workbook
    sheet = load_workbook(BytesIO(response.content)).active
    return [["" if cell.value is None else cell.value for cell in row] for row in sheet.iter_rows()]


def test_export_requires_login(client):
    assert client.get("/api/users/export").status_code == 401


def test_export_forbidden_for_student(client):
    add_user("alice")
    assert client.get("/api/users/export", headers=auth("alice")).status_code == 403


def test_export_header_and_rows(client):
    add_user("alice", display_name="张三", group_name="二班")
    add_user("bob", display_name="李四", group_name="三班")
    response = client.get("/api/users/export", headers=auth_for_admin())
    assert response.status_code == 200
    assert "spreadsheetml" in response.headers["content-type"]
    assert "users.xlsx" in response.headers["content-disposition"]
    # 排序为 group_name, id；SQLite 的 BINARY 排序按 UTF-8 字节比中文，「三班」<「二班」
    assert sheet_rows(response) == [["用户编号", "姓名", "班级/小组"],
                                    ["bob", "李四", "三班"],
                                    ["alice", "张三", "二班"]]


def test_export_excludes_admins(client):
    add_user("alice")
    add_user("admin2", role="admin")
    rows = sheet_rows(client.get("/api/users/export", headers=auth_for_admin()))
    assert [row[0] for row in rows[1:]] == ["alice"]


def test_export_applies_group_and_search(client):
    add_user("alice", display_name="张三", group_name="二班")
    add_user("alex", display_name="王五", group_name="三班")
    add_user("carol", display_name="赵六", group_name="")
    headers = auth_for_admin()
    assert [row[0] for row in sheet_rows(client.get(f"/api/users/export?group_name=二班", headers=headers))[1:]] \
        == ["alice"]
    assert [row[0] for row in sheet_rows(client.get("/api/users/export?group_name=__unassigned", headers=headers))[1:]] \
        == ["carol"]
    assert [row[0] for row in sheet_rows(client.get("/api/users/export?search=al", headers=headers))[1:]] \
        == ["alex", "alice"]


def test_export_matches_users_list(client):
    """导出与名录必须同源，否则两处筛选规则会悄悄分叉。"""
    add_user("alice", display_name="张三", group_name="二班")
    add_user("bob", display_name="李四", group_name="三班")
    add_user("carol", display_name="王五", group_name="")
    add_user("admin2", role="admin", group_name="二班")
    headers = auth_for_admin()
    for query in ["", "?group_name=二班", "?group_name=__unassigned", "?search=o",
                  "?group_name=&search=", "?group_name=__unassigned&search=ca"]:
        listed = [(row["id"], row["display_name"], row["group_name"])
                  for row in client.get("/api/users" + query, headers=headers).json()]
        exported = [tuple(row) for row in sheet_rows(client.get("/api/users/export" + query, headers=headers))[1:]]
        assert exported == listed, f"筛选条件 {query!r} 下列表与导出不一致"


def test_export_empty_result_keeps_header(client):
    add_user("alice", group_name="二班")
    rows = sheet_rows(client.get("/api/users/export?group_name=不存在的组", headers=auth_for_admin()))
    assert rows == [["用户编号", "姓名", "班级/小组"]]
