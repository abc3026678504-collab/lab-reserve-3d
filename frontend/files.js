"use strict";
const officeAccept = ".doc,.docx,.ppt,.pptx,.xls,.xlsx";
const fileRoles = {template: "待填写模板（提交填写后的成品）", reference: "汇总数据（仅供核对，无需提交）", instruction: "公共说明 / 参考（无需提交）"};
const fileSize = bytes => (bytes / 1024 / 1024).toFixed(2) + " MB";
const roleOptions = selected => Object.entries(fileRoles).map(([value, label]) =>
  '<option value="' + value + '" ' + (selected === value ? "selected" : "") + '>' + label + '</option>').join("");

// Keep selected File objects in order across multiple picks; same-name files remain distinct.
function filePicker(host, withRoles) {
  let queued = [];
  host.innerHTML = '<label>添加文件<input class="office-picker" type="file" multiple accept="' + officeAccept + '"></label>' +
    '<p class="help">Word、PPT、Excel可混合多选，也可继续添加。每份最多10 MB，每批最多100 MB。文件按原格式保存，无需在模板中添加学号。</p><div class="file-queue"></div>';
  const picker = host.querySelector("input");
  const list = host.querySelector(".file-queue");
  function render() {
    list.innerHTML = queued.length ? table(["待上传文件", "大小", ...(withRoles ? ["用途"] : []), "操作"],
      queued.map((entry, index) => [esc(entry.file.name), fileSize(entry.file.size),
        ...(withRoles ? ['<select aria-label="' + esc(entry.file.name + '的用途') + '" data-queued-role="' + index + '">' + roleOptions(entry.role) + '</select>'] : []),
        '<button type="button" data-remove-queued="' + index + '">移除</button>'])) : '<p class="muted">尚未选择文件</p>';
    list.querySelectorAll("[data-remove-queued]").forEach(button => button.onclick = () => {queued.splice(Number(button.dataset.removeQueued), 1); render();});
    list.querySelectorAll("[data-queued-role]").forEach(select => select.onchange = () => {queued[Number(select.dataset.queuedRole)].role = select.value;});
  }
  picker.addEventListener("change", () => {
    queued.push(...Array.from(picker.files).map(file => ({file, role: "template"})));
    picker.value = "";
    render();
  });
  render();
  return {get length() {return queued.length;}, appendTo(form) {
    if (!queued.length) throw new Error("请至少添加一份文件");
    if (queued.some(entry => entry.file.size > 10 * 1024 * 1024) || queued.reduce((n, entry) => n + entry.file.size, 0) > 100 * 1024 * 1024)
      throw new Error("单份文件最多10 MB，每批最多100 MB，请分批上传");
    for (const entry of queued) form.append("files", entry.file);
    if (withRoles) form.set("roles", JSON.stringify(queued.map(entry => entry.role)));
  }};
}

