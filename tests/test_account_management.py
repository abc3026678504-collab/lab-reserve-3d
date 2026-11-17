import asyncio
import json
import sqlite3

import pytest

from backend import db, bundle_ai
from test_workflow import setup
from test_files import collection, uploaded, word


def remove(client, headers, identity='001', revision=0, actor='admin'):
    return client.request('DELETE', '/api/users/' + identity, headers=headers[actor],
                          json={'expected_revision': revision, 'confirmation': '删除用户'})


def test_rename_updates_directory_identity_and_task_copy(collection):
    client, headers, task = collection
    result = client.patch('/api/users/001', headers=headers['admin'],
                          json={'display_name': '  新姓名  ', 'expected_revision': 0})
    assert result.status_code == 200 and result.json()['display_name'] == '新姓名'
    account = client.get('/api/users/001', headers=headers['admin']).json()
    assert set(account) == {'id', 'display_name', 'group_name', 'account_revision'}
    assert account['id'] == '001' and account['account_revision'] == 1
    assert client.get('/api/me', headers=headers['001']).json()['display_name'] == '新姓名'
    task_data = client.get('/api/tasks/' + task, headers=headers['admin']).json()
    assert task_data['roster'][0]['姓名'] == '新姓名'
    # Imported structured task rows are evidence, not directory copies.
    with db.connection() as conn:
        original = conn.execute("SELECT roster FROM tasks WHERE collection_mode='structured'").fetchone()[0]
        assert json.loads(original)[0]['姓名'] == '示例甲'


def test_password_reset_invalidates_all_old_sessions_and_never_returns_password(setup):
    client, headers, task, _ = setup
    extra = client.post('/api/login', json={'username': '001', 'password': 'test-password'}).json()['token']
    new = 'NewOnlyTest2026!'
    result = client.post('/api/users/001/password', headers=headers['admin'],
                         json={'password': new, 'expected_revision': 0})
    assert result.status_code == 200 and new not in result.text
    for authorization in [headers['001'], {'Authorization': 'Bearer ' + extra}]:
        assert client.get('/api/me', headers=authorization).status_code == 401
    assert client.post('/api/login', json={'username': '001', 'password': 'test-password'}).status_code == 401
    assert client.post('/api/login', json={'username': '001', 'password': new}).status_code == 200
    with db.connection() as conn:
        stored = conn.execute("SELECT password FROM users WHERE id='001'").fetchone()[0]
        assert stored != new and new not in stored
    assert client.get('/api/me', headers=headers['002']).status_code == 200


@pytest.mark.parametrize('actor', ['001', 'first', 'last'])
def test_only_admin_can_manage_accounts(setup, actor):
    client, headers, _, _ = setup
    assert client.get('/api/users/002', headers=headers[actor]).status_code == 403
    assert client.patch('/api/users/002', headers=headers[actor], json={'display_name': '改名', 'expected_revision': 0}).status_code == 403
    assert client.post('/api/users/002/password', headers=headers[actor], json={'password': 'new-password', 'expected_revision': 0}).status_code == 403
    assert remove(client, headers, '002', actor=actor).status_code == 403


