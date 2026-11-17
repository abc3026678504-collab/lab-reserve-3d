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

async function adminPage(failure = false) {
  const handlers = {}, calls = [], fields = {};
  let route = '', message = '';
  const context = vm.createContext({
    api: async (url, options) => {
      if (!options) return [{id: 'admin', display_name: '测试管理员', group_name: ''}];
      calls.push({url, ...options});
      if (failure) throw new Error('用户名已被占用');
      return {id: options.json.username};
    },
    esc: value => value, shell: () => {}, table: () => '',
    bind: (selector, fn) => { handlers[selector] = fn; },
    document: {querySelector: selector => (fields[selector] ||= {value: ''})},
    navigate: async path => { route = path; }, notice: text => { message = text; },
    userDirectory: async () => {},
  });
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../frontend/accounts.js'), 'utf8'), context);
  await context.renderAdminAccounts();
  for (const [field, value] of Object.entries({username: 'second-admin', name: '测试姓名', group: '', password: 'TestOnlyPassword!', 'password-confirm': 'TestOnlyPassword!'})) {
    fields['#admin-' + field] = {value};
  }
  return {handlers, fields, calls, route: () => route, message: () => message};
}

test('administrator password confirmation blocks mismatched request', async () => {
  const p = await adminPage();
  p.fields['#admin-password-confirm'].value = 'different';
  await assert.rejects(p.handlers['#admin-create-form'](), /两次密码不一致/);
  assert.equal(p.calls.length, 0);
});
test('administrator success clears passwords and refreshes list without changing login', async () => {
  const p = await adminPage();
  await p.handlers['#admin-create-form']();
  assert.equal(p.calls[0].url, '/admin-accounts');
  assert.equal(p.calls[0].method, 'POST');
  assert.equal(p.calls[0].json.username, 'second-admin');
  assert.equal(p.fields['#admin-password'].value, '');
  assert.equal(p.fields['#admin-password-confirm'].value, '');
  assert.equal(p.route(), '/administrators');
  assert.match(p.message(), /second-admin/);
  assert.doesNotMatch(p.message(), /TestOnlyPassword/);
});
test('duplicate administrator keeps form available for correction', async () => {
  const p = await adminPage(true);
  await assert.rejects(p.handlers['#admin-create-form'](), /已被占用/);
  assert.equal(p.route(), '');
  assert.equal(p.fields['#admin-username'].value, 'second-admin');
});
