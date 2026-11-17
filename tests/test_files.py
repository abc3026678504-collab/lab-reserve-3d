import asyncio
import json
from io import BytesIO
from zipfile import ZipFile

import pytest
from docx import Document
from openpyxl import Workbook

from backend import db, bundle_ai, ai
from test_workflow import setup
from test_file_formats import make_pptx


def word(text="姓名：虚构用户；完成学习总结"):
    doc = Document()
    doc.add_paragraph(text)
    output = BytesIO()
    doc.save(output)
    return output.getvalue()


def sheet(rows):
    workbook = Workbook()
    for row in rows:
        workbook.active.append(row)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


@pytest.fixture
def collection(setup):
    client, headers, _, _ = setup
    template = word("学习总结模板，无身份字段")
    reference = sheet([["用户编号", "姓名", "分数"], ["001", "虚构用户", 90], ["002", "OTHER_USER_SECRET", 80]])
    result = client.post('/api/collections', headers=headers['admin'],
        data={'title': '任意格式任务', 'requirements': '按对应模板提交学习总结，内容含姓名。',
              'recipients': json.dumps(['001','002']), 'roles': json.dumps(['template','reference'])},
        files=[('files', ('模板.docx', template)), ('files', ('数据.xlsx', reference))])
    assert result.status_code == 201, result.text
    task_id = result.json()['id']
    assert client.post(f'/api/tasks/{task_id}/publish', headers=headers['admin']).status_code == 200
    return client, headers, task_id


def uploaded(collection, documents=None):
    client, headers, task_id = collection
    documents = documents or [('材料.docx', word()), ('展示.pptx', make_pptx()),
                               ('材料.xlsx', sheet([['主题','学习'],['完成','是']]))]
    response = client.post(f'/api/tasks/{task_id}/my-files', headers=headers['001'],
        data={'expected_revision':0}, files=[('files', item) for item in documents])
    assert response.status_code == 200, response.text
    return client.get(f'/api/tasks/{task_id}/my-files', headers=headers['001']).json()


def test_mixed_files_no_identity_preserved_and_versioned(collection):
    client, headers, task_id = collection
    own = uploaded(collection)
    assert len(own['files']) == 3
    original = {f['id']: client.get('/api/user-files/'+f['id']+'/download', headers=headers['001']).content for f in own['files']}
    result = client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'],
                         json={'expected_revision':1}).json()
    assert result['status'] == 'pending_admin'
    sid = result['id']
    detail = client.get('/api/submissions/'+sid, headers=headers['admin']).json()
    assert detail['is_bundle'] and len(detail['versions'][0]['files']) == 3
    download = client.get(f'/api/submissions/{sid}/versions/1', headers=headers['admin'])
    assert download.headers['content-type'] == 'application/zip'
    with ZipFile(BytesIO(download.content)) as archive:
        assert len(archive.namelist()) == 3
        assert set(archive.read(n) for n in archive.namelist()) == set(original.values())
    target = own['files'][0]['id']
    assert client.patch('/api/user-files/'+target, headers=headers['001'], json={'expected_revision':1,'action':'delete'}).status_code == 409
    assert client.post('/api/submissions/'+sid+'/reviews', headers=headers['admin'],
                       json={'expected_version':1,'stage':'admin','decision':'return','opinion':'修改'}).status_code == 200
    assert client.patch('/api/user-files/'+target, headers=headers['001'], json={'expected_revision':1,'action':'delete'}).status_code == 200
    old = client.get(f'/api/submissions/{sid}/versions/1/files/{target}', headers=headers['admin'])
    assert old.content == original[target]
    second = client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'],
                         json={'expected_revision':2,'expected_version':1}).json()
    assert second['version'] == 2
    detail = client.get('/api/submissions/'+sid, headers=headers['admin']).json()
    assert [len(v['files']) for v in detail['versions']] == [3,2]


def test_deleted_restore_and_cross_user_access(collection):
    client, headers, task_id = collection
    own = uploaded(collection, [('重复.docx',word('第一份')),('重复.docx',word('第二份'))])
    assert len({f['id'] for f in own['files']}) == 2
    target = own['files'][0]['id']
    assert client.get('/api/user-files/'+target+'/download', headers=headers['002']).status_code == 404
    assert client.patch('/api/user-files/'+target, headers=headers['002'], json={'action':'delete','expected_revision':1}).status_code == 404
    assert client.patch('/api/user-files/'+target, headers=headers['001'], json={'action':'delete','expected_revision':1}).status_code == 200
    assert client.get('/api/user-files/'+target+'/download', headers=headers['001']).status_code == 404
    assert client.patch('/api/user-files/'+target, headers=headers['001'], json={'action':'restore','expected_revision':1}).status_code == 409
    assert client.patch('/api/user-files/'+target, headers=headers['001'], json={'action':'restore','expected_revision':2}).status_code == 200
    assert client.get('/api/user-files/'+target+'/download', headers=headers['001']).status_code == 200


