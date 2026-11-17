"""Multiple administrators without public privilege escalation or task sharing."""

import json

import pytest

from backend import db
from backend.app import password_hash
from test_workflow import setup
from test_files import word


def payload(**changes):
    return dict(username="second-admin", display_name="虚构管理员", group_name="测试办公室",
                password="AdminTestOnly2026!") | changes


@pytest.mark.parametrize("actor, status", [(None, 401), ("001", 403), ("first", 403), ("last", 403)])
def test_list_and_create_require_administrator(setup, actor, status):
    client, headers, _, _ = setup
    auth = headers[actor] if actor else {}
    assert client.get('/api/admin-accounts', headers=auth).status_code == status
    assert client.post('/api/admin-accounts', headers=auth, json=payload()).status_code == status
    with db.connection() as connection:
        assert connection.execute("SELECT 1 FROM users WHERE id='second-admin'").fetchone() is None


def test_new_admin_can_login_and_manage_own_task_only(setup):
    client, headers, old_task, _ = setup
    result = client.post('/api/admin-accounts', headers=headers['admin'], json=payload())
    assert result.status_code == 201, result.text
    assert result.json() == {'id': 'second-admin', 'display_name': '虚构管理员', 'group_name': '测试办公室'}
    with db.connection() as connection:
        account = connection.execute("SELECT * FROM users WHERE id='second-admin'").fetchone()
        assert account['role'] == 'admin'
        assert account['password'] == password_hash(payload()['password'], account['password'].split(':')[0])
        assert payload()['password'] not in account['password']
    login = client.post('/api/login', json={'username': 'second-admin', 'password': payload()['password']})
    assert login.status_code == 200
    assert login.json()['user']['role'] == 'admin'
    second = {'Authorization': 'Bearer ' + login.json()['token']}
    assert client.get('/api/me', headers=second).json()['can_operate_tasks'] is True
    listing = client.get('/api/admin-accounts', headers=second)
    assert [row['id'] for row in listing.json()] == ['admin', 'second-admin']
    assert all(set(row) == {'id', 'display_name', 'group_name'} for row in listing.json())
    assert payload()['password'] not in listing.text
    assert client.get('/api/tasks', headers=second).json() == []
    assert client.get(f'/api/tasks/{old_task}', headers=second).status_code == 403
    created = client.post('/api/collections', headers=second,
        data={'title': '第二管理员任务', 'requirements': '提交总结',
              'recipients': json.dumps(['001']), 'roles': json.dumps(['template'])},
        files=[('files', ('模板.docx', word()))])
    assert created.status_code == 201, created.text
    task = created.json()['id']
    assert client.get(f'/api/tasks/{task}', headers=second).status_code == 200
    assert client.get(f'/api/tasks/{task}', headers=headers['admin']).status_code == 403
    assert client.post(f'/api/tasks/{task}/publish', headers=second).status_code == 200
    assert client.get(f'/api/tasks/{task}', headers=headers['001']).status_code == 200
    # Creating admins is available to every admin; public registration remains separate.
    assert client.post('/api/admin-accounts', headers=second, json=payload(username='third-admin')).status_code == 201
    assert all(row['id'] not in ['admin', 'second-admin', 'third-admin']
               for row in client.get('/api/users', headers=second).json())


@pytest.mark.parametrize('username', ['admin', '001', 'second-admin'])
def test_duplicates_never_overwrite_or_promote(setup, username):
    client, headers, _, _ = setup
    if username == 'second-admin':
        assert client.post('/api/admin-accounts', headers=headers['admin'], json=payload()).status_code == 201
    with db.connection() as connection:
        before = dict(connection.execute('SELECT * FROM users WHERE id=?', (username,)).fetchone())
    result = client.post('/api/admin-accounts', headers=headers['admin'], json=payload(username=username))
    assert result.status_code == 409
    with db.connection() as connection:
        assert dict(connection.execute('SELECT * FROM users WHERE id=?', (username,)).fetchone()) == before


@pytest.mark.parametrize('change', [
    {'username': ''}, {'username': 'bad account'}, {'username': 'x' * 65},
    {'display_name': '  '}, {'display_name': '名' * 65}, {'group_name': '组' * 65},
    {'password': 'short'}, {'password': 'p' * 129}, {'role': 'student'},
])
def test_admin_validation(setup, change):
    client, headers, _, _ = setup
    assert client.post('/api/admin-accounts', headers=headers['admin'], json=payload(**change)).status_code == 422
    assert len(client.get('/api/admin-accounts', headers=headers['admin']).json()) == 1


def test_optional_group_and_trimmed_identity(setup):
    client, headers, _, _ = setup
    data = payload(username='  new-admin  ', display_name=' 测试姓名 ', group_name='   ')
    response = client.post('/api/admin-accounts', headers=headers['admin'], json=data)
    assert response.status_code == 201
    assert response.json() == {'id': 'new-admin', 'display_name': '测试姓名', 'group_name': ''}


def test_public_registration_cannot_create_admin(setup):
    client, _, _, _ = setup
    result = client.post('/api/register', json=payload(username='public-user', role='admin'))
    assert result.status_code == 201
    with db.connection() as connection:
        assert connection.execute("SELECT role FROM users WHERE id='public-user'").fetchone()['role'] == 'student'
