"use strict";

async function renderAccountEditor(identity) {
  const query = '?identity=' + encodeURIComponent(identity);
  const base = '/user-account' + query;
  const account = await api(base);
  const route = '/users/' + encodeURIComponent(identity);
  shell('<div class="heading"><div><h1>管理用户</h1><p class="muted">用户编号：' + esc(account.id) +
    ' · 班级/小组：' + esc(account.group_name || '未填写') + '</p></div><button id="back-users">返回用户列表</button></div>' +
    '<form id="account-name-form" class="card"><h2>修改用户名称</h2><label for="account-name">姓名</label>' +
    '<input id="account-name" required maxlength="64" autocomplete="off" value="' + esc(account.display_name) + '">' +
    '<p class="help">此姓名用于材料姓名核对；用户编号和管理员上传的原始汇总文件保持不变。</p><button class="primary">保存姓名</button></form>' +
    '<form id="account-password-form" class="card"><h2>重设密码</h2><label for="account-password">新密码</label>' +
    '<input id="account-password" type="password" required minlength="8" maxlength="128" autocomplete="new-password">' +
    '<label for="account-password-confirm">确认新密码</label><input id="account-password-confirm" type="password" required minlength="8" maxlength="128" autocomplete="new-password">' +
    '<p class="help">密码长度为8–128个字符。保存后，该用户已登录的会话全部失效，需使用新密码重新登录。原密码不会显示。</p>' +
    '<button class="primary">保存新密码</button></form>' +
    '<section class="card"><h2>删除用户</h2><p>永久删除该账号及其个人材料、提交历史、AI检查和本人审核记录，无法在系统中恢复。' +
    '公共模板、管理员汇总文件和其他用户材料保留；涉及该用户审批的任务交回管理员负责。</p><button id="delete-account" class="danger">删除用户</button></section>' +
    '<dialog id="delete-account-dialog" class="confirm-dialog" aria-labelledby="delete-account-title"><h2 id="delete-account-title">确认删除用户</h2>' +
    '<p>即将删除：' + esc(account.display_name || account.id) + '（' + esc(account.id) + '）</p>' +
    '<p><strong>删除后该用户所有数据都会丢失，是否继续？</strong></p><p class="help">账号、个人材料及历史记录永久删除，不能撤销。</p>' +
    '<p id="delete-account-error" role="alert"></p><div class="row"><button id="cancel-delete-account" autofocus>取消</button><button id="confirm-delete-account" class="danger">继续删除</button></div></dialog>');
  bind('#back-users', userDirectory);
  bind('#account-name-form', async () => {
    await api(base, {method: 'PATCH', json: {display_name: document.querySelector('#account-name').value,
      expected_revision: account.account_revision}});
    await navigate(route);
    notice('用户姓名已更新。');
  });
  bind('#account-password-form', async () => {
    const password = document.querySelector('#account-password');
    const confirmation = document.querySelector('#account-password-confirm');
    if (password.value !== confirmation.value) throw new Error('两次新密码不一致');
    await api('/user-account/password' + query, {method: 'POST', json: {password: password.value, expected_revision: account.account_revision}});
    password.value = '';
    confirmation.value = '';
    await navigate(route);
    notice('密码已重设，该用户需要使用新密码重新登录。');
  });
  const dialog = document.querySelector('#delete-account-dialog');
  bind('#delete-account', () => dialog.showModal());
  bind('#cancel-delete-account', () => dialog.close());
  bind('#confirm-delete-account', async () => {
    try {
      await api(base, {method: 'DELETE', json: {confirmation: '删除用户', expected_revision: account.account_revision}});
    } catch (error) {
      if (error instanceof NavigationCancelled) throw error;
      document.querySelector('#delete-account-error').textContent = error.message;
      return;
    }
    dialog.close();
    await userDirectory();
    notice('用户及其个人材料、历史记录已永久删除。');
  });
}
