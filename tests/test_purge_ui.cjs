const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const source = readFileSync(require('node:path').join(__dirname, '../frontend/files.js'), 'utf8');

function fixture(kind = 'tasks', answer = '永久删除') {
  const handlers = {}, calls = [], messages = [];
  const boxes = ['a', 'b'].map(id => ({checked: false, dataset: {purgeSelect: id},
    addEventListener(event, fn) { this[event] = fn; }}));
  const all = {checked: false, addEventListener(event, fn) { this[event] = fn; }};
  const batch = {disabled: true};
  let prompts = 0, reloads = 0;
  const context = vm.createContext({
    document: {querySelectorAll: () => boxes,
      querySelector: selector => selector === '#purge-all' ? all : batch},
    bind: (selector, fn) => { handlers[selector] = fn; },
    window: {prompt: text => { prompts++; messages.push(text); return answer; }},
    api: async (path, options) => { calls.push({path, ...options}); },
    notice: text => messages.push(text),
  });
  vm.runInContext(source, context);
  context.bindPermanentDeletion(kind, [
    {id: 'a', title: '任务甲', name: '文件甲', publication_revision: 3, revision: 7},
    {id: 'b', title: '任务乙', name: '文件乙', publication_revision: 4, revision: 7},
  ], async () => { reloads++; });
  return {handlers, calls, boxes, all, batch, messages, prompts: () => prompts, reloads: () => reloads};
}

for (const kind of ['tasks', 'files']) {
  test(kind + ': single delete sends exactly the clicked item after confirmation', async () => {
    const f = fixture(kind);
    await f.handlers['[data-purge-id="b"]']();
    assert.equal(f.calls[0].path, kind === 'tasks' ? '/tasks/purge' : '/recycle-bin/purge');
    assert.deepEqual(JSON.parse(JSON.stringify(f.calls[0].json)), {
      confirmation: '永久删除', items: [{id: 'b', expected_revision: kind === 'tasks' ? 4 : 7}],
    });
    assert.equal(f.reloads(), 1);
    assert.match(f.messages[0], kind === 'tasks' ? /审核记录将一并删除/ : /已提交的历史版本仍保留/);
  });
  test(kind + ': batch selection, select all and deselection', async () => {
    const f = fixture(kind);
    f.boxes[0].checked = true; f.boxes[0].change();
    assert.equal(f.all.indeterminate, true);
    assert.equal(f.batch.textContent, '永久删除所选（1）');
    f.all.checked = true; f.all.change();
    assert.equal(f.batch.textContent, '永久删除所选（2）');
    await f.handlers['#purge-selected']();
    assert.deepEqual(Array.from(f.calls[0].json.items, item => item.id), ['a', 'b']);
    f.all.checked = false; f.all.change();
    assert.equal(f.batch.disabled, true);
    await assert.rejects(f.handlers['#purge-selected'](), /请选择/);
    assert.equal(f.calls.length, 1);
  });
}
test('cancel does not send a delete request', async () => {
  const f = fixture('tasks', null);
  await f.handlers['[data-purge-id="a"]']();
  assert.equal(f.calls.length, 0);
  assert.equal(f.reloads(), 0);
});
test('incorrect confirmation does not delete', async () => {
  const f = fixture('files', '删除');
  await assert.rejects(f.handlers['[data-purge-id="a"]'](), /确认文字不匹配/);
  assert.equal(f.calls.length, 0);
});
