import asyncio
import json

import httpx
import pytest

from backend import ai, bundle_ai, db
from backend.named_reference import is_tabular_roster
from test_files import word, sheet, collection, uploaded
from test_workflow import setup


def scenario():
    files = [{'id': 'u', 'name': '成品.docx', 'document': word('姓名：虚构用户；学习总结登记表；成绩：90'), 'template_id': None}]
    sources = [
        {'id': 't', 'name': '原始模板.docx', 'document': word('学习总结登记表；姓名：待填写；成绩：待填写'), 'role': 'template'},
        {'id': 'i', 'name': '参考说明.xlsx', 'document': sheet([['填写说明', '只交Word成品，不需提交本Excel']]), 'role': 'instruction'},
    ]
    return files, sources


def match_response(payload):
    return {'request_id': payload['requestId'], 'scope_id': payload['scopeId'], 'matches': [
        {'file_id': key, 'status': 'matched', 'template_id': 't',
         'material_quote': '学习总结登记表', 'template_quote': '学习总结登记表'} for key in payload['materials']]}


def review_response(payload, passed=True):
    return {'request_id': payload['requestId'], 'scope_id': payload['scopeId'],
            'checked_file_ids': [p['fileId'] for p in payload['pairs']], 'passed': passed,
            'summary': '通过' if passed else '成绩不符', 'issues': [] if passed else [
                {'file_id': 'u', 'field': '成绩', 'message': '成绩不符', 'requirement_quote': '成绩为90',
                 'evidence_ids': ['user:u', 'template:t']}]}


def run(files, sources):
    return asyncio.run(bundle_ai.check_bundle({'requirements': '按学习总结登记表提交Word，成绩为90'},
                      {'id': 'unrelated-login', 'display_name': '虚构用户'}, {'scopeId': 'current'}, files, sources))


@pytest.mark.parametrize('passed', [True, False])
def test_word_only_with_public_excel_automatically_paired(monkeypatch, passed):
    files, sources = scenario()
    calls = []
    async def model(system, payload):
        calls.append(payload)
        if payload.get('purpose') == 'match_templates':
            assert set(payload['templates']) == {'t'}
            assert '参考说明.xlsx' not in json.dumps(payload, ensure_ascii=False)
            return json.dumps(match_response(payload))
        assert payload['pairs'][0]['templateSource'] == 'template:t'
        assert 'instruction:i' in payload['sources']
        assert '公共说明和汇总数据仅作参考' in system
        return json.dumps(review_response(payload, passed))
    monkeypatch.setattr(ai, '_model_json', model)
    result = run(files, sources)
    assert len(calls) == 2 and result['available'] and result['passed'] == passed
    assert result['pairings'][0]['method'] == 'auto'
    assert files[0]['template_id'] is None  # Do not silently rewrite user's draft.


@pytest.mark.parametrize('fault', ['scope', 'request', 'missing', 'duplicate', 'foreign_template',
                                 'invented_quote', 'uncertain', 'supplement', 'timeout', 'cross_pair',
                                 'extra_fields', 'invalid_json'])
def test_bad_or_ambiguous_matching_never_auto_submits(monkeypatch, fault):
    files, sources = scenario()
    async def model(system, payload):
        if payload.get('purpose') != 'match_templates':
            assert fault == 'cross_pair'
            response = review_response(payload, False)
            response['issues'][0]['evidence_ids'] = ['user:u', 'template:other-task']
            return json.dumps(response)
        if fault == 'timeout': raise httpx.ReadTimeout('test timeout')
        if fault == 'invalid_json': return 'not a valid JSON response'
        response = match_response(payload)
        match = response['matches'][0]
        if fault == 'scope': response['scope_id'] = 'other-task'
        if fault == 'request': response['request_id'] = 'old-request'
        if fault == 'missing': response['matches'] = []
        if fault == 'duplicate': response['matches'] *= 2
        if fault == 'foreign_template': match['template_id'] = 'i'
        if fault == 'invented_quote': match['material_quote'] = '不存在的文档内容'
        if fault == 'extra_fields': response['type'] = 'json_object'
        if fault in ('uncertain', 'supplement'):
            match.update(status=fault, template_id=None, material_quote='', template_quote='')
        return json.dumps(response)
    monkeypatch.setattr(ai, '_model_json', model)
    result = run(files, sources)
    assert not result['passed'] and not result['available']
    if fault in ('extra_fields', 'invalid_json'):
        assert '返回格式不符合约定' in result['summary']
        assert 'errors.pydantic.dev' not in result['summary']
        assert 'json_object' not in result['summary']
    if fault == 'supplement':
        assert '原始模板.docx' in result['summary']
        assert '参考说明.xlsx' not in result['summary']