async function newCollection() {
  const users = await api("/users");
  const groups = [...new Set(users.map(person => person.group_name).filter(Boolean))].sort();
  shell('<div class="heading"><div><h1>新建收集任务</h1><p class="muted">上传模板、汇总数据或说明附件，再选择接收用户。无需修改原始模板。</p></div></div>' +
    '<form id="collection-create" class="card"><label for="collection-title">任务名称</label><input id="collection-title" required maxlength="200">' +
    '<label for="collection-requirements">填写要求</label><textarea id="collection-requirements" maxlength="10000" placeholder="说明每份材料如何填写、核对哪些信息"></textarea>' +
    '<h2>发布文件</h2><p>只有“待填写模板”要求交成品；公共说明和汇总数据只供参考，用户不用重复上传。所有格式共用一个入口。</p><div id="collection-picker"></div>' +
    '<h2>接收用户</h2><label for="recipient-group">按班级/小组筛选</label><select id="recipient-group"><option value="">全部用户</option>' +
    groups.map(group => '<option value="' + esc(group) + '">' + esc(group) + '</option>').join("") +
    '</select><div class="row actions"><button type="button" id="select-recipients">选择当前显示用户</button><button type="button" id="clear-recipients">清空选择</button></div>' +
    '<p class="help">AI先核验账号登记姓名与材料姓名一致，再按姓名查找汇总表记录，并按管理员要求核对；同名多人时需确认。</p><div id="recipient-list"></div><p id="recipient-count"></p>' +
    '<button class="primary actions" type="submit">保存收集任务</button></form>');
  const picker = filePicker(document.querySelector("#collection-picker"), true);
  const chosen = new Set();
  const visible = () => users.filter(person => !document.querySelector("#recipient-group").value || person.group_name === document.querySelector("#recipient-group").value);
  const render = () => {
    document.querySelector("#recipient-list").innerHTML = table(["选择", "姓名", "用户编号", "班级/小组"], visible().map(person => [
      '<input type="checkbox" aria-label="选择用户 ' + esc(person.id) + '" data-recipient="' + esc(person.id) + '" ' + (chosen.has(person.id) ? "checked" : "") + '>',
      esc(person.display_name || "未填写"), esc(person.id), esc(person.group_name || "未填写")]));
    document.querySelector("#recipient-count").textContent = "已选择 " + chosen.size + " 位用户";
    document.querySelectorAll("[data-recipient]").forEach(box => box.onchange = () => {box.checked ? chosen.add(box.dataset.recipient) : chosen.delete(box.dataset.recipient); render();});
  };
  document.querySelector("#recipient-group").onchange = render;
  document.querySelector("#select-recipients").onclick = () => {visible().forEach(person => chosen.add(person.id)); render();};
  document.querySelector("#clear-recipients").onclick = () => {chosen.clear(); render();};
  render();
  bind("#collection-create", async () => {
    if (!chosen.size) throw new Error("请先选择接收用户");
    const form = new FormData();
    form.set("title", document.querySelector("#collection-title").value);
    form.set("requirements", document.querySelector("#collection-requirements").value);
    form.set("recipients", JSON.stringify([...chosen]));
    picker.appendTo(form);
    const created = await api("/collections", {method: "POST", body: form});
    await openTask(created.id);
    notice("任务已保存，可设置审核方式并发布");
  });
}

async function renderManagerFiles(base, refresh = null) {
  const taskId = state.task.id;
  const reloadFiles = refresh || (() => openTask(taskId));
  const data = await api(base + "/files");
  if (state.task?.id !== taskId || !document.querySelector("#review-settings")) return;
  if (state.task.collection_mode === "files") for (const id of ["generate", "generate-preview"]) document.getElementById(id)?.remove();
  const section = document.createElement("section");
  section.className = "card";
  document.querySelector("#review-settings").before(section);
  const admin = state.task.can_operate;
  section.innerHTML = '<h2>发布文件</h2><p class="help">只有待填写模板需要提交成品，公共说明和汇总数据无需提交。删除后用户不能继续下载该文件，可在这里恢复；历史提交保留。</p>' +
    table(["文件", "用途", "状态", "操作"], data.files.map(file => [esc(file.name),
      admin ? '<select aria-label="' + esc(file.name + '的用途') + '" data-file-role="' + file.id + '">' + roleOptions(file.role) + '</select>' : esc(fileRoles[file.role]),
      file.deleted ? "已删除" : "已发布文件", '<div class="row">' + (!file.deleted ? '<button type="button" data-task-download="' + file.id + '">下载</button>' : '') +
      (admin ? '<button type="button" data-task-change="' + file.id + '" data-action="' + (file.deleted ? "restore" : "delete") + '">' + (file.deleted ? "恢复" : "删除") + '</button>' : '') + '</div>'])) +
    (admin ? '<form id="add-task-files"><h3>继续添加文件</h3><div id="task-file-picker"></div><button class="actions">上传选中文件</button></form>' : '');
  section.querySelectorAll("[data-task-download]").forEach(button => button.onclick = () => download('/task-files/' + button.dataset.taskDownload + '/download', data.files.find(f => f.id === button.dataset.taskDownload).name).catch(e => notice(e.message, true)));
  const change = async (id, action, role = null) => {
    await api('/task-files/' + id, {method: "PATCH", json: {expected_revision: data.revision, action, role}});
    await reloadFiles();
  };
  section.querySelectorAll("[data-task-change]").forEach(button => button.onclick = () => change(button.dataset.taskChange, button.dataset.action).catch(e => notice(e.message, true)));
  section.querySelectorAll("[data-file-role]").forEach(select => select.onchange = () => change(select.dataset.fileRole, "role", select.value).catch(e => notice(e.message, true)));
  if (admin) {
    const picker = filePicker(section.querySelector("#task-file-picker"), true);
    bind("#add-task-files", async () => {
      const form = new FormData(); picker.appendTo(form); form.set("expected_revision", data.revision);
      await api(base + "/files", {method: "POST", body: form}); await reloadFiles(); notice("文件已添加");
    });
  }
}

