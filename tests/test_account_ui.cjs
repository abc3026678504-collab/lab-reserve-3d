const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');

async function page(failDelete = false) {
  const handlers = {}, calls = [], fields = {};
  let html = '', open = false, returned = false;
  const dialog = {showModal() { open = true; }, close() { open = false; }};
  const context = vm.createContext({
    api: async (url, options) => {
      if (!options) return {id: 'test-user', display_name: '测试用户', group_name: '测试组', account_revision: 3};
      calls.push({url, ...options});
      if (failDelete && options.method === 'DELETE') throw new Error('用户信息已变化，请刷新后操作');
      return {};
    },
    esc: value => value, shell: text => { html = text; },
    bind: (selector, fn) => { handlers[selector] = fn; },
    document: {querySelector: selector => selector === '#delete-account-dialog' ? dialog : (fields[selector] ||= {value: '', textContent: ''})},
    navigate: async () => {}, notice: () => {}, NavigationCancelled: class extends Error {},
    userDirectory: async () => { returned = true; },
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../frontend/accounts.js'), 'utf8'), context);
  await context.renderAccountEditor('test-user');
  return {handlers, calls, fields, html, open: () => open, returned: () => returned};
}

test('delete requires second action; cancel sends no request', async () => {
  const p = await page();
  assert.match(p.html, /删除后该用户所有数据都会丢失，是否继续？/);
  await p.handlers['#delete-account']();
  assert.equal(p.open(), true);
  assert.equal(p.calls.length, 0);
  await p.handlers['#cancel-delete-account']();
  assert.equal(p.open(), false);
  assert.equal(p.calls.length, 0);
});
test('confirmed deletion sends revision and returns to directory', async () => {
  const p = await page();
  await p.handlers['#delete-account']();
  await p.handlers['#confirm-delete-account']();
  assert.equal(p.calls[0].method, 'DELETE');
  assert.equal(p.calls[0].json.confirmation, '删除用户');
  assert.equal(p.calls[0].json.expected_revision, 3);
  assert.equal(p.open(), false);
  assert.equal(p.returned(), true);
});
test('delete error remains visible inside confirmation dialog', async () => {
  const p = await page(true);
  await p.handlers['#delete-account']();
  await p.handlers['#confirm-delete-account']();
  assert.equal(p.open(), true);
  assert.match(p.fields['#delete-account-error'].textContent, /刷新/);
  assert.equal(p.returned(), false);
});
test('password mismatch blocks request; success clears both fields', async () => {
  const p = await page();
  p.fields['#account-password'] = {value: 'NewTestPassword!'};
  p.fields['#account-password-confirm'] = {value: 'different'};
  await assert.rejects(p.handlers['#account-password-form'](), /不一致/);
  assert.equal(p.calls.length, 0);
  p.fields['#account-password-confirm'].value = 'NewTestPassword!';
  await p.handlers['#account-password-form']();
  assert.equal(p.calls[0].method, 'POST');
  assert.equal(p.calls[0].json.expected_revision, 3);
  assert.equal(p.fields['#account-password'].value, '');
  assert.equal(p.fields['#account-password-confirm'].value, '');
});
