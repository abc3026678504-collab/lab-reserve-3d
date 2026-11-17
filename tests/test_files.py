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
            if change=='add': connection.execute('INSERT INTO user_files(id,task_id,user_id,name,mime,document,template_id,deleted,legacy,created) SELECT ?,task_id,user_id,name,mime,document,template_id,deleted,legacy,created FROM user_files WHERE id=?',('new-file',files[0]['id']))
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
             {'id':'r1','name':'数据.xlsx','document':sheet([['用户编号','姓名'],['001','虚构用户'],['002','OTHER_USER_SECRET']]),'role':'reference'}]
    async def model(system,payload):
        assert 'OTHER_USER_SECRET' not in json.dumps(payload,ensure_ascii=False)
        assert payload['sources']['reference:r1']['record']['values']['用户编号']=='001'
        response={'request_id':payload['requestId'],'scope_id':payload['scopeId'], 'checked_file_ids':['u1','u2'], 'passed':True,'summary':'通过','issues':[]}
        if mode in ('wrong_pair','invented_requirement'):
            response.update(passed=False,issues=[{'file_id':'u1','field':'内容','message':'不符','requirement_quote':'材料包含学习总结' if mode=='wrong_pair' else '必须是宋体',
                                                 'evidence_ids':['user:u1','template:t2' if mode=='wrong_pair' else 'template:t1']}])
        if mode=='wrong_scope': response['scope_id']='other'
        if mode=='missing_file': response['checked_file_ids']=['u1']
        return json.dumps(response)
    monkeypatch.setattr(ai,'_model_json',model)
    result=asyncio.run(bundle_ai.check_bundle(task,{'id':'unrelated-login','display_name':'虚构用户'},{'scopeId':'current'},files,sources))
    assert result['available'] is (mode=='pass')
    assert result['passed'] is (mode=='pass')


def test_reference_requires_unique_name():
    with pytest.raises(ValueError,match='同名'):
        bundle_ai.personal_reference(sheet([['用户编号','姓名'],['001','甲'],['002','甲']]),'data.xlsx','甲')
    with pytest.raises(ValueError,match='未找到'):
        bundle_ai.personal_reference(sheet([['姓名'],['甲']]),'data.xlsx','乙')


def test_reference_formula_without_cache_cannot_auto_pass():
    with pytest.raises(ValueError, match='公式'):
        bundle_ai.personal_reference(sheet([['姓名','分数'],['甲','=40+50']]),'data.xlsx','甲')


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
        assert bundle_ai.personal_reference(reference['document'],reference['name'],'甲')['values']['姓名']=='甲'
        connection.execute('UPDATE task_files SET deleted=1 WHERE id=?',(reference['id'],))
        count=connection.execute('SELECT count(*) FROM task_files WHERE task_id=?',(task_id,)).fetchone()[0]
    db.initialize()
    with db.connection() as connection:
        assert connection.execute('SELECT count(*) FROM task_files WHERE task_id=?',(task_id,)).fetchone()[0]==count
        assert connection.execute('SELECT deleted FROM task_files WHERE id=?',(reference['id'],)).fetchone()[0]==1


def test_public_roster_without_person_is_blocked_before_model(monkeypatch):
    async def forbidden(*args): raise AssertionError('must not send public roster')
    monkeypatch.setattr(ai,'_model_json',forbidden)
    source={'id':'public','role':'instruction','name':'误标汇总.xlsx','document':sheet([['学号','姓名'],['001','本人'],['002','私密他人']])}
    result=asyncio.run(bundle_ai.check_bundle({'requirements':'核对分数'},{'id':'001','display_name':'虚构用户'},{'scopeId':'scope'},[{'id':'u','template_id':None,'name':'材料.docx','document':word()}],[source]))
    assert not result['available'] and not result['passed']
    assert result['status']=='needs_attention' and '未找到姓名' in result['summary']


def test_unreadable_is_not_a_data_rejection(monkeypatch):
    from test_file_formats import make_docx
    async def forbidden(*args): raise AssertionError('must not send incomplete data')
    monkeypatch.setattr(ai,'_model_json',forbidden)
    result=asyncio.run(bundle_ai.check_bundle({'requirements':'核对分数'},{'id':'001','display_name':'虚构用户'},{'scopeId':'scope'},[{'id':'u','template_id':None,'name':'材料.docx','document':make_docx(note={'word/media/image.png':b'image'})}],[]))
    assert result['status']=='needs_attention' and result['source']=='rules'
    assert not result['available'] and not result['passed']