async function filesUserTask(item) {
  const taskId = state.task.id, base = "/tasks/" + taskId;
  const [published, own] = await Promise.all([api(base + "/files"), api(base + "/my-files")]);
  if (state.task?.id !== taskId) return;
  const locked = item && item.status !== "returned";
  const templates = published.files.filter(f => f.role === "template");
  state.item = item || null;
  state.draft = {revision: own.revision};
  shell(taskHeading() + '<div class="grid"><div><section class="card"><h2>管理员发布的文件</h2><div id="public-files"></div></section>' +
    '<section class="card"><h2>我的材料</h2>' + (item ? tag(item.status) : '<p>尚未提交</p>') +
    '<p>账号登记姓名：<strong>' + esc(own.registered_name || '未填写，请使用已登记真实姓名的账号') + '</strong></p>' +
    '<p class="help">只上传你完成的材料，公共说明和汇总数据不用重复上传。AI会自动识别成品对应的模板；不确定时才请你确认。材料姓名须与账号登记姓名一致，再按姓名核对总表。</p>' +
    '<form id="upload-many"><div id="user-file-picker"></div><button class="actions" ' + (locked ? "disabled" : "") + '>上传并保存文件</button></form>' +
    '<div id="my-file-list"></div><div class="row actions"><button id="submit-many" ' + (locked ? "disabled" : "") + '>直接提交管理员</button><button id="check-many" class="primary" ' + (locked ? "disabled" : "") + '>AI 检查并提交</button></div>' +
    '<p class="help">审核未通过不会自动删除。点击删除后，旧文件会移到左侧“材料工作台 → 回收站”，可下载或恢复；历史提交版本保留。旧版.doc/.ppt及无法完整解析的内容保留人工审核。</p><div id="ai-submit-result"></div></section></div>' +
    '<section class="card"><h2>审核记录与版本文件</h2><div id="history">尚未提交</div></section></div>');
  const picker = filePicker(document.querySelector("#user-file-picker"), false);
  if (locked) document.querySelector("#user-file-picker input").disabled = true;
  const publicList = document.querySelector("#public-files");
  publicList.innerHTML = table(["文件", "用途", "操作"], published.files.map(file => [esc(file.name), esc(fileRoles[file.role]), '<button data-public-file="' + file.id + '">下载</button>']));
  publicList.querySelectorAll("[data-public-file]").forEach(button => button.onclick = () => download('/task-files/' + button.dataset.publicFile + '/download', published.files.find(f => f.id === button.dataset.publicFile).name).catch(e => notice(e.message, true)));
  document.querySelector("#my-file-list").innerHTML = table(["文件", "成品识别", "状态", "操作"], own.files.filter(file => !file.deleted).map(file => [esc(file.name) + '<small> · ' + fileSize(file.size) + '</small>',
    (!templates.length ? '按管理员要求检查（无必交模板）' : '<details><summary>' + (templates.some(t => t.id === file.template_id) ? '已手动指定模板' : '自动识别（可手动指定模板）') + '</summary><select aria-label="' + esc(file.name + '对应的模板') + '" data-link-file="' + file.id + '" ' + (locked || file.deleted ? "disabled" : "") + '><option value="">自动识别，无需选择</option>' +
    templates.map(t => '<option value="' + t.id + '" ' + (file.template_id === t.id ? 'selected' : '') + '>' + esc(t.name) + '</option>').join("") + '</select></details>'),
    "已保存", '<div class="row"><button data-own-download="' + file.id + '">下载</button>' +
    '<button data-own-change="' + file.id + '" data-action="delete" ' + (locked ? "disabled" : "") + '>删除</button></div>']));
  document.querySelectorAll("[data-own-download]").forEach(button => button.onclick = () => download('/user-files/' + button.dataset.ownDownload + '/download', own.files.find(f => f.id === button.dataset.ownDownload).name).catch(e => notice(e.message, true)));
  const change = async (id, action, template_id = null) => {
    await api('/user-files/' + id, {method: "PATCH", json: {expected_revision: own.revision, action, template_id}});
    await openTask(taskId);
    if (action === "delete") notice("文件已移入回收站，可从左侧二级菜单下载或恢复。");
  };
  document.querySelectorAll("[data-own-change]").forEach(button => button.onclick = () => change(button.dataset.ownChange, button.dataset.action).catch(e => notice(e.message, true)));
  document.querySelectorAll("[data-link-file]").forEach(select => select.onchange = () => change(select.dataset.linkFile, "link", select.value || null).catch(e => notice(e.message, true)));
  bind("#upload-many", async () => {
    const form = new FormData(); picker.appendTo(form); form.set("expected_revision", own.revision);
    await api(base + "/my-files", {method: "POST", body: form}); await openTask(taskId); notice("文件已保存");
  });
  for (const [button, route] of [["#submit-many", "submit"], ["#check-many", "ai-submit"]]) bind(button, async () => {
    if (picker.length) throw new Error("还有选中的文件未上传，请先上传并保存");
    if (!own.files.some(f => !f.deleted)) throw new Error("请至少上传一份材料");
    const result = await api(base + "/files/" + route, {method: "POST", json: {expected_revision: own.revision, expected_version: item?.version || 0}});
    if (state.task?.id !== taskId || state.draft?.revision !== own.revision) return;
    if (route === "submit" || result.submitted) {await openTask(taskId); notice("整份材料包已提交管理端");}
    else showAiResult(result);
  });
  if (!locked && own.files.some(f => f.legacy && !f.deleted)) {
    const button = document.createElement("button"); button.id = "legacy-editor"; button.textContent = "打开原有字段编辑助手";
    document.querySelector("#my-file-list").after(button);
    bind("#legacy-editor", async () => {
      await navigate('/tasks/' + encodeURIComponent(taskId) + '/editor');
    });
  }
  if (item) renderHistory(await api('/submissions/' + item.id), "#history");
  const result = await api(base + "/files/ai-result");
  if (result && state.task?.id === taskId) showAiResult(result);
}


