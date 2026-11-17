import asyncio
import pytest

from backend import db, bundle_ai
from backend.app import password_hash
from test_files import collection, uploaded, word
from test_workflow import setup


def publication(client, headers, task_id):
    return client.get('/api/tasks/'+task_id, headers=headers['admin']).json()['publication_revision']


def withdraw(client, headers, task_id):
    return client.post(f'/api/tasks/{task_id}/withdraw', headers=headers['admin'],
                       json={'expected_revision': publication(client, headers, task_id)})


def test_withdraw_pauses_collection_and_republish_preserves_data(collection):
    client, headers, task_id = collection
    own = uploaded(collection, [('成品.docx', word())])
    response = withdraw(client, headers, task_id)
    assert response.status_code == 200
    assert response.json()['withdrawn'] and not response.json()['published']
    assert task_id not in [r['id'] for r in client.get('/api/tasks', headers=headers['001']).json()]
    admin_task = client.get('/api/tasks/'+task_id, headers=headers['admin']).json()
    assert admin_task['withdrawn'] and not admin_task['published']
    assert client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'], json={'expected_revision': 1}).status_code == 404
    assert client.post(f'/api/tasks/{task_id}/my-files', headers=headers['001'], data={'expected_revision': 1},
                       files=[('files', ('新文件.docx', word()))]).status_code == 404
    result = client.post(f'/api/tasks/{task_id}/publish', headers=headers['admin'],
                         json={'expected_revision': admin_task['publication_revision']})
    assert result.status_code == 200 and not result.json()['withdrawn']
    assert client.get(f'/api/tasks/{task_id}/my-files', headers=headers['001']).json() == own


def test_withdraw_owner_only_and_revision_checked(collection):
    client, headers, task_id = collection
    revision = publication(client, headers, task_id)
    for identity in ['001', 'first']:
        assert client.post(f'/api/tasks/{task_id}/withdraw', headers=headers[identity], json={'expected_revision': revision}).status_code == 403
    with db.connection() as conn:
        conn.execute('INSERT INTO users(id,role,password) VALUES(?,?,?)', ('other-admin', 'admin', password_hash('test-password')))
    token = client.post('/api/login', json={'username': 'other-admin', 'password': 'test-password'}).json()['token']
    assert client.post(f'/api/tasks/{task_id}/withdraw', headers={'Authorization': 'Bearer '+token}, json={'expected_revision': revision}).status_code == 403
    assert withdraw(client, headers, task_id).status_code == 200
    assert client.post(f'/api/tasks/{task_id}/withdraw', headers=headers['admin'], json={'expected_revision': revision}).status_code == 409
    assert client.post(f'/api/tasks/{task_id}/publish', headers=headers['admin'], json={'expected_revision': revision}).status_code == 409
    with db.connection() as conn:
        assert conn.execute("SELECT count(*) FROM task_publication_history WHERE task_id=? AND action='withdraw'", (task_id,)).fetchone()[0] == 1


def test_withdraw_preserves_submission_and_pauses_review(collection):
    client, headers, task_id = collection
    own = uploaded(collection, [('成品.docx', word())])
    sid = client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    before = client.get(f'/api/submissions/{sid}/versions/1', headers=headers['admin']).content
    assert withdraw(client, headers, task_id).status_code == 200
    result = client.post(f'/api/submissions/{sid}/reviews', headers=headers['admin'],
                         json={'expected_version': 1, 'stage': 'admin', 'decision': 'approve'})
    assert result.status_code == 409
    assert client.get(f'/api/submissions/{sid}', headers=headers['admin']).json()['allowed_review_stage'] is None
    assert client.get(f'/api/submissions/{sid}/versions/1', headers=headers['admin']).content == before
    client.post(f'/api/tasks/{task_id}/publish', headers=headers['admin']).raise_for_status()
    assert client.get(f'/api/tasks/{task_id}/my-files', headers=headers['001']).json() == own


@pytest.mark.parametrize('republish', [False, True])
def test_withdraw_during_ai_never_submits_even_if_republished(collection, monkeypatch, republish):
    client, headers, task_id = collection
    uploaded(collection, [('成品.docx', word())])
    async def check(*args):
        response = await asyncio.to_thread(withdraw, client, headers, task_id)
        assert response.status_code == 200
        if republish:
            response = await asyncio.to_thread(client.post, f'/api/tasks/{task_id}/publish', headers=headers['admin'])
            response.raise_for_status()
        return {'available': True, 'passed': True, 'issues': []}
    monkeypatch.setattr(bundle_ai, 'check_bundle', check)
    result = client.post(f'/api/tasks/{task_id}/files/ai-submit', headers=headers['001'], json={'expected_revision': 1})
    assert result.status_code == (409 if republish else 404)
    assert client.get(f'/api/tasks/{task_id}/submissions', headers=headers['admin']).json() == []