def test_readable_comments_reach_model_as_data(monkeypatch):
    from test_file_formats import make_docx,W
    async def model(system,payload):
        assert '批注' in payload['sources']['user:u']['text']
        return json.dumps({'request_id':payload['requestId'],'scope_id':payload['scopeId'],'checked_file_ids':['u'],'passed':True,'summary':'符合要求','issues':[]})
    monkeypatch.setattr(ai,'_model_json',model)
    document=make_docx(paragraphs=('姓名：虚构用户',),table=(),note={'word/comments.xml':f'<w:comments xmlns:w="{W}"><w:comment w:id="1"><w:p><w:r><w:t>填奖项或无</w:t></w:r></w:p></w:comment></w:comments>'})
    result=asyncio.run(bundle_ai.check_bundle({'requirements':'包含姓名'},{'id':'001','display_name':'虚构用户'},{'scopeId':'scope'},[{'id':'u','template_id':None,'name':'材料.docx','document':document}],[]))
    assert result['available'] and result['passed']


@pytest.mark.parametrize('registered,material,expected',[('虚构用户','虚构用户',True),('他人','虚构用户',False),('','虚构用户',False)])
def test_account_name_binding_before_model(monkeypatch,registered,material,expected):
    called=[]
    async def model(system,payload):
        called.append(payload)
        assert payload['subjectName']=='虚构用户'
        record=payload['sources']['reference:r']['record']
        assert record['values']['姓名']=='虚构用户'
        assert 'OTHER_SECRET' not in json.dumps(payload)
        return json.dumps({'request_id':payload['requestId'],'scope_id':payload['scopeId'],'checked_file_ids':['u'],'passed':True,'summary':'通过','issues':[]})
    monkeypatch.setattr(ai,'_model_json',model)
    files=[{'id':'u','template_id':None,'name':'材料.docx','document':word('姓名：'+material+'；成绩：90')}]
    sources=[{'id':'r','role':'reference','name':'汇总.xlsx','document':sheet([['姓名','成绩'],['虚构用户',90],['其他人','OTHER_SECRET']])}]
    result=asyncio.run(bundle_ai.check_bundle({'requirements':'成绩与总表一致'},{'id':'login-999','display_name':registered},{'scopeId':'s'},files,sources))
    assert bool(called)==expected and result['passed']==expected
    if not expected: assert result['status']=='needs_attention'


def test_same_name_in_two_rows_never_chooses_first(monkeypatch):
    async def forbidden(*args): raise AssertionError('ambiguous names must stop before model')
    monkeypatch.setattr(ai,'_model_json',forbidden)
    files=[{'id':'u','template_id':None,'name':'材料.docx','document':word()}]
    sources=[{'id':'r','role':'reference','name':'汇总.xlsx','document':sheet([['姓名','成绩'],['虚构用户',90],['虚构用户',80]])}]
    result=asyncio.run(bundle_ai.check_bundle({'requirements':'核对成绩'},{'id':'001','display_name':'虚构用户'},{'scopeId':'s'},files,sources))
    assert not result['passed'] and '同名' in result['summary']


def test_multirow_headers_distinguish_basic_scores_and_ignore_styles():
    from test_file_formats import zipped
    book=Workbook();s=book.active;s.title='分数'
    s.append(['身份','德育',None,'技能',None]);s.merge_cells('B1:C1');s.merge_cells('D1:E1')
    s.append(['姓名','基本分','加分','基本分','加分']);s.append(['虚构用户',92,0,91,4])
    output=BytesIO();book.save(output)
    with ZipFile(BytesIO(output.getvalue())) as archive:
        parts={name:archive.read(name) for name in archive.namelist()}
    parts['xl/styles.xml']=b'<broken-styles/>'
    result=bundle_ai.personal_reference(zipped(parts),'分数.xlsx','虚构用户')
    assert result['row']==3
    assert result['values']['德育 / 基本分']=='92'
    assert result['values']['技能 / 基本分']=='91'
    assert result['values']['技能 / 加分']=='4'


def test_spreadsheet_material_name_horizontal_and_vertical():
    from backend.named_reference import material_name
    from backend.file_formats import inspect_file
    for rows in [[['姓名','甲'],['成绩',90]],[['姓名','成绩'],['甲',90]]]:
        f={'id':'u','name':'材料.xlsx','document':sheet(rows)}
        assert material_name([f],{'u':inspect_file(f['document'],f['name'])})=='甲'


def test_account_name_change_invalidates_pending_check(collection,monkeypatch):
    client,headers,task_id=collection
    uploaded(collection,[('材料.docx',word())])
    async def check(*args):
        with db.connection() as connection: connection.execute("UPDATE users SET display_name='更改姓名' WHERE id='001'")
        return {'available':True,'passed':True,'summary':'通过','issues':[]}
    monkeypatch.setattr(bundle_ai,'check_bundle',check)
    result=client.post(f'/api/tasks/{task_id}/files/ai-submit',headers=headers['001'],json={'expected_revision':1})
    assert result.status_code==409
    assert client.get(f'/api/tasks/{task_id}/submissions',headers=headers['001']).json()==[]
