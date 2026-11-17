import sqlite3

import pytest

from backend import db
from test_files import collection, uploaded, word
from test_workflow import setup
from test_task_operations import action, detail


def payload(*items):
    return {'confirmation': '永久删除', 'items': [{'id': identity, 'expected_revision': revision} for identity, revision in items]}


def archive(collection):
    client, headers, task = collection
    return action(client, headers, task, 'delete').json()['publication_revision']


@pytest.mark.parametrize('actor', ['admin', 'first', 'last'])
def test_purge_task_removes_all_children_not_other_tasks_or_accounts(collection, setup, actor):
    client, headers, task = collection
    client.put(f'/api/tasks/{task}/review-config', headers=headers['admin'], json={
        'mode': 'two_stage', 'initial_reviewer_id': 'first', 'final_reviewer_id': 'last', 'expected_revision': 0}).raise_for_status()
    uploaded(collection, [('文件.docx', word())])
    sid = client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    with db.connection() as conn:
        conn.execute('INSERT INTO reviews(submission_id,version,actor,stage,decision,opinion,created) VALUES(?,1,?,?,?,?,?)',
                     (sid, 'first', 'initial', 'return', '修改', 'test'))
        conn.execute('INSERT INTO drafts VALUES(?,?,?,1,NULL,?)', (task, '001', b'draft', 'test'))
        conn.execute('INSERT INTO ai_checks(task_id,user_id,revision,result,submission_id,version,created) VALUES(?,?,1,?,?,1,?)',
                     (task, '001', '{}', sid, 'test'))
        conn.execute('INSERT INTO bundle_checks(task_id,user_id,result,created) VALUES(?,?,?,?)', (task, '001', '{}', 'test'))
        users = conn.execute('SELECT count(*) FROM users').fetchone()[0]
    rev = archive(collection)
    response = client.post('/api/tasks/purge', headers=headers[actor], json=payload((task, rev)))
    assert response.status_code == 200, response.text
    assert response.json()['deleted'] == [task]
    with db.connection() as conn:
        for table in ['ai_checks', 'bundle_checks', 'drafts', 'file_drafts', 'user_files', 'task_files',
                      'review_config_history', 'task_publication_history', 'submissions']:
            assert conn.execute(f'SELECT count(*) FROM {table} WHERE task_id=?', (task,)).fetchone()[0] == 0
        for table in ['version_files', 'reviews', 'versions']:
            assert conn.execute(f'SELECT count(*) FROM {table} WHERE submission_id=?', (sid,)).fetchone()[0] == 0
        assert not conn.execute('SELECT 1 FROM tasks WHERE id=?', (task,)).fetchone()
        assert conn.execute('SELECT 1 FROM tasks WHERE id=?', (setup[2],)).fetchone()
        assert conn.execute('SELECT count(*) FROM users').fetchone()[0] == users
        assert conn.execute('PRAGMA foreign_key_check').fetchall() == []
    assert action(client, headers, task, 'restore', actor, rev).status_code == 404
    assert client.post('/api/tasks/purge', headers=headers[actor], json=payload((task, rev))).status_code == 404


def test_purge_tasks_requires_scope_archived_revision_and_confirmation(collection):
    client, headers, task = collection
    rev = detail(client, headers, task)['publication_revision']
    assert client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev))).status_code == 409
    rev = archive(collection)
    for actor in ['001', 'first', 'last']:
        assert client.post('/api/tasks/purge', headers=headers[actor], json=payload((task, rev))).status_code == 403
    assert client.post('/api/tasks/purge', json=payload((task, rev))).status_code == 401
    for body in [payload(), payload((task, rev), (task, rev)), {**payload((task, rev)), 'confirmation': '确定'}]:
        assert client.post('/api/tasks/purge', headers=headers['admin'], json=body).status_code == 422
    assert client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev - 1))).status_code == 409
    action(client, headers, task, 'restore', revision=rev).raise_for_status()
    assert client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev))).status_code == 409


def test_task_batch_is_atomic_and_deletes_multiple_tasks(collection, setup):
    client, headers, task = collection
    other = setup[2]
    rev = archive(collection)
    other_rev = action(client, headers, other, 'delete').json()['publication_revision']
    assert client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev), (other, other_rev-1))).status_code == 409
    # A database failure after deleting child rows must also roll everything back.
    with db.connection() as conn:
        conn.execute("CREATE TRIGGER refuse_purge BEFORE DELETE ON tasks BEGIN SELECT RAISE(ABORT, 'test'); END")
    with pytest.raises(sqlite3.IntegrityError):
        client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev)))
    with db.connection() as conn:
        assert conn.execute('SELECT 1 FROM task_files WHERE task_id=?', (task,)).fetchone()
        conn.execute('DROP TRIGGER refuse_purge')
    result = client.post('/api/tasks/purge', headers=headers['admin'], json=payload((task, rev), (other, other_rev)))
    assert result.status_code == 200 and len(result.json()['deleted']) == 2


def trash(collection):
    client, headers, task = collection
    files = uploaded(collection, [('甲.docx', word()), ('乙.docx', word())])['files']
    for revision, file in enumerate(files, 1):
        client.patch('/api/user-files/'+file['id'], headers=headers['001'],
                     json={'action': 'delete', 'expected_revision': revision}).raise_for_status()
    return files, 3