const purgeButton = row => '<button class="danger" data-purge-id="' + esc(row.id) + '">永久删除</button>';
const purgeCheckbox = row => '<input type="checkbox" data-purge-select="' + esc(row.id) + '" aria-label="选择 ' + esc(row.title || row.name) + '">';
const purgeToolbar = () => '<div class="row"><label><input type="checkbox" id="purge-all" aria-label="全选当前列表">全选</label><button id="purge-selected" class="danger" disabled>永久删除所选（0）</button><span class="help">可单个删除或勾选批量删除，每批最多100项。</span></div>';

function bindPermanentDeletion(kind, rows, reload) {
  if (!rows.length) return;
  const boxes = [...document.querySelectorAll('[data-purge-select]')];
  const all = document.querySelector('#purge-all');
  const batch = document.querySelector('#purge-selected');
  const selectedRows = () => rows.filter(row => boxes.some(box => box.checked && box.dataset.purgeSelect === row.id));
  const update = () => {
    const count = selectedRows().length;
    batch.disabled = count === 0;
    batch.textContent = '永久删除所选（' + count + '）';
    all.checked = count === rows.length;
    all.indeterminate = count > 0 && count < rows.length;
  };
  for (const box of boxes) box.addEventListener('change', update);
  all.addEventListener('change', () => { for (const box of boxes) box.checked = all.checked; update(); });
  const remove = async selected => {
    if (!selected.length || selected.length > 100) throw new Error('请选择1至100项后再删除');
    const scope = kind === 'tasks'
      ? '任务、发布文件、用户材料、历史版本、AI检查及审核记录将一并删除，无法在系统中恢复。'
      : '这些文件将从本人回收站永久删除，无法恢复。已提交的历史版本仍保留。';
    const names = selected.slice(0, 5).map(row => row.title || row.name).join('、');
    const confirmation = window.prompt('即将永久删除' + selected.length + '项：' + names + (selected.length > 5 ? '等' : '') + '\n' + scope + '\n请输入“永久删除”确认，取消则不删除。');
    if (confirmation === null) return;
    if (confirmation !== '永久删除') throw new Error('确认文字不匹配，未删除任何内容');
    await api(kind === 'tasks' ? '/tasks/purge' : '/recycle-bin/purge', {method: 'POST', json: {
      confirmation, items: selected.map(row => ({id: row.id, expected_revision: kind === 'tasks' ? row.publication_revision : row.revision}))
    }});
    await reload();
    notice('已永久删除' + selected.length + '项。');
  };
  bind('#purge-selected', () => remove(selectedRows()));
  for (const row of rows) bind('[data-purge-id="' + row.id + '"]', () => remove([row]));
}