def test_validations_protected_roles_and_stale_revision(setup):
    client, headers, _, _ = setup
    for identity in ['admin', 'first', 'last']:
        assert remove(client, headers, identity).status_code == 403
        assert client.patch('/api/users/'+identity, headers=headers['admin'], json={'display_name': '改名', 'expected_revision': 0}).status_code == 403
    for name in ['', '   ', '字' * 65]:
        assert client.patch('/api/users/001', headers=headers['admin'], json={'display_name': name, 'expected_revision': 0}).status_code == 422
    for password in ['', '1234567', 'x'*129]:
        assert client.post('/api/users/001/password', headers=headers['admin'], json={'password': password, 'expected_revision': 0}).status_code == 422
    assert client.patch('/api/users/001', headers=headers['admin'], json={'display_name': '改名', 'expected_revision': 0, 'role': 'admin'}).status_code == 422
    assert client.request('DELETE', '/api/users/001', headers=headers['admin'], json={'expected_revision': 0}).status_code == 422
    assert client.request('DELETE', '/api/users/001', json={'expected_revision': 0, 'confirmation': '删除用户'}).status_code == 401
    client.patch('/api/users/001', headers=headers['admin'], json={'display_name': '新姓名', 'expected_revision': 0}).raise_for_status()
    assert remove(client, headers).status_code == 409
    assert client.post('/api/users/001/password', headers=headers['admin'], json={'password': 'new-password', 'expected_revision': 0}).status_code == 409
    assert client.get('/api/users/missing', headers=headers['admin']).status_code == 404


def test_delete_account_removes_own_data_preserves_other_users_and_sources(collection):
    client, headers, task = collection
    own = uploaded(collection, [('个人文件.docx', word())])
    sid = client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    with db.connection() as conn:
        conn.execute('INSERT INTO drafts VALUES(?,?,?,1,NULL,?)', (task, '001', b'own', 'test'))
        conn.execute('INSERT INTO ai_checks(task_id,user_id,revision,result,submission_id,version,created) VALUES(?,?,1,?,?,1,?)', (task, '001', '{}', sid, 'test'))
        conn.execute('INSERT INTO bundle_checks(task_id,user_id,result,created) VALUES(?,?,?,?)', (task, '001', '{}', 'test'))
        conn.execute("INSERT INTO reviews(submission_id,version,actor,stage,decision,opinion,created) VALUES(?,1,'admin','admin','approve','OK','test')", (sid,))
        conn.execute('INSERT INTO drafts VALUES(?,?,?,1,NULL,?)', (task, '002', b'keep', 'test'))
        sources = [tuple(row) for row in conn.execute('SELECT * FROM task_files ORDER BY id')]
    assert remove(client, headers).status_code == 200
    assert client.get('/api/me', headers=headers['001']).status_code == 401
    assert client.post('/api/login', json={'username': '001', 'password': 'test-password'}).status_code == 401
    assert '001' not in [u['id'] for u in client.get('/api/users', headers=headers['admin']).json()]
    with db.connection() as conn:
        for table, column in [('users', 'id'), ('sessions', 'user_id'), ('drafts', 'student_id'), ('submissions', 'student_id'),
                              ('ai_checks', 'user_id'), ('bundle_checks', 'user_id'), ('file_drafts', 'user_id'), ('user_files', 'user_id')]:
            assert conn.execute(f'SELECT count(*) FROM {table} WHERE {column}=?', ('001',)).fetchone()[0] == 0
        for table in ['versions', 'version_files', 'reviews']:
            assert not conn.execute(f'SELECT 1 FROM {table} WHERE submission_id=?', (sid,)).fetchone()
        assert conn.execute("SELECT document FROM drafts WHERE student_id='002'").fetchone()[0] == b'keep'
        assert [tuple(row) for row in conn.execute('SELECT * FROM task_files ORDER BY id')] == sources
        for row in conn.execute('SELECT roster FROM tasks'):
            assert all(person['学号'] != '001' for person in json.loads(row[0]))
        assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
    assert remove(client, headers).status_code == 404
    client.post('/api/register', json={'username': '001', 'display_name': '新账号', 'group_name': '新组', 'password': 'test-password'}).raise_for_status()
    token = client.post('/api/login', json={'username': '001', 'password': 'test-password'}).json()['token']
    assert client.get('/api/tasks', headers={'Authorization': 'Bearer ' + token}).json() == []