@pytest.mark.parametrize('batch', [False, True])
def test_recycle_purge_single_or_batch_and_revision(collection, batch):
    client, headers, task = collection
    files, rev = trash(collection)
    selected = files if batch else files[:1]
    body = payload(*[(file['id'], rev) for file in selected])
    response = client.post('/api/recycle-bin/purge', headers=headers['001'], json=body)
    assert response.status_code == 200, response.text
    for file in selected:
        assert client.get('/api/recycle-bin/'+file['id']+'/download', headers=headers['001']).status_code == 404
        assert client.patch('/api/user-files/'+file['id'], headers=headers['001'], json={'action': 'restore', 'expected_revision': rev+1}).status_code == 404
    with db.connection() as conn:
        assert conn.execute('SELECT revision FROM file_drafts WHERE task_id=? AND user_id=?', (task, '001')).fetchone()[0] == rev + 1
    remaining = client.get('/api/recycle-bin', headers=headers['001']).json()
    assert len(remaining) == (0 if batch else 1)


def test_recycle_permissions_and_mixed_batch_are_atomic(collection):
    client, headers, task = collection
    files, rev = trash(collection)
    body = payload((files[0]['id'], rev))
    assert client.post('/api/recycle-bin/purge', headers=headers['002'], json=body).status_code == 404
    assert client.post('/api/recycle-bin/purge', headers=headers['admin'], json=body).status_code == 403
    assert client.post('/api/recycle-bin/purge', json=body).status_code == 401
    assert client.post('/api/recycle-bin/purge', headers=headers['001'], json=payload((files[0]['id'], rev), ('missing', rev))).status_code == 404
    assert len(client.get('/api/recycle-bin', headers=headers['001']).json()) == 2
    client.patch('/api/user-files/'+files[1]['id'], headers=headers['001'], json={'action': 'restore', 'expected_revision': rev}).raise_for_status()
    assert client.post('/api/recycle-bin/purge', headers=headers['001'], json=body).status_code == 409
    assert client.post('/api/recycle-bin/purge', headers=headers['001'], json=payload(*[(f['id'], rev+1) for f in files])).status_code == 409
    assert len(client.get('/api/recycle-bin', headers=headers['001']).json()) == 1


def test_recycle_purge_preserves_submitted_history(collection):
    client, headers, task = collection
    fid = uploaded(collection, [('历史.docx', word())])['files'][0]['id']
    sid = client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'], json={'expected_revision': 1}).json()['id']
    history = client.get(f'/api/submissions/{sid}/versions/1', headers=headers['admin']).content
    client.post(f'/api/submissions/{sid}/reviews', headers=headers['admin'], json={
        'expected_version': 1, 'stage': 'admin', 'decision': 'return', 'opinion': '修改'}).raise_for_status()
    client.patch('/api/user-files/'+fid, headers=headers['001'], json={'action': 'delete', 'expected_revision': 1}).raise_for_status()
    client.post('/api/recycle-bin/purge', headers=headers['001'], json=payload((fid, 2))).raise_for_status()
    assert client.get(f'/api/submissions/{sid}/versions/1', headers=headers['admin']).content == history


@pytest.mark.parametrize('newer_draft', [False, True])
def test_purge_legacy_copy_does_not_leave_old_draft_or_erase_newer_draft(collection, newer_draft):
    client, headers, task = collection
    files, rev = trash(collection)
    fid = files[0]['id']
    with db.connection() as conn:
        conn.execute('UPDATE user_files SET legacy=1 WHERE id=?', (fid,))
        original = conn.execute('SELECT document FROM user_files WHERE id=?', (fid,)).fetchone()[0]
        conn.execute('INSERT INTO drafts VALUES(?,?,?,1,NULL,?)',
                     (task, '001', b'newer draft' if newer_draft else original, 'test'))
    client.post('/api/recycle-bin/purge', headers=headers['001'], json=payload((fid, rev))).raise_for_status()
    with db.connection() as conn:
        saved = conn.execute('SELECT document FROM drafts WHERE task_id=? AND student_id=?', (task, '001')).fetchone()
        assert (saved[0] == b'newer draft') if newer_draft else saved is None


def test_batch_recycle_purge_across_tasks(collection, setup):
    client, headers, task = collection
    files, rev = trash(collection)
    other = setup[2]
    with db.connection() as conn:
        conn.execute("INSERT INTO user_files(id,task_id,user_id,name,mime,document,deleted,created) VALUES('other-file',?,'001','其他任务.docx','test',?,1,'test')", (other, b'other'))
        conn.execute("INSERT INTO file_drafts VALUES(?,'001',5)", (other,))
    client.post('/api/recycle-bin/purge', headers=headers['001'],
                json=payload((files[0]['id'], rev), ('other-file', 5))).raise_for_status()
    with db.connection() as conn:
        assert conn.execute("SELECT revision FROM file_drafts WHERE task_id=? AND user_id='001'", (task,)).fetchone()[0] == rev+1
        assert conn.execute("SELECT revision FROM file_drafts WHERE task_id=? AND user_id='001'", (other,)).fetchone()[0] == 6