async function renderRecycleBin() {
  const files = await api('/recycle-bin');
  state.task = null;
  state.draft = null;
  shell('<div class="heading"><div><h1>回收站</h1><p class="muted">这里存放你主动删除的材料。恢复后会回到原任务；历史提交版本始终保留。</p></div></div>' +
    '<section class="card">' + (files.length ? purgeToolbar() + table(['选择', '文件', '所属任务', '删除时间', '操作'], files.map(file => [purgeCheckbox(file),
      esc(file.name) + '<small> · ' + fileSize(file.size) + '</small>', esc(file.task_title),
      esc(file.deleted_at ? new Date(file.deleted_at).toLocaleString() : '历史删除记录'),
      '<div class="row"><button data-trash-download="' + file.id + '">下载</button>' +
      '<button data-trash-restore="' + file.id + '" ' + (file.can_restore ? '' : 'disabled') + '>恢复到原任务</button>' + purgeButton(file) + '</div>' +
      (file.can_restore ? '' : '<small>任务未发布、已撤回或材料正在审核时，暂不能恢复。</small>')])) :
      '<p class="empty">回收站为空。</p>') + '</section>');
  bindPermanentDeletion('files', files, () => recycleBin());
  document.querySelectorAll('[data-trash-download]').forEach(button => button.onclick = () =>
    download('/recycle-bin/' + button.dataset.trashDownload + '/download', files.find(f => f.id === button.dataset.trashDownload).name).catch(e => notice(e.message, true)));
  document.querySelectorAll('[data-trash-restore]').forEach(button => bind('[data-trash-restore="' + button.dataset.trashRestore + '"]', async () => {
    const file = files.find(f => f.id === button.dataset.trashRestore);
    await api('/user-files/' + file.id, {method: 'PATCH', json: {action: 'restore', expected_revision: file.revision}});
    await recycleBin();
    notice('文件已恢复到“' + file.task_title + '”，可返回材料工作台查看。');
  }));
}