def test_deleting_assigned_user_hands_review_back_to_admin(collection):
    client, headers, task = collection
    client.post('/api/register', json={'username': 'helper', 'display_name': '协助审核', 'group_name': '组', 'password': 'test-password'}).raise_for_status()
    client.put(f'/api/tasks/{task}/review-config', headers=headers['admin'], json={
        'mode': 'two_stage', 'initial_reviewer_id': 'helper', 'final_reviewer_id': 'last', 'expected_revision': 0}).raise_for_status()
    uploaded(collection, [('个人文件.docx', word())])
    sid = client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    assert remove(client, headers, 'helper').status_code == 200
    task_data = client.get('/api/tasks/'+task, headers=headers['admin']).json()
    assert task_data['review_mode'] == 'admin'
    assert task_data['initial_reviewer_id'] is None and task_data['final_reviewer_id'] is None
    assert client.get('/api/submissions/'+sid, headers=headers['admin']).json()['status'] == 'pending_admin'


def test_failed_delete_rolls_back_account_data_and_sessions(collection):
    client, headers, task = collection
    uploaded(collection, [('文件.docx', word())])
    with db.connection() as conn:
        conn.execute("CREATE TRIGGER reject_delete BEFORE DELETE ON users BEGIN SELECT RAISE(ABORT, 'test'); END")
    with pytest.raises(sqlite3.IntegrityError):
        remove(client, headers)
    assert client.get('/api/me', headers=headers['001']).status_code == 200
    assert client.get(f'/api/tasks/{task}/my-files', headers=headers['001']).json()['files']


def test_rename_during_ai_invalidates_result(collection, monkeypatch):
    client, headers, task = collection
    uploaded(collection, [('文件.docx', word())])
    async def changed(*args):
        result = await asyncio.to_thread(client.patch, '/api/users/001', headers=headers['admin'],
                                         json={'display_name': '不同姓名', 'expected_revision': 0})
        result.raise_for_status()
        return {'available': True, 'passed': True, 'issues': []}
    monkeypatch.setattr(bundle_ai, 'check_bundle', changed)
    response = client.post(f'/api/tasks/{task}/files/ai-submit', headers=headers['001'], json={'expected_revision': 1})
    assert response.status_code == 409
    assert client.get(f'/api/tasks/{task}/submissions', headers=headers['admin']).json() == []


@pytest.mark.parametrize('identity', ['export', '.', '..'])
def test_query_endpoint_handles_ids_that_are_reserved_url_paths(setup, identity):
    client, headers, _, _ = setup
    client.post('/api/register', json={'username': identity, 'display_name': '测试姓名', 'group_name': '组', 'password': 'test-password'}).raise_for_status()
    params = {'identity': identity}
    response = client.get('/api/user-account', params=params, headers=headers['admin'])
    assert response.status_code == 200 and response.json()['id'] == identity
    client.patch('/api/user-account', params=params, headers=headers['admin'], json={'display_name': '改名', 'expected_revision': 0}).raise_for_status()
    client.post('/api/user-account/password', params=params, headers=headers['admin'], json={'password': 'new-password', 'expected_revision': 1}).raise_for_status()
    client.request('DELETE', '/api/user-account', params=params, headers=headers['admin'], json={'confirmation': '删除用户', 'expected_revision': 2}).raise_for_status()


def test_delete_during_ai_never_recreates_user_data(collection, monkeypatch):
    client, headers, task = collection
    uploaded(collection, [('文件.docx', word())])
    async def deleted(*args):
        response = await asyncio.to_thread(remove, client, headers)
        response.raise_for_status()
        return {'available': True, 'passed': True, 'issues': []}
    monkeypatch.setattr(bundle_ai, 'check_bundle', deleted)
    result = client.post(f'/api/tasks/{task}/files/ai-submit', headers=headers['001'], json={'expected_revision': 1})
    assert result.status_code in (401, 404, 409)
    with db.connection() as conn:
        assert not conn.execute("SELECT 1 FROM users WHERE id='001'").fetchone()
        assert not conn.execute("SELECT 1 FROM submissions WHERE student_id='001'").fetchone()