def test_delete_goes_to_private_recycle_bin_and_restores_bytes(collection):
    client, headers, task_id = collection
    data = word('姓名：虚构用户；原始内容')
    own = uploaded(collection, [('旧文件.docx', data)])
    fid = own['files'][0]['id']
    path = '/api/user-files/'+fid
    assert client.patch(path, headers=headers['001'], json={'action': 'delete', 'expected_revision': 1}).status_code == 200
    trash = client.get('/api/recycle-bin', headers=headers['001']).json()
    assert len(trash) == 1 and trash[0]['id'] == fid and trash[0]['can_restore'] and trash[0]['deleted_at']
    assert trash[0]['task_title'] == '任意格式任务'
    assert client.get('/api/recycle-bin', headers=headers['002']).json() == []
    assert client.get('/api/recycle-bin', headers=headers['admin']).status_code == 403
    assert client.get('/api/recycle-bin').status_code == 401
    assert client.get('/api/recycle-bin/'+fid+'/download', headers=headers['002']).status_code == 404
    assert client.get('/api/recycle-bin/'+fid+'/download', headers=headers['001']).content == data
    assert client.get(path+'/download', headers=headers['001']).status_code == 404
    assert client.patch(path, headers=headers['002'], json={'action': 'restore', 'expected_revision': 2}).status_code == 404
    assert client.patch(path, headers=headers['001'], json={'action': 'restore', 'expected_revision': 1}).status_code == 409
    assert client.patch(path, headers=headers['001'], json={'action': 'restore', 'expected_revision': 2}).status_code == 200
    assert client.get('/api/recycle-bin', headers=headers['001']).json() == []
    assert client.get(path+'/download', headers=headers['001']).content == data


@pytest.mark.parametrize('available', [True, False])
def test_failed_ai_does_not_automatically_delete(collection, monkeypatch, available):
    client, headers, task_id = collection
    own = uploaded(collection, [('成品.docx', word())])
    async def check(*args): return {'available': available, 'passed': False, 'issues': [{'field': '内容', 'message': '请修改'}]}
    monkeypatch.setattr(bundle_ai, 'check_bundle', check)
    result = client.post(f'/api/tasks/{task_id}/files/ai-submit', headers=headers['001'], json={'expected_revision': 1})
    assert result.status_code == 200 and not result.json()['submitted']
    assert client.get(f'/api/tasks/{task_id}/my-files', headers=headers['001']).json() == own
    assert client.get('/api/recycle-bin', headers=headers['001']).json() == []


def test_manual_return_then_delete_keeps_old_version(collection):
    client, headers, task_id = collection
    data = word('姓名：虚构用户；旧版本')
    own = uploaded(collection, [('成品.docx', data)])
    fid = own['files'][0]['id']
    sid = client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    client.post(f'/api/submissions/{sid}/reviews', headers=headers['admin'],
                json={'expected_version': 1, 'stage': 'admin', 'decision': 'return', 'opinion': '修改后再提交'}).raise_for_status()
    assert client.get('/api/recycle-bin', headers=headers['001']).json() == []
    client.patch('/api/user-files/'+fid, headers=headers['001'], json={'action': 'delete', 'expected_revision': 1}).raise_for_status()
    client.post(f'/api/tasks/{task_id}/my-files', headers=headers['001'], data={'expected_revision': 2},
                files=[('files', ('新成品.docx', word('姓名：虚构用户；新版本')))]).raise_for_status()
    client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'], json={'expected_revision': 3, 'expected_version': 1}).raise_for_status()
    assert client.get(f'/api/submissions/{sid}/versions/1/files/{fid}', headers=headers['001']).content == data
    trash = client.get('/api/recycle-bin', headers=headers['001']).json()
    assert len(trash) == 1 and not trash[0]['can_restore']
    assert client.patch('/api/user-files/'+fid, headers=headers['001'], json={'action': 'restore', 'expected_revision': 3}).status_code == 409


def test_withdrawn_task_bin_download_allowed_but_restore_paused(collection):
    client, headers, task_id = collection
    fid = uploaded(collection, [('成品.docx', word())])['files'][0]['id']
    client.patch('/api/user-files/'+fid, headers=headers['001'], json={'action': 'delete', 'expected_revision': 1}).raise_for_status()
    withdraw(client, headers, task_id).raise_for_status()
    assert not client.get('/api/recycle-bin', headers=headers['001']).json()[0]['can_restore']
    assert client.get('/api/recycle-bin/'+fid+'/download', headers=headers['001']).status_code == 200
    assert client.patch('/api/user-files/'+fid, headers=headers['001'], json={'action': 'restore', 'expected_revision': 2}).status_code == 404
    client.post(f'/api/tasks/{task_id}/publish', headers=headers['admin']).raise_for_status()
    assert client.get('/api/recycle-bin', headers=headers['001']).json()[0]['can_restore']


def test_legacy_update_does_not_overwrite_recycled_file(setup):
    from backend.file_migration import sync_legacy_draft
    client, headers, task_id, template = setup
    with db.connection() as conn:
        sync_legacy_draft(conn, task_id, '001', b'old-document', 'earlier')
        row = conn.execute('SELECT id FROM user_files WHERE task_id=? AND user_id=?', (task_id, '001')).fetchone()
        conn.execute('UPDATE user_files SET deleted=1 WHERE id=?', (row['id'],))
        sync_legacy_draft(conn, task_id, '001', b'new-document', 'later')
    db.initialize()
    with db.connection() as conn:
        rows = conn.execute('SELECT document,deleted FROM user_files WHERE task_id=? AND user_id=? ORDER BY created', (task_id, '001')).fetchall()
        assert [(r['document'], r['deleted']) for r in rows] == [(b'old-document', 1), (b'new-document', 0)]
