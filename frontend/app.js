"use strict";
const root = document.querySelector("#app");
let navigationEpoch = 0;
class NavigationCancelled extends Error {}
const state = {
  token: sessionStorage.getItem("token"),
  user: null,
  task: null,
  draft: null,
  item: null,
};
const labels = {
  student: "用户",
  admin: "管理员",
  reviewer: "初审员",
  final_reviewer: "终审员",
  pending_initial: "待初审",
  pending_admin: "待管理员审核",
  pending_final: "待终审",
  returned: "退回修改",
  approved: "已通过",
};
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const tag = (status) =>
  '<span class="tag ' +
  esc(status) +
  '">' +
  esc(labels[status] || status) +
  "</span>";
function notice(text, error = false) {
  if (!text) return;
  const box = document.querySelector("#notice");
  box.textContent = text;
  box.className = error ? "error" : "";
  box.style.display = "block";
  clearTimeout(notice.timer);
  notice.timer = setTimeout(() => (box.style.display = "none"), 8000);
}
async function api(path, options = {}) {
  const epoch = navigationEpoch;
  const headers = { ...options.headers };
  if (state.token) headers.Authorization = "Bearer " + state.token;
  if (options.json) {
    headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(options.json);
    delete options.json;
  }
  const response = await fetch("/api" + path, { ...options, headers });
  if (epoch !== navigationEpoch) throw new NavigationCancelled();
  if (!response.ok) {
    const data = await response.json().catch(() => ({ detail: "请求失败" }));
    if (response.status === 401 && state.user) {
      state.token = null;
      state.user = null;
      sessionStorage.removeItem("token");
      await login();
      throw new NavigationCancelled();
    }
    const detail = data.detail;
    throw new Error(
      typeof detail === "string" ? detail : JSON.stringify(detail, null, 2),
    );
  }
  const data = await (options.blob ? response.blob() : response.json());
  if (epoch !== navigationEpoch) throw new NavigationCancelled();
  return data;
}
async function download(path, name, method = "GET") {
  const blob = await api(path, { method, blob: true });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function bind(selector, action) {
  const element = document.querySelector(selector);
  if (!element) return;
  element.addEventListener(
    element.tagName === "FORM" ? "submit" : "click",
    async (event) => {
      event.preventDefault();
      const buttons =
        element.tagName === "FORM"
          ? [...element.querySelectorAll("button")]
          : [element];
      buttons.forEach((button) => (button.disabled = true));
      try {
        await action(event);
      } catch (error) {
        if (!(error instanceof NavigationCancelled)) notice(error.message, true);
      } finally {
        buttons.forEach((button) => (button.disabled = false));
      }
    },
  );
}
function table(headers, rows) {
  return (
    '<div class="table-wrap"><table><thead><tr>' +
    headers.map((x) => "<th>" + esc(x) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr>" + row.map((x) => "<td>" + x + "</td>").join("") + "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function issues(rows) {
  return rows.length
    ? table(
        ["字段", "当前填写", "参考值", "问题"],
        rows.map((r) => [
          esc(r.field),
          esc(r.actual || "未填写"),
          esc(r.expected),
          r.kind === "missing" ? "缺少内容" : "内容不一致",
        ]),
      )
    : '<p class="good">核对完成，字段与参考数据一致。</p>';
}
function shell(content) {
  const roleLabel = state.task?.can_inspect && !state.task?.can_manage ? "任务审核员" : labels[state.user.role];
  root.innerHTML =
    '<div class="layout"><aside><div class="brand">班审通<span style="color:#9fb99c">.</span></div><button id="home">材料工作台</button><div class="account">' +
    esc(roleLabel) +
    " · " +
    esc(state.user.id) +
    '</div><button id="logout">退出</button></aside><main><div class="topline"><span>材料协作 / ' +
    esc(roleLabel) +
    "端</span><span>收集 · 核对 · 审核</span></div>" +
    content +
    "</main></div>";
  bind("#home", home);
  if (state.user.role === "admin") {
    const button = document.createElement("button");
    button.id = "users";
    button.textContent = "用户与班级/小组";
    document.querySelector("aside #home").after(button);
    bind("#users", userDirectory);
  }
  if (state.user.role === "admin" || state.user.can_operate_tasks || state.task?.can_operate) {
    const deleted = document.createElement("button");
    deleted.id = "deleted-tasks";
    deleted.textContent = "已删除任务";
    document.querySelector("aside #home").after(deleted);
    bind("#deleted-tasks", () => navigate('/tasks/deleted'));
  }
  if (state.user.role === "student") {
    const menu = document.createElement("nav");
    menu.className = "subnav";
    menu.setAttribute("aria-label", "材料工作台二级菜单");
    menu.innerHTML = '<button id="recycle-bin">回收站</button>';
    document.querySelector("aside #home").after(menu);
    bind("#recycle-bin", recycleBin);
  }
  bind("#logout", () => {
    state.token = null;
    state.user = null;
    sessionStorage.removeItem("token");
    state.returnTo = null;
    login();
  });
}
function renderLogin() {
  root.innerHTML =
    '<div class="login"><section class="intro"><div>班审通 / 材料协作</div><h1>材料有序收齐，<br>每次修改有迹可循。</h1><p>从模板分发、个人填报到逐项审核，让材料处理更清晰。</p></section><form class="login-form" id="login"><div class="brand">欢迎回来</div><p class="muted">登录后进入你的材料工作台</p><label for="username">账号 / 用户编号</label><input id="username" autocomplete="username" required><label for="password">密码</label><input id="password" type="password" autocomplete="current-password" required><button class="primary">登录工作台</button><p class="help">使用已有账号登录，或创建你的用户账号。</p><button id="show-register" type="button">注册新用户</button></form></div>';
  bind("#show-register", registerPage);
  bind("#login", async () => {
    const result = await api("/login", {
      method: "POST",
      json: {
        username: document.querySelector("#username").value,
        password: document.querySelector("#password").value,
      },
    });
    state.token = result.token;
    state.user = result.user;
    sessionStorage.setItem("token", result.token);
    await navigate(state.returnTo || '/tasks', {replace: true});
    state.returnTo = null;
  });
}
async function renderHome() {
  const [tasks, user] = await Promise.all([api("/tasks"), api("/me")]);
  state.user = user;
  state.task = null;
  shell(
    '<div class="heading"><div><h1>材料工作台</h1><p class="muted">查看收集任务，接着完成手边的材料。</p></div>' +
      (state.user.role === "admin"
        ? '<button id="new" class="primary">＋ 新建收集任务</button>'
        : "") +
      '</div><div class="stats"><div class="stat"><small>收集任务</small><strong>' +
      tasks.length +
      '</strong></div><div class="stat"><small>已发布</small><strong>' +
      tasks.filter((t) => t.published).length +
      "</strong></div></div><h2>全部任务</h2>" +
      (tasks.length
        ? tasks
            .map(
              (t) =>
                '<section class="card task"><div class="row spread"><div><h2>' +
                esc(t.title) +
                '</h2><p class="muted">' +
                esc(t.requirements || "按模板完成材料并提交审核") +
                "</p></div><div class=\"row task-actions\">" +
                tag(t.published ? "已发布" : t.withdrawn ? "已撤回" : "待发布") +
                (t.can_operate && t.published ? ' <button data-withdraw-task="' + esc(t.id) + '">撤回并修改</button>' : '') +
                ' <button data-task="' +
                esc(t.id) +
                '">打开任务 →</button>' +
                (t.can_operate ? ' <button data-delete-task="' + esc(t.id) + '">删除任务</button>' : '') + '</div></div></section>',
            )
            .join("")
        : '<section class="card empty">暂无收集任务' +
          (state.user.role === "admin"
            ? "，点击上方按钮创建。"
            : "，管理员发布后将在这里显示。") +
          "</section>"),
  );
  bind("#new", newTask);
  document
    .querySelectorAll("[data-task]")
    .forEach((b) =>
      bind('[data-task="' + b.dataset.task + '"]', () =>
        openTask(b.dataset.task),
      ),
    );
  for (const task of tasks.filter(t => t.can_operate)) {
    for (const action of ['withdraw', 'delete']) bind('[data-' + action + '-task="' + task.id + '"]', async () => {
      await api('/tasks/' + task.id + '/' + action, {method: 'POST', json: {expected_revision: task.publication_revision}});
      if (action === 'withdraw') await navigate('/tasks/' + encodeURIComponent(task.id) + '/edit');
      else await home();
      notice(action === 'withdraw' ? '任务已撤回，可修改后重新发布。' : '任务已删除，所有用户均不能再打开或提交；可从已删除任务恢复。');
    });
  }
}
function newStructuredTask() {
  shell(
    '<div class="heading"><div><h1>新建收集任务</h1><p class="muted">导入模板和汇总数据，确认字段后发布。</p></div></div><form id="create" class="card"><label for="title">任务名称</label><input id="title" name="title" required placeholder="例如：年度信息核对"><label for="requirements">填写要求</label><textarea id="requirements" name="requirements" placeholder="说明材料范围、格式要求与注意事项"></textarea><div class="fields"><div><label for="template">Word 收集模板</label><input id="template" name="template" type="file" accept=".docx" required></div><div><label for="roster">Excel 汇总表</label><input id="roster" name="roster" type="file" accept=".xlsx" required></div></div><p class="help">模板使用两列表格与 {{用户编号}} 等占位符。Excel 编号列使用文本格式，兼容“学号”列。</p><button id="preview" type="button">解析文件并匹配字段</button><div id="mapping"></div><div id="preview-data"></div><button id="create-button" class="primary actions" disabled>保存收集任务</button></form>',
  );
  let fields = [];
  const invalidate = () => {
    fields = [];
    document.querySelector("#mapping").innerHTML = "";
    document.querySelector("#preview-data").innerHTML = "";
    document.querySelector("#create-button").disabled = true;
  };
  document
    .querySelectorAll("input[type=file]")
    .forEach((input) => input.addEventListener("change", invalidate));
  bind("#preview", async () => {
    const form = document.querySelector("#create");
    if (!form.reportValidity()) return;
    const data = await api("/tasks/preview", {
      method: "POST",
      body: new FormData(form),
    });
    fields = data.fields;
    document.querySelector("#mapping").innerHTML =
      '<div class="divider"></div><h2>字段对应关系</h2><div class="fields">' +
      fields
        .map(
          (f, i) =>
            '<div><label for="map' +
            i +
            '">' +
            esc(f) +
            '</label><select id="map' +
            i +
            '">' +
            data.columns
              .map(
                (c) =>
                  "<option " +
                  (c === data.suggestedMapping[f] ? "selected" : "") +
                  ">" +
                  esc(c) +
                  "</option>",
              )
              .join("") +
            "</select></div>",
        )
        .join("") +
      "</div>";
    document.querySelector("#preview-data").innerHTML =
      (data.issues.length
        ? '<div class="note">' +
          data.issues
            .map((r) => "第 " + r.row + " 行 · " + esc(r.errors.join("；")))
            .join("<br>") +
          "</div>"
        : "") +
      '<h3 class="actions">数据预览 · ' +
      data.rows.length +
      " 人</h3>" +
      table(
        data.columns,
        data.rows.map((row) => data.columns.map((c) => esc(row[c]))),
      );
    document.querySelector("#create-button").disabled = data.issues.some(
      (x) => x.severity !== "warning",
    );
  });
  bind("#create", async () => {
    if (!fields.length) throw new Error("请先解析文件");
    const form = new FormData(document.querySelector("#create"));
    form.set(
      "mapping",
      JSON.stringify(
        Object.fromEntries(
          fields.map((f, i) => [f, document.querySelector("#map" + i).value]),
        ),
      ),
    );
    const result = await api("/tasks", { method: "POST", body: form });
    notice("任务已保存，默认由管理员全权审核，可在任务中修改审核方式后发布。");
    await openTask(result.id);
  });
}
async function renderTask(id, page = null) {
  state.task = await api("/tasks/" + id);
  const items = await api("/tasks/" + id + "/submissions");
  if (page?.reviewId) {
    if (!state.task.can_inspect) throw new Error('无权打开审核页面');
    shell(taskHeading() + '<button id="back-task">返回任务</button><div id="review-panel"></div>');
    bind('#back-task', () => openTask(id));
    await renderReviewPanel(page.reviewId);
    return;
  }
  if (page?.editor) {
    await userTask(items[0]);
    for (const key of ['upload', 'submit', 'ai-submit', 'precheck']) document.getElementById(key)?.remove();
    const back = document.createElement('button'); back.textContent = '返回全部文件'; back.onclick = () => openTask(id);
    document.querySelector('main').prepend(back);
    return;
  }
  if (state.task.can_inspect) await managerTask(items);
  else await filesUserTask(items[0]);
}
function taskHeading() {
  return (
    '<div class="heading"><div><h1>' +
    esc(state.task.title) +
    '</h1><p class="muted">' +
    esc(state.task.requirements || "请核对并提交本次材料") +
    "</p><p class=\"muted\">" +
    (state.task.review_mode === "admin" ? "审核流程：管理员全权审核" : "审核流程：初审 → 终审") +
    "</p></div>" +
    tag(state.task.published ? "已发布" : state.task.withdrawn ? "已撤回" : "待发布") +
    "</div>"
  );
}
async function userTask(item) {
  state.item = item || null;
  state.draft = null;
  try {
    state.draft = await api("/tasks/" + state.task.id + "/draft");
  } catch (e) {
    if (!e.message.includes("尚未保存草稿")) throw e;
  }
  const locked = item && !["returned"].includes(item.status);
  const row = state.task.roster[0];
  const visible = Object.keys(row).filter(
    (k) => !(k === "学号" && row["用户编号"]),
  );
  shell(
    taskHeading() +
      '<div class="grid"><div><section class="card"><div class="row spread"><h2>我的材料</h2>' +
      (item ? tag(item.status) : tag("待填写")) +
      '</div><p>下载模板填写，或直接上传本人 Word / Excel 材料。</p><button id="template-download">下载 Word 模板</button><form id="upload"><label for="document">上传材料</label><input id="document" name="document" type="file" accept=".docx,.xlsx" required ' +
      (locked ? "disabled" : "") +
      '><p class="help">支持 .docx、.xlsx，最大 10 MB。Excel 需仅包含本人一行数据。</p><button class="primary" ' +
      (locked ? "disabled" : "") +
      '>上传并保存草稿</button></form><div class="actions row"><button id="draft-download" ' +
      (!state.draft ? "disabled" : "") +
      '>下载当前草稿</button><button id="precheck" ' +
      (!state.draft ? "disabled" : "") +
      '>核对材料</button><button id="submit" class="primary" ' +
      (!state.draft || locked ? "disabled" : "") +
      ">" +
      (item?.status === "returned" ? "修改后重新提交" : "提交审核") +
      '</button></div><p id="draft-status" class="help">' +
      (state.draft
        ? "已保存草稿 · 修订 " + state.draft.revision
        : "上传后可保存、核对并提交。") +
      '</p><div id="check-result"></div></section><section class="card"><h2>修改与填报助手</h2><div id="editor"></div><form id="reference"><label for="reference-file">个人参考资料</label><input id="reference-file" name="reference" type="file" accept=".docx,.xlsx" required><button class="actions" ' +
      (!state.draft || locked ? "disabled" : "") +
      '>保存参考资料</button></form><form id="suggest"><label for="requirement">需要怎样修改？</label><textarea id="requirement" required placeholder="例如：按参考资料补齐信息，字号统一为 12 磅"></textarea><button class="actions" ' +
      (!state.draft || locked ? "disabled" : "") +
      '>获取 AI 修改建议</button></form><div id="suggestion"></div></section></div><div><section class="card"><h2>本次参考数据</h2>' +
      table(
        ["字段", "内容"],
        visible.map((k) => [esc(k), esc(row[k])]),
      ) +
      '</section><section class="card"><h2>审核进度与历史</h2><div id="history">' +
      (item ? "加载中…" : "提交后可在这里查看审核进度。") +
      "</div></section></div></div>",
  );
  const base = "/tasks/" + state.task.id;
  const aiButton = document.createElement("button");
  aiButton.id = "ai-submit";
  aiButton.className = "primary";
  aiButton.textContent = "AI 检查并提交";
  aiButton.disabled = !state.draft || !!locked;
  document.querySelector("#submit").classList.remove("primary");
  document.querySelector("#submit").textContent = "直接提交给管理员";
  document.querySelector("#submit").after(aiButton);
  const aiPanel = document.createElement("div");
  aiPanel.id = "ai-submit-result";
  document.querySelector("#check-result").after(aiPanel);
  const scopeNote = document.createElement("p");
  scopeNote.className = "muted";
  scopeNote.textContent = `审批依据：本任务「${state.task.title}」发布的要求、模板及汇总表中本人的数据；检查已保存的草稿第 ${state.draft?.revision || 0} 版。个人参考附件仅用于修改建议。`;
  aiPanel.before(scopeNote);
  bind("#ai-submit", async () => {
    if (document.querySelector("#document").files.length)
      throw new Error("请先上传并保存选中的文件");
    if (document.querySelector("#edit")?.dataset.dirty === "true")
      throw new Error("请先保存字段修改，再检查草稿");
    aiButton.textContent = "正在核对管理员要求…";
    const checkedTaskId = state.task.id;
    const checkedRevision = state.draft.revision;
    try {
      const result = await api(base + "/draft/ai-submit", {
        method: "POST",
        json: {
          expected_revision: state.draft.revision,
          expected_version: item?.version || 0,
        },
      });
      if (state.task?.id !== checkedTaskId || state.draft?.revision !== checkedRevision) return;
      if (result.submitted) {
        await openTask(state.task.id);
        notice("AI 检查通过，材料已提交管理端");
      } else showAiResult(result);
    } finally {
      aiButton.textContent = "AI 检查并提交";
    }
  });
  const lastAi = await api(base + "/draft/ai-result");
  if (lastAi && lastAi.revision === state.draft?.revision)
    showAiResult(lastAi.result);
  bind("#template-download", () =>
    download(base + "/template", "收集模板.docx"),
  );
  bind("#draft-download", () =>
    download(base + "/draft/document", "我的材料.docx"),
  );
  bind("#upload", async () => {
    const form = new FormData(document.querySelector("#upload"));
    form.set("expected_revision", state.draft?.revision || 0);
    await api(base + "/draft", { method: "PUT", body: form });
    await openTask(state.task.id);
    notice("草稿已保存");
  });
  bind("#reference", async () => {
    await api(base + "/draft/reference", {
      method: "PUT",
      body: new FormData(document.querySelector("#reference")),
    });
    notice("个人参考资料已保存");
  });
  bind("#precheck", async () => {
    const blob = await api(base + "/draft/document", { blob: true });
    const form = new FormData();
    form.set("document", blob, "draft.docx");
    const result = await api(base + "/precheck", {
      method: "POST",
      body: form,
    });
    document.querySelector("#check-result").innerHTML =
      '<div class="divider"></div>' + issues(result.issues);
  });
  bind("#submit", async () => {
    const blob = await api(base + "/draft/document", { blob: true });
    const form = new FormData();
    form.set("document", blob, "draft.docx");
    form.set("expected_version", item?.version || 0);
    await api(base + "/submissions", { method: "POST", body: form });
    await openTask(state.task.id);
    notice("材料已提交，等待" + (state.task.review_mode === "admin" ? "管理员审核。" : "初审。"));
  });
  if (state.draft && !locked) {
    const data = await api(base + "/draft/fields");
    const keys = Object.keys(data.fields);
    document.querySelector("#editor").innerHTML =
      '<form id="edit"><p class="help">可直接编辑字段后保存，再提交审核。</p><div class="fields">' +
      keys
        .map(
          (k, i) =>
            '<div><label for="field' +
            i +
            '">' +
            esc(k) +
            '</label><input id="field' +
            i +
            '" value="' +
            esc(data.fields[k]) +
            '" ' +
            (["学号", "用户编号"].includes(k) ? "disabled" : "") +
            "></div>",
        )
        .join("") +
      '</div><button class="actions">保存字段修改</button></form>';
    document
      .querySelector("#edit")
      .addEventListener(
        "input",
        (event) => (event.currentTarget.dataset.dirty = "true"),
      );
    bind("#edit", async () => {
      const changes = Object.fromEntries(
        keys
          .filter((k) => !["学号", "用户编号"].includes(k))
          .map((k) => [
            k,
            document.querySelector("#field" + keys.indexOf(k)).value,
          ]),
      );
      await api(base + "/draft/apply", {
        method: "POST",
        json: { expected_revision: data.revision, changes },
      });
      await openTask(state.task.id);
      notice("字段修改已保存");
    });
  }
  bind("#suggest", async () => {
    const target = document.querySelector("#suggestion");
    const data = await api(base + "/draft/suggest", {
      method: "POST",
      json: { requirement: document.querySelector("#requirement").value },
    });
    if (!target.isConnected) return;
    if (!data.available) {
      document.querySelector("#suggestion").innerHTML =
        '<div class="note">' + esc(data.reason) + "</div>";
      return;
    }
    const before = await api(base + "/draft/fields");
    if (!target.isConnected) return;
    if (before.revision !== data.revision) throw new Error("草稿已变化，请重新获取修改建议");
    document.querySelector("#suggestion").innerHTML =
      '<div class="note">' +
      esc(data.explanation) +
      "</div>" +
      table(
        ["字段", "修改前", "建议值"],
        Object.entries(data.changes).map(([k, v]) => [
          esc(k),
          esc(before.fields[k]),
          esc(v),
        ]),
      ) +
      (data.font_size ? "<p>字号调整为 " + data.font_size + " 磅</p>" : "") +
      '<button id="apply" class="primary actions">确认并保存建议</button>';
    bind("#apply", async () => {
      await api(base + "/draft/apply", {
        method: "POST",
        json: {
          expected_revision: data.revision,
          changes: data.changes,
          font_size: data.font_size,
        },
      });
      await openTask(state.task.id);
      notice("修改已保存");
    });
  });
  if (item) {
    const detail = await api("/submissions/" + item.id);
    renderHistory(detail, "#history");
  }
}
function renderHistory(item, selector) {
  document.querySelector(selector).innerHTML =
    "<p>" +
    tag(item.status) +
    " · 第 " +
    item.version +
    " 版</p>" +
    item.reviews
      .map(
        (r) =>
          '<div class="history"><strong>' +
          esc(r.stage === "admin" ? "管理员审核" : r.stage === "initial" ? "初审" : "终审") +
          " · " +
          (r.decision === "return" ? "退回" : "通过") +
          "</strong><p>" +
          esc(r.opinion || "审核通过") +
          "</p><small>" +
          esc(r.actor + " · " + new Date(r.created).toLocaleString()) +
          "</small></div>",
      )
      .join("") +
    '<div class="row">' +
    item.versions
      .map(
        (v) =>
          '<button data-version="' +
          v.version +
          '">下载第 ' +
          v.version +
          " 版</button>",
      )
      .join("") +
    "</div>";
  document
    .querySelectorAll("[data-version]")
    .forEach((b) =>
      bind('[data-version="' + b.dataset.version + '"]', () =>
        download(
          "/submissions/" + item.id + "/versions/" + b.dataset.version,
          "材料-v" + b.dataset.version + (item.versions.find(v => String(v.version) === b.dataset.version)?.bundle ? ".zip" : ".docx"),
        ),
      ),
    );
  const historyTarget = document.querySelector(selector);
  for (const version of item.versions) {
    if (!version.files?.length) continue;
    const block = document.createElement("div");
    block.innerHTML = '<h3>第 ' + version.version + ' 版文件</h3>';
    for (const file of version.files) {
      const button = document.createElement("button");
      button.textContent = "下载 " + file.name;
      button.type = "button";
      button.addEventListener("click", () => download('/submissions/' + item.id + '/versions/' + version.version + '/files/' + file.file_id, file.name).catch(e => notice(e.message, true)));
      block.append(button);
    }
    historyTarget.append(block);
  }
}
async function managerTask(items) {
  const admin = state.task.can_manage;
  const operate = state.task.can_operate;
  const directory = admin ? await api("/users") : [];
  const groupsById = Object.fromEntries(
    directory.map((user) => [user.id, user.group_name]),
  );
  const taskGroups = [
    ...new Set(
      state.task.roster.map((row) => groupsById[row["学号"]]).filter(Boolean),
    ),
  ].sort();
  const counts = {
    submitted: items.length,
    approved: items.filter((x) => x.status === "approved").length,
  };
  shell(
    taskHeading() +
      '<div class="stats"><div class="stat"><small>收集人数</small><strong>' +
      state.task.roster.length +
      '</strong></div><div class="stat"><small>已提交</small><strong>' +
      counts.submitted +
      '</strong></div><div class="stat"><small>已通过</small><strong>' +
      counts.approved +
      '</strong></div></div><section class="card"><div class="row spread"><h2>任务操作</h2><div class="row">' +
      (operate
        ? '<button id="publish" class="primary" ' +
          (state.task.published ? "disabled" : "") +
          '>' + (state.task.withdrawn ? '重新发布任务' : '发布给用户') + '</button>' +
          (state.task.published ? '<button id="withdraw">撤回并修改</button>' : '<button id="edit-task">修改任务</button>') +
          (state.task.withdrawn ? '<span class="help">任务已撤回，暂停提交和审核；原材料及记录保留。</span>' : '') +
          (admin ? '<button id="generate-preview">预览批量生成</button><button id="generate">打包下载个人 Word</button>' : '')
        : "") +
      '<button id="export">导出审核汇总</button></div></div><div id="generation"></div></section><section class="card"><div class="row spread"><h2>材料收集与审核</h2><select id="filter" style="width:180px"><option value="">全部状态</option><option value="unsubmitted">未提交</option><option value="pending_initial">待初审</option><option value="pending_final">待终审</option><option value="returned">退回修改</option><option value="approved">已通过</option></select></div><div id="submission-list"></div></section><div id="review-panel"></div>',
  );
  const base = "/tasks/" + state.task.id;
  const settings = document.createElement("section");
  settings.className = "card";
  settings.id = "review-settings";
  document.querySelector("#filter").closest("section").before(settings);
  const description = state.task.review_mode === "admin"
    ? "管理员全权审核：管理员一次通过即可完成。"
    : `两级审核：${state.task.initial_reviewer_id} 初审 → ${state.task.final_reviewer_id} 终审。`;
  settings.innerHTML = "<h2>审核方式</h2><p>" + esc(description) + "</p>";
  const pendingAdmin = document.createElement("option");
  pendingAdmin.value = "pending_admin";
  pendingAdmin.textContent = "待管理员审核";
  document.querySelector("#filter").append(pendingAdmin);
  if (admin) {
    const reviewers = await api(base + "/reviewers");
    if (!settings.isConnected) return;
    const options = '<option value="">请选择审核人</option>' + reviewers.map(person =>
      '<option value="' + esc(person.id) + '">' + esc((person.display_name || person.id) + "（" + person.id + "）") + '</option>').join("");
    settings.innerHTML += '<form id="review-config"><label for="review-mode">选择审核方式</label>' +
      '<select id="review-mode"><option value="admin">管理员全权审核</option><option value="two_stage">指派两级审核</option></select>' +
      '<div id="review-assignments" class="fields"><div><label for="initial-reviewer">初审员</label><select id="initial-reviewer">' + options +
      '</select></div><div><label for="final-reviewer">终审员</label><select id="final-reviewer">' + options +
      '</select></div></div><p class="help">可指派已注册且不在本任务提交名单中的账号；不会授予其他任务权限。切换审核方式时，待审材料转入新流程起点，已通过、已退回及历史记录保留。</p>' +
      '<button class="actions" type="submit">保存审核方式</button></form>';
    const mode = document.querySelector("#review-mode");
    mode.value = state.task.review_mode;
    document.querySelector("#initial-reviewer").value = state.task.initial_reviewer_id || "";
    document.querySelector("#final-reviewer").value = state.task.final_reviewer_id || "";
    const toggleAssignments = () => {
      document.querySelector("#review-assignments").hidden = mode.value === "admin";
      for (const id of ["initial-reviewer", "final-reviewer"]) {
        document.getElementById(id).required = mode.value === "two_stage";
        document.getElementById(id).disabled = mode.value === "admin";
      }
    };
    mode.addEventListener("change", toggleAssignments);
    toggleAssignments();
    bind("#review-config", async () => {
      await api(base + "/review-config", {method: "PUT", json: {
        mode: mode.value,
        initial_reviewer_id: mode.value === "two_stage" ? document.querySelector("#initial-reviewer").value : null,
        final_reviewer_id: mode.value === "two_stage" ? document.querySelector("#final-reviewer").value : null,
        expected_revision: state.task.review_revision,
      }});
      await openTask(state.task.id);
      notice("审核方式与指派已保存");
    });
  }
  if (admin) {
    const select = document.createElement("select");
    select.id = "task-group";
    select.setAttribute("aria-label", "按班级/小组筛选材料");
    select.style.width = "180px";
    select.innerHTML =
      '<option value="">全部班级/小组</option><option value="__unassigned">未填写</option>' +
      taskGroups
        .map(
          (group) =>
            '<option value="' + esc(group) + '">' + esc(group) + "</option>",
        )
        .join("");
    document.querySelector("#filter").before(select);
  }
  const list = () => {
    const group = document.querySelector("#task-group")?.value || "";
    const filter = document.querySelector("#filter").value;
    const rows = state.task.roster
      .map((r) => ({ r, item: items.find((x) => x.student_id === r["学号"]) }))
      .filter(
        (x) =>
          (!filter || (x.item?.status || "unsubmitted") === filter) &&
          (!group ||
            (group === "__unassigned"
              ? !groupsById[x.r["学号"]]
              : groupsById[x.r["学号"]] === group)),
      );
    document.querySelector("#submission-list").innerHTML = table(
      [
        "用户编号",
        "姓名",
        ...(admin ? ["班级/小组"] : []),
        "状态",
        "版本",
        "操作",
      ],
      rows.map(({ r, item }) => [
        esc(r["用户编号"] || r["学号"]),
        esc(r["姓名"] || "—"),
        ...(admin ? [esc(groupsById[r["学号"]] || "未填写")] : []),
        item ? tag(item.status) : tag("未提交"),
        item ? item.version : "—",
        item
          ? '<button data-review="' + item.id + '">查看材料</button>'
          : "等待提交",
      ]),
    );
    document
      .querySelectorAll("[data-review]")
      .forEach((b) =>
        bind('[data-review="' + b.dataset.review + '"]', () =>
          reviewPanel(b.dataset.review),
        ),
      );
  };
  list();
  document.querySelector("#filter").addEventListener("change", list);
  document.querySelector("#task-group")?.addEventListener("change", list);
  bind("#publish", async () => {
    await api(base + "/publish", { method: "POST", json: {expected_revision: state.task.publication_revision} });
    await openTask(state.task.id);
    notice("任务已发布");
  });
  bind("#withdraw", async () => {
    const taskId = state.task.id;
    await api(base + "/withdraw", {method: "POST", json: {expected_revision: state.task.publication_revision}});
    await navigate('/tasks/' + encodeURIComponent(taskId) + '/edit');
    notice("任务已撤回，可修改内容后重新发布。");
  });
  bind('#edit-task', () => navigate('/tasks/' + encodeURIComponent(state.task.id) + '/edit'));
  bind("#generate-preview", async () => {
    const rows = await api(base + "/generation-preview");
    document.querySelector("#generation").innerHTML =
      '<div class="divider"></div>' +
      table(
        ["用户编号", "结果", "填入内容"],
        rows.map((r) => [
          esc(r.userId),
          r.status === "ready"
            ? tag("可生成")
            : '<span class="tag failed">' + esc(r.error) + "</span>",
          esc(
            Object.entries(r.values)
              .map(([k, v]) => k + "：" + v)
              .join(" / "),
          ),
        ]),
      );
  });
  bind("#generate", () => download(base + "/generate", "个人材料.zip", "POST"));
  bind("#export", () => download(base + "/export", "审核汇总.xlsx"));
  await renderManagerFiles(base);
}
let reviewRequest = 0;
async function renderReviewPanel(id) {
  const panel = document.querySelector("#review-panel");
  const request = ++reviewRequest;
  const item = await api("/submissions/" + id);
  if (item.task_id !== state.task?.id) throw new Error('审核材料不属于当前任务');
  if (!panel?.isConnected || request !== reviewRequest) return;
  const stage = item.allowed_review_stage;
  const allowed = !!stage;
  document.querySelector("#review-panel").innerHTML =
    '<div class="grid"><section class="card"><h2>材料核对 · ' +
    esc(item.student_id) +
    "</h2>" +
    (item.is_bundle ? '<p>本次提交包含多份原始文件，请按文件逐份核对；下方可单独下载或整包下载。</p>' : issues(item.issues)) +
    (item.ai_check
      ? '<div class="note">提交前 AI 检查通过：' +
        esc(item.ai_check.result.summary) +
        (item.ai_check.result.binding ? '<p>核对文件指纹：' +
          esc(item.ai_check.result.binding.documentSha256.slice(0, 12)) +
          ' · 草稿第 ' + esc(item.ai_check.result.binding.draftRevision) + ' 版</p>' : '') +
        "</div>"
      : "") +
    '<form id="ai-review"><label for="review-requirement">补充审查要求</label><textarea id="review-requirement" required placeholder="输入需要 AI 辅助检查的具体要求"></textarea><button class="actions">辅助审查</button></form><div id="ai-result"></div><form id="review-form"><label for="opinion">审核意见</label><textarea id="opinion" placeholder="退回时请明确说明需要修改的内容"></textarea><div class="row actions"><button id="approve" class="primary" type="button" ' +
    (!allowed ? "disabled" : "") +
    '>审核通过</button><button id="return" class="danger" type="button" ' +
    (!allowed ? "disabled" : "") +
    ">退回修改</button></div>" +
    (!allowed ? '<p class="help">当前角色或材料阶段不支持执行审核。</p>' : "") +
    '</form></section><section class="card"><h2>提交与审核记录</h2><div id="review-history"></div></section></div>';
  renderHistory(item, "#review-history");
  document
    .querySelector("#review-panel")
    .scrollIntoView({ behavior: "smooth", block: "start" });
  for (const decision of ["approve", "return"])
    bind("#" + decision, async () => {
      const opinion = document.querySelector("#opinion").value;
      if (decision === "return" && !opinion.trim())
        throw new Error("请填写退回意见");
      await api("/submissions/" + id + "/reviews", {
        method: "POST",
        json: { expected_version: item.version, expected_review_revision: item.review_revision, stage, decision, opinion },
      });
      await openTask(state.task.id);
      notice(decision === "return" ? "已退回，等待用户修改" : "审核已通过");
    });
  bind("#ai-review", async () => {
    const target = document.querySelector("#ai-result");
    const result = await api("/submissions/" + id + (item.is_bundle ? "/files/ai-check" : "/ai-check"), {
      method: "POST",
      json: {
        requirement: document.querySelector("#review-requirement").value,
        expected_version: item.version,
      },
    });
    if (!target.isConnected || result.version !== item.version) return;
    document.querySelector("#ai-result").innerHTML =
      '<div class="note">' +
      esc(result.ai.available ? result.ai.explanation : result.ai.reason) +
      "</div>";
  });
}
function renderRegisterPage() {
  root.innerHTML =
    '<div class="login"><section class="intro"><div>班审通 / 材料协作</div><h1>加入你的班级或小组</h1><p>注册后，管理员可以按班级、小组组织材料收集。</p></section><form id="register" class="login-form"><div class="brand">注册用户账号</div><label for="reg-name">姓名</label><input id="reg-name" required maxlength="64" autocomplete="name"><label for="reg-id">用户编号 / 学号</label><input id="reg-id" required pattern="[A-Za-z0-9_.-]{1,64}" maxlength="64" autocomplete="username"><p class="help">请与管理员汇总表中的编号保持一致。</p><label for="reg-group">班级/小组</label><input id="reg-group" required maxlength="64" placeholder="例如：软工241 / 项目一组"><label for="reg-password">密码</label><input id="reg-password" type="password" minlength="8" maxlength="128" autocomplete="new-password" required><label for="reg-confirm">确认密码</label><input id="reg-confirm" type="password" minlength="8" maxlength="128" autocomplete="new-password" required><button class="primary">注册并登录</button><button id="back-login" type="button">已有账号，返回登录</button></form></div>';
  bind("#back-login", login);
  bind("#register", async () => {
    const password = document.querySelector("#reg-password").value;
    if (password !== document.querySelector("#reg-confirm").value)
      throw new Error("两次密码不一致");
    const body = {
      username: document.querySelector("#reg-id").value.trim(),
      display_name: document.querySelector("#reg-name").value.trim(),
      group_name: document.querySelector("#reg-group").value.trim(),
      password,
    };
    await api("/register", { method: "POST", json: body });
    const session = await api("/login", {
      method: "POST",
      json: { username: body.username, password },
    });
    state.token = session.token;
    state.user = session.user;
    sessionStorage.setItem("token", session.token);
    await navigate(state.returnTo || '/tasks', {replace: true});
    state.returnTo = null;
    notice("注册成功，班级/小组信息已保存");
  });
}

async function renderUserDirectory() {
  const users = await api("/users");
  const groups = [
    ...new Set(users.map((user) => user.group_name).filter(Boolean)),
  ].sort();
  shell(
    '<div class="heading"><div><h1>用户与班级/小组</h1><p class="muted">按注册信息查找用户，核对任务名单。</p></div><button id="admin-accounts">管理员账号</button></div><section class="card"><div class="fields"><div><label for="user-group">班级/小组</label><select id="user-group"><option value="">全部班级/小组</option><option value="__unassigned">未填写</option>' +
      groups
        .map(
          (group) =>
            '<option value="' + esc(group) + '">' + esc(group) + "</option>",
        )
        .join("") +
      '</select></div><div><label for="user-search">搜索用户</label><input id="user-search" placeholder="姓名或用户编号"></div></div><p id="user-count" class="help"></p><div id="user-list"></div><button id="download-users" class="actions">导出当前分组名单</button></section>',
  );
  let filtered = users;
  bind('#admin-accounts', () => navigate('/administrators'));
  function render() {
    const group = document.querySelector("#user-group").value;
    const search = document
      .querySelector("#user-search")
      .value.trim()
      .toLowerCase();
    filtered = users.filter(
      (user) =>
        (!group ||
          (group === "__unassigned"
            ? !user.group_name
            : user.group_name === group)) &&
        (user.id + " " + user.display_name).toLowerCase().includes(search),
    );
    document.querySelector("#user-count").textContent =
      "共 " + filtered.length + " 位用户";
    document.querySelector("#user-list").innerHTML = table(
      ["用户编号", "姓名", "班级/小组", "操作"],
      filtered.map((user) => [
        esc(user.id),
        esc(user.display_name || "未填写"),
        esc(user.group_name || "未填写"),
        '<button data-manage-user="' + esc(user.id) + '">修改 / 删除用户</button>',
      ]),
    );
    for (const user of filtered) bind('[data-manage-user="' + user.id + '"]', () => navigate('/users/' + encodeURIComponent(user.id)));
  }
  document.querySelector("#user-group").addEventListener("change", render);
  document.querySelector("#user-search").addEventListener("input", render);
  bind("#download-users", async () => {
    const group = document.querySelector("#user-group").value;
    const query = new URLSearchParams({
      group_name: group,
      search: document.querySelector("#user-search").value.trim(),
    });
    await download("/users/export?" + query, "班级小组名单.xlsx");
  });
  render();
}

function showAiResult(result) {
  const panel = document.querySelector("#ai-submit-result");
  if (!panel || (result.binding && result.binding.taskId !== state.task?.id)) return;
  const title = result.passed
    ? "AI 检查通过"
    : result.status === "needs_attention"
      ? "尚未完成核验，请处理以下提示"
    : result.available
      ? "AI 检查未通过，请修改"
      : "AI 检查暂不可用";
  panel.innerHTML =
    '<div class="note"><strong>' +
    esc(title) +
    "</strong><p>" +
    esc(result.summary || result.reason || "") +
    (result.matched_name ? " · 核对姓名：" + esc(result.matched_name) : "") +
    "</p>" +
    (result.binding ? '<p>本次材料：' + esc(result.binding.taskTitle) +
      ' · 用户 ' + esc(result.binding.userId) + ' · 草稿第 ' +
      esc(result.binding.draftRevision) + ' 版 · 文件指纹 ' +
      esc(result.binding.documentSha256.slice(0, 12)) + '</p>' : '') +
    "</div>" +
    (result.pairings?.length ? '<p class="help">本次成品识别：' + result.pairings.map(pair =>
      esc(pair.fileName) + ' → ' + esc(pair.templateName || '按管理员要求检查') +
      (pair.method === 'manual' ? '（手动指定）' : '（自动识别）')).join('；') + '</p>' : '') +
    (result.issues?.length
      ? table(
          ["检查项", "检查依据", "处理提示"],
          result.issues.map((issue) => [esc(issue.field), esc(issue.requirement_quote || (result.source === "rules" ? "系统检查（非管理员填写要求）" : "未提供要求引用")), esc(issue.message)]),
        )
      : "");
}