def test_admin_files_are_scoped_and_reference_is_private(collection):
    client, headers, task_id = collection
    files = client.get(f'/api/tasks/{task_id}/files', headers=headers['admin']).json()['files']
    reference = next(f for f in files if f['role']=='reference')
    template = next(f for f in files if f['role']=='template')
    public = client.get(f'/api/tasks/{task_id}/files', headers=headers['001']).json()['files']
    assert [f['id'] for f in public] == [template['id']]
    assert client.get('/api/task-files/'+reference['id']+'/download', headers=headers['001']).status_code == 403
    assert client.patch('/api/task-files/'+template['id'], headers=headers['001'], json={'action':'delete','expected_revision':1}).status_code == 403
    assert client.patch('/api/task-files/'+template['id'], headers=headers['admin'], json={'action':'delete','expected_revision':1}).status_code == 200
    assert client.get('/api/task-files/'+template['id']+'/download', headers=headers['001']).status_code == 404
    assert client.patch('/api/task-files/'+template['id'], headers=headers['admin'], json={'action':'restore','expected_revision':2}).status_code == 200
    assert client.get('/api/task-files/'+template['id']+'/download', headers=headers['001']).status_code == 200


def test_upload_batch_is_atomic_and_requires_template_in_same_task(collection):
    client, headers, task_id = collection
    response = client.post(f'/api/tasks/{task_id}/my-files', headers=headers['001'], data={'expected_revision':0},
                           files=[('files',('正常.docx',word())),('files',('伪装.pptx',word()))])
    assert response.status_code == 422
    assert client.get(f'/api/tasks/{task_id}/my-files', headers=headers['001']).json()['files'] == []
    own = uploaded(collection)
    assert client.patch('/api/user-files/'+own['files'][0]['id'],headers=headers['001'],
                        json={'action':'link','template_id':'other-task-template','expected_revision':1}).status_code == 422


@pytest.mark.parametrize('change', ['delete','add','source','link','none'])
def test_bundle_ai_snapshot_and_automatic_submission(collection, monkeypatch, change):
    client, headers, task_id = collection
    own = uploaded(collection, [('材料.docx',word())])
    async def check(task,user,binding,files,sources):
        assert user['id']=='001' and len(files)==1 and binding['taskId']==task_id
        with db.connection() as connection:
            if change=='delete': connection.execute('UPDATE user_files SET deleted=1 WHERE id=?',(files[0]['id'],))
            if change=='source': connection.execute('UPDATE tasks SET files_revision=files_revision+1 WHERE id=?',(task_id,))
            if change=='link': connection.execute('UPDATE user_files SET name=? WHERE id=?',('changed.docx',files[0]['id']))
            if change=='add': connection.execute('INSERT INTO user_files SELECT ?,task_id,user_id,name,mime,document,template_id,deleted,legacy,created FROM user_files WHERE id=?',('new-file',files[0]['id']))
        return {'available':True,'passed':True,'summary':'通过','issues':[]}
    monkeypatch.setattr(bundle_ai,'check_bundle',check)
    response = client.post(f'/api/tasks/{task_id}/files/ai-submit', headers=headers['001'],json={'expected_revision':1})
    assert response.status_code == (200 if change=='none' else 409), response.text
    records = client.get(f'/api/tasks/{task_id}/submissions',headers=headers['001']).json()
    assert len(records) == (1 if change=='none' else 0)
    if change=='none':
        assert response.json()['submitted']
        sid=records[0]['id']
        assert client.get(f'/api/submissions/{sid}/versions/1/files/'+own['files'][0]['id'],headers=headers['002']).status_code==404


@pytest.mark.parametrize('mode',['pass','wrong_pair','wrong_scope','missing_file','invented_requirement'])
def test_bundle_model_evidence_isolation(monkeypatch,mode):
    task={'requirements':'材料包含学习总结'}
    files=[{'id':'u1','name':'同名.docx','document':word(),'template_id':'t1'},
           {'id':'u2','name':'同名.docx','document':word(),'template_id':'t2'}]
    sources=[{'id':'t1','name':'同名.docx','document':word('模板一'),'role':'template'},
             {'id':'t2','name':'同名.docx','document':word('模板二'),'role':'template'},
             {'id':'r1','name':'数据.xlsx','document':sheet([['用户编号','姓名'],['001','本人'],['002','OTHER_USER_SECRET']]),'role':'reference'}]
    async def model(system,payload):
        assert 'OTHER_USER_SECRET' not in json.dumps(payload,ensure_ascii=False)
        assert payload['sources']['reference:r1']['record']['用户编号']=='001'
        response={'request_id':payload['requestId'],'scope_id':payload['scopeId'], 'checked_file_ids':['u1','u2'], 'passed':True,'summary':'通过','issues':[]}
        if mode in ('wrong_pair','invented_requirement'):
            response.update(passed=False,issues=[{'file_id':'u1','field':'内容','message':'不符','requirement_quote':'材料包含学习总结' if mode=='wrong_pair' else '必须是宋体',
                                                 'evidence_ids':['user:u1','template:t2' if mode=='wrong_pair' else 'template:t1']}])
        if mode=='wrong_scope': response['scope_id']='other'
        if mode=='missing_file': response['checked_file_ids']=['u1']
        return json.dumps(response)
    monkeypatch.setattr(ai,'_model_json',model)
    result=asyncio.run(bundle_ai.check_bundle(task,{'id':'001'},{'scopeId':'current'},files,sources))
    assert result['available'] is (mode=='pass')
    assert result['passed'] is (mode=='pass')


