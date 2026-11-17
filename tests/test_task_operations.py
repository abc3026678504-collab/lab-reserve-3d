import pytest

from backend import db
from test_files import collection, uploaded, word
from test_workflow import setup


def detail(client, headers, task):
    return client.get('/api/tasks/' + task, headers=headers['admin']).json()


def action(client, headers, task, verb, actor='admin', revision=None):
    if revision is None:
        revision = detail(client, headers, task)['publication_revision']
    return client.post(f'/api/tasks/{task}/{verb}', headers=headers[actor],
                       json={'expected_revision': revision})


def settings(task):
    return {'title': '修改后的任务', 'requirements': '修改后的要求', 'recipients': ['001'],
            'expected_revision': task['publication_revision'],
            'expected_files_revision': task['files_revision']}


@pytest.mark.parametrize('actor', ['admin', 'first', 'last'])
def test_operators_withdraw_edit_republish_delete_restore(collection, actor):
    client, headers, task = collection
    client.put(f'/api/tasks/{task}/review-config', headers=headers['admin'], json={
        'mode': 'two_stage', 'initial_reviewer_id': 'first', 'final_reviewer_id': 'last',
        'expected_revision': 0}).raise_for_status()
    uploaded(collection, [('原材料.docx', word())])
    assert client.get(f'/api/tasks/{task}', headers=headers[actor]).json()['can_operate']
    assert action(client, headers, task, 'withdraw', actor).status_code == 200
    options = client.get(f'/api/tasks/{task}/recipient-options', headers=headers[actor])
    assert options.status_code == 200
    assert set(options.json()[0]) == {'id', 'display_name', 'group_name'}
    response = client.patch(f'/api/tasks/{task}/settings', headers=headers[actor],
                            json=settings(detail(client, headers, task)))
    assert response.status_code == 200, response.text
    revised = detail(client, headers, task)
    assert revised['title'] == '修改后的任务' and revised['requirements'] == '修改后的要求'
    assert [r['学号'] for r in revised['roster']] == ['001']
    assert action(client, headers, task, 'publish', actor).status_code == 200
    assert client.get(f'/api/tasks/{task}', headers=headers['002']).status_code == 404
    assert len(client.get(f'/api/tasks/{task}/my-files', headers=headers['001']).json()['files']) == 1
    revision = detail(client, headers, task)['publication_revision']
    assert action(client, headers, task, 'delete', actor, revision).status_code == 200
    assert action(client, headers, task, 'delete', actor, revision).status_code == 409
    for identity in ['admin', 'first', 'last', '001']:
        assert task not in [t['id'] for t in client.get('/api/tasks', headers=headers[identity]).json()]
        assert client.get(f'/api/tasks/{task}', headers=headers[identity]).status_code == 404
    assert client.get('/api/me', headers=headers[actor]).json()['can_operate_tasks']
    archived = client.get('/api/tasks?archived=true', headers=headers[actor]).json()
    assert task in [t['id'] for t in archived]
    assert action(client, headers, task, 'restore', actor, revision + 1).status_code == 200
    restored = detail(client, headers, task)
    assert restored['withdrawn'] and not restored['published'] and not restored['archived']
    assert action(client, headers, task, 'publish', actor).status_code == 200
    assert len(client.get(f'/api/tasks/{task}/my-files', headers=headers['001']).json()['files']) == 1


@pytest.mark.parametrize('actor', ['001', 'first', 'last'])
def test_unassigned_accounts_cannot_operate(collection, actor):
    client, headers, task = collection
    for verb in ['withdraw', 'delete', 'restore']:
        assert action(client, headers, task, verb, actor).status_code == 403
    assert client.patch(f'/api/tasks/{task}/settings', headers=headers[actor],
                        json=settings(detail(client, headers, task))).status_code == 403
    assert client.get(f'/api/tasks/{task}/recipient-options', headers=headers[actor]).status_code == 403
    if actor == '001':
        assert not client.get(f'/api/tasks/{task}', headers=headers[actor]).json()['can_operate']
        assert client.get('/api/tasks?archived=true', headers=headers[actor]).status_code == 403


def test_edit_requires_withdraw_and_fresh_revisions(collection):
    client, headers, task = collection
    path = f'/api/tasks/{task}/settings'
    old = settings(detail(client, headers, task))
    assert client.patch(path, headers=headers['admin'], json=old).status_code == 409
    action(client, headers, task, 'withdraw').raise_for_status()
    assert client.patch(path, headers=headers['admin'], json=old).status_code == 409
    current = settings(detail(client, headers, task))
    invalid = {**current, 'title': '   '}
    assert client.patch(path, headers=headers['admin'], json=invalid).status_code == 422
    client.post(f'/api/tasks/{task}/files', headers=headers['admin'],
                data={'expected_revision': current['expected_files_revision'], 'roles': '["instruction"]'},
                files=[('files', ('说明.docx', word()))]).raise_for_status()
    assert client.patch(path, headers=headers['admin'], json=current).status_code == 409


def test_assigned_user_role_can_operate_only_assigned_task(setup, collection):
    client, headers, task = collection
    # User 002 submits to this collection, but can be appointed to a different task.
    other = setup[2]
    with db.connection() as conn:
        conn.execute("UPDATE tasks SET roster=?,initial_reviewer_id='002' WHERE id=?",
                     ('[{"学号":"001"}]', other))
    assert action(client, headers, other, 'withdraw', '002').status_code == 200
    assert action(client, headers, task, 'withdraw', '002').status_code == 403
    assert client.put(f'/api/tasks/{other}/review-config', headers=headers['002'], json={
        'mode': 'admin', 'expected_revision': 1}).status_code == 403
    revision = detail(client, headers, other)['files_revision']
    assert client.post(f'/api/tasks/{other}/files', headers=headers['002'],
        data={'expected_revision': revision, 'roles': '["instruction"]'},
        files=[('files', ('说明.docx', word()))]).status_code == 200


def test_archived_task_blocks_material_reads_and_submits(collection):
    client, headers, task = collection
    own = uploaded(collection, [('原材料.docx', word())])
    sid = client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'],
                      json={'expected_revision': 1}).json()['id']
    fid = own['files'][0]['id']
    action(client, headers, task, 'delete').raise_for_status()
    for path in [f'/api/user-files/{fid}/download', f'/api/submissions/{sid}',
                 f'/api/submissions/{sid}/versions/1', f'/api/tasks/{task}/files']:
        assert client.get(path, headers=headers['admin']).status_code == 404
    assert client.post(f'/api/tasks/{task}/files/submit', headers=headers['001'],
                       json={'expected_revision': 1}).status_code == 404
    with db.connection() as conn:
        assert conn.execute('SELECT 1 FROM submissions WHERE id=?', (sid,)).fetchone()
        assert conn.execute('SELECT 1 FROM user_files WHERE id=?', (fid,)).fetchone()


def test_deleted_task_hides_recycled_material(collection):
    client, headers, task = collection
    fid = uploaded(collection, [('原材料.docx', word())])['files'][0]['id']
    client.patch('/api/user-files/' + fid, headers=headers['001'],
                 json={'action': 'delete', 'expected_revision': 1}).raise_for_status()
    assert client.get('/api/recycle-bin', headers=headers['001']).json()
    action(client, headers, task, 'delete').raise_for_status()
    assert client.get('/api/recycle-bin', headers=headers['001']).json() == []
    assert client.get('/api/recycle-bin/' + fid + '/download', headers=headers['001']).status_code == 404
    assert not client.get('/api/me', headers=headers['001']).json()['can_operate_tasks']