def test_identical_templates_require_confirmation(monkeypatch):
    files, sources = scenario()
    sources.append({**sources[0], 'id': 't2'})
    async def model(system, payload):
        assert payload['purpose'] == 'match_templates'
        return json.dumps(match_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    assert '多个模板正文相同' in run(files, sources)['summary']


@pytest.mark.parametrize('link', [None, 't'])
def test_reference_only_task_never_requires_reference_submission(monkeypatch, link):
    files, sources = scenario()
    sources[0]['role'] = 'instruction'
    files[0]['template_id'] = link  # stale link after administrator changes role
    async def model(system, payload):
        assert 'purpose' not in payload
        assert payload['pairs'][0]['templateSource'] is None
        return json.dumps(review_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    assert run(files, sources)['passed']


def test_public_roster_only_sends_named_row_and_needs_no_extra_upload(monkeypatch):
    files, sources = scenario()
    sources = [{'id': 'r', 'role': 'instruction', 'name': '公共总表.xlsx', 'document':
                sheet([['姓名', '成绩'], ['虚构用户', 90], ['其他用户', 'OTHER_USER_SECRET']])}]
    async def model(system, payload):
        assert 'purpose' not in payload
        assert 'OTHER_USER_SECRET' not in json.dumps(payload)
        assert 'instruction:r' not in payload['sources']
        assert payload['sources']['reference:r']['record']['values']['成绩'] == '90'
        return json.dumps(review_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    assert run(files, sources)['passed']


def test_personal_example_excel_is_not_a_roster():
    example = sheet([['姓名', '某人', '籍贯', '某地'], ['学号', '009'], ['自我鉴定', '例文']])
    assert not is_tabular_roster(example, '公共参考.xlsx')


def test_public_personal_example_with_id_needs_no_reupload(monkeypatch):
    files, sources = scenario()
    sources = [{'id': 'i', 'role': 'instruction', 'name': '个人示例.xlsx', 'document':
                sheet([['姓名', '示例人员', '籍贯', '示例地区'], ['学号', '009'], ['成绩', 60]])}]
    async def model(system, payload):
        assert 'instruction:i' in payload['sources']
        assert '示例值不是当前用户的标准答案' in system
        return json.dumps(review_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    assert run(files, sources)['passed']


def test_manual_pairing_still_skips_auto_match(monkeypatch):
    files, sources = scenario()
    files[0]['template_id'] = 't'
    async def model(system, payload):
        assert 'purpose' not in payload
        return json.dumps(review_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    assert run(files, sources)['pairings'][0]['method'] == 'manual'


@pytest.mark.parametrize('change', [None, 'role'])
def test_word_only_http_flow_preserves_reference_and_original_bytes(collection, monkeypatch, change):
    client, headers, task_id = collection
    data = word('姓名：虚构用户；学习总结登记表；成绩：90')
    own = uploaded(collection, [('成品.docx', data)])
    with db.connection() as conn:
        conn.execute("UPDATE users SET display_name='虚构用户' WHERE id='001'")
        conn.execute("UPDATE task_files SET role='instruction' WHERE task_id=? AND role='reference'", (task_id,))
        conn.execute("UPDATE task_files SET document=? WHERE task_id=? AND role='template'", (word('学习总结登记表'), task_id))
    async def model(system, payload):
        assert 'OTHER_USER_SECRET' not in json.dumps(payload)
        if payload.get('purpose') == 'match_templates':
            response = match_response(payload)
            response['matches'][0]['template_id'] = next(iter(payload['templates']))
            if change:
                with db.connection() as conn:
                    conn.execute("UPDATE task_files SET role='instruction' WHERE task_id=? AND role='template'", (task_id,))
            return json.dumps(response)
        return json.dumps(review_response(payload))
    monkeypatch.setattr(ai, '_model_json', model)
    result = client.post(f'/api/tasks/{task_id}/files/ai-submit', headers=headers['001'], json={'expected_revision': 1})
    assert result.status_code == (409 if change else 200), result.text
    submissions = client.get(f'/api/tasks/{task_id}/submissions', headers=headers['001']).json()
    assert len(submissions) == (0 if change else 1)
    if not change:
        assert result.json()['submitted']
        sid = result.json()['submission']['id']
        saved = client.get(f'/api/submissions/{sid}/versions/1/files/'+own['files'][0]['id'], headers=headers['001'])
        assert saved.content == data