async function renderDeletedTasks() {
  const tasks = await api('/tasks?archived=true');
  shell('<div class="heading"><div><h1>已删除任务</h1><p class="muted">这些任务已停止使用，所有用户都不能再打开或提交。恢复后需重新发布。</p></div></div>' +
    '<section class="card">' + (tasks.length ? purgeToolbar() + table(['选择', '任务', '操作'], tasks.map(task => [purgeCheckbox(task), esc(task.title),
      '<div class="row"><button data-restore-task="' + task.id + '">恢复任务</button>' + purgeButton(task) + '</div>'])) : '<p>暂无已删除任务。</p>') + '</section>');
  bindPermanentDeletion('tasks', tasks, async () => {
    state.user = await api('/me');
    await navigate(state.user.can_operate_tasks ? '/tasks/deleted' : '/tasks');
  });
  for (const task of tasks) bind('[data-restore-task="' + task.id + '"]', async () => {
    await api('/tasks/' + task.id + '/restore', {method: 'POST', json: {expected_revision: task.publication_revision}});
    await navigate('/tasks/deleted');
    notice('任务已恢复，仍保持撤回状态，请编辑后重新发布。');
  });
}


async function renderEditTask(taskId) {
  const task = await api('/tasks/' + taskId);
  if (!task.can_operate) throw new Error('仅任务管理员或已指派审批员可修改任务');
  if (task.published) throw new Error('请先点击“撤回并修改”');
  const users = await api('/tasks/' + taskId + '/recipient-options');
  state.task = task;
  const selected = new Set(task.roster.map(row => row['学号']));
  const legacy = task.collection_mode === 'structured';
  const editPath = '/tasks/' + encodeURIComponent(taskId) + '/edit';
  shell('<div class="heading"><div><h1>修改收集任务</h1><p class="muted">当前任务未发布，修改后可重新发布。已有材料与审核记录保留。</p></div><button id="back-task">返回任务</button></div>' +
    '<form id="edit-task-form" class="card"><label for="edit-title">任务名称</label><input id="edit-title" required maxlength="200" value="' + esc(task.title) + '">' +
    '<label for="edit-requirements">填写要求</label><textarea id="edit-requirements" maxlength="10000">' + esc(task.requirements) + '</textarea>' +
    '<h2>接收用户</h2><p class="help">取消选择后，该用户不能再处理此任务；已有提交仍由管理员保留。</p>' +
    table(['选择', '用户编号', '姓名', '班级/小组'], users.map(person => [
      '<input type="checkbox" aria-label="接收用户 ' + esc(person.id) + '" data-edit-recipient="' + esc(person.id) + '" ' +
      (selected.has(person.id) ? 'checked ' : '') + (legacy ? 'disabled' : '') + '>', esc(person.id), esc(person.display_name), esc(person.group_name)])) +
    (legacy ? '<p class="help">旧版结构化任务保留原汇总名单。</p>' : '') +
    '<button class="primary">保存修改</button></form><div id="review-settings" hidden></div>');
  bind('#back-task', () => openTask(taskId));
  document.querySelectorAll('[data-edit-recipient]').forEach(box => box.onchange = () =>
    box.checked ? selected.add(box.dataset.editRecipient) : selected.delete(box.dataset.editRecipient));
  const rememberForm = () => ({title: document.querySelector('#edit-title').value, requirements: document.querySelector('#edit-requirements').value, recipients: [...selected]});
  // File operations redraw this page. Keep the unsaved form values across those operations.
  const redraw = async () => {
    const pending = rememberForm();
    await navigate(editPath);
    document.querySelector('#edit-title').value = pending.title;
    document.querySelector('#edit-requirements').value = pending.requirements;
    for (const box of document.querySelectorAll('[data-edit-recipient]')) {
      box.checked = pending.recipients.includes(box.dataset.editRecipient);
      box.dispatchEvent(new Event('change'));
    }
  };
  bind('#edit-task-form', async () => {
    await api('/tasks/' + taskId + '/settings', {method: 'PATCH', json: {...rememberForm(),
      expected_revision: task.publication_revision, expected_files_revision: task.files_revision}});
    await openTask(taskId);
    notice('修改已保存，请确认后点击“重新发布任务”。');
  });
  await renderManagerFiles('/tasks/' + taskId, redraw);
}