def test_reference_requires_unique_account_not_name():
    with pytest.raises(ValueError,match='唯一'):
        bundle_ai.personal_reference(sheet([['用户编号','姓名'],['001','甲'],['001','乙']]),'data.xlsx','001')
    with pytest.raises(ValueError,match='唯一'):
        bundle_ai.personal_reference(sheet([['姓名'],['001']]),'data.xlsx','001')


def test_reference_formula_without_cache_cannot_auto_pass():
    with pytest.raises(ValueError, match='公式'):
        bundle_ai.personal_reference(sheet([['用户编号','分数'],['001','=40+50']]),'data.xlsx','001')


@pytest.mark.parametrize('mutation', ['draft','source','none'])
def test_manager_ai_uses_immutable_submission(collection, monkeypatch, mutation):
    client, headers, task_id = collection
    own = uploaded(collection, [('材料.docx', word('已提交的内容'))])
    response = client.post(f'/api/tasks/{task_id}/files/submit', headers=headers['001'], json={'expected_revision':1})
    sid = response.json()['id']
    async def check(task, user, binding, files, sources):
        assert files[0]['document'] == word_bytes
        assert user['id'] == '001' and binding['version'] == 1
        with db.connection() as connection:
            if mutation == 'draft':
                connection.execute('UPDATE user_files SET document=? WHERE id=?', (word('另一个草稿'), own['files'][0]['id']))
            if mutation == 'source':
                connection.execute('UPDATE tasks SET files_revision=files_revision+1 WHERE id=?', (task_id,))
        return {'available': True, 'passed': True, 'summary':'已检查提交版本', 'issues':[]}
    word_bytes = client.get('/api/user-files/'+own['files'][0]['id']+'/download',headers=headers['001']).content
    monkeypatch.setattr(bundle_ai,'check_bundle',check)
    path=f'/api/submissions/{sid}/files/ai-check'
    body={'expected_version':1,'requirement':'检查学习总结'}
    assert client.post(path,headers=headers['001'],json=body).status_code==403
    assert client.post(path,headers=headers['002'],json=body).status_code==404
    assert client.post(path,headers=headers['admin'],json={**body,'expected_version':2}).status_code==409
    result=client.post(path,headers=headers['admin'],json=body)
    assert result.status_code==(409 if mutation=='source' else 200),result.text
    if mutation!='source': assert result.json()['ai']['passed']


def test_returned_bundle_hides_old_success(collection,monkeypatch):
    client,headers,task_id=collection
    uploaded(collection,[('材料.docx',word())])
    async def check(*args): return {'available':True,'passed':True,'summary':'通过','issues':[]}
    monkeypatch.setattr(bundle_ai,'check_bundle',check)
    result=client.post(f'/api/tasks/{task_id}/files/ai-submit',headers=headers['001'],json={'expected_revision':1}).json()
    assert result['submitted']
    path=f'/api/tasks/{task_id}/files/ai-result'
    assert client.get(path,headers=headers['001']).json()['passed']
    sid=result['submission']['id']
    client.post(f'/api/submissions/{sid}/reviews',headers=headers['admin'],json={'expected_version':1,'stage':'admin','decision':'return','opinion':'需要修改'}).raise_for_status()
    assert client.get(path,headers=headers['001']).json() is None


def test_legacy_migration_preserves_deleted_files_and_identity_alias(setup):
    from backend.file_migration import migrate_files
    client,headers,task_id,template=setup
    with db.connection() as connection:
        connection.execute('UPDATE tasks SET files_migrated=0,roster=? WHERE id=?',(json.dumps([{'学号':'001','用户编号':'001','姓名':'甲'}]),task_id))
        # Simulate a pre-migration task, without affecting any real workspace data.
        connection.execute('DELETE FROM task_files WHERE task_id=?',(task_id,))
        migrate_files(connection)
        reference=connection.execute("SELECT * FROM task_files WHERE task_id=? AND role='reference'",(task_id,)).fetchone()
        assert bundle_ai.personal_reference(reference['document'],reference['name'],'001')['姓名']=='甲'
        connection.execute('UPDATE task_files SET deleted=1 WHERE id=?',(reference['id'],))
        count=connection.execute('SELECT count(*) FROM task_files WHERE task_id=?',(task_id,)).fetchone()[0]
    db.initialize()
    with db.connection() as connection:
        assert connection.execute('SELECT count(*) FROM task_files WHERE task_id=?',(task_id,)).fetchone()[0]==count
        assert connection.execute('SELECT deleted FROM task_files WHERE id=?',(reference['id'],)).fetchone()[0]==1
