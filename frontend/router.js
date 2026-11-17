"use strict";

let activeRoute = null;
const home = () => navigate('/tasks');
const login = () => navigate('/login', {replace: true});
const registerPage = () => navigate('/register');
const newTask = () => navigate('/tasks/new');
const openTask = id => navigate('/tasks/' + encodeURIComponent(id));
const userDirectory = () => navigate('/users');
const recycleBin = () => navigate('/recycle-bin');
const reviewPanel = id => navigate('/tasks/' + encodeURIComponent(state.task.id) + '/reviews/' + encodeURIComponent(id));

async function navigate(path, {replace = false, history = true} = {}) {
  path = path || '/tasks';
  if (!state.user && !['/login', '/register'].includes(path)) {
    state.returnTo = path;
    path = '/login';
    replace = true;
  } else if (state.user && ['/login', '/register'].includes(path)) {
    path = '/tasks';
    replace = true;
  }
  const epoch = ++navigationEpoch;
  activeRoute = path;
  state.task = null;
  state.draft = null;
  state.item = null;
  if (history && location.hash !== '#' + path) {
    window.history[replace ? 'replaceState' : 'pushState']({route: path}, '', '#' + path);
  } else if (location.hash !== '#' + path) {
    window.history.replaceState({route: path}, '', '#' + path);
  }
  document.title = '班审通 · 材料协作';
  root.innerHTML = '<main><p role="status">正在打开页面…</p></main>';
  try {
    const task = path.match(/^\/tasks\/([^/]+)(?:\/(edit|editor)|\/reviews\/([^/]+))?$/);
    if (path === '/login') renderLogin();
    else if (path === '/register') renderRegisterPage();
    else if (path === '/tasks') await renderHome();
    else if (path === '/tasks/new') await newCollection();
    else if (path === '/tasks/deleted') await renderDeletedTasks();
    else if (path === '/users') await renderUserDirectory();
    else if (path === '/administrators') await renderAdminAccounts();
    else if (/^\/users\/[^/]+$/.test(path)) await renderAccountEditor(decodeURIComponent(path.slice('/users/'.length)));
    else if (path === '/recycle-bin') await renderRecycleBin();
    else if (task) {
      const id = decodeURIComponent(task[1]);
      if (task[2] === 'edit') await renderEditTask(id);
      else await renderTask(id, {editor: task[2] === 'editor', reviewId: task[3] && decodeURIComponent(task[3])});
    } else throw new Error('页面不存在，请返回材料工作台');
    if (epoch !== navigationEpoch) return;
    document.title = (document.querySelector('h1')?.textContent || '材料协作') + ' · 班审通';
    window.scrollTo(0, 0);
  } catch (error) {
    if (error instanceof NavigationCancelled || epoch !== navigationEpoch) return;
    if (state.user) {
      shell('<section class="card"><h1>无法打开此页面</h1><p>' + esc(error.message) + '</p><button id="route-home">返回材料工作台</button></section>');
      bind('#route-home', home);
    } else {
      renderLogin();
      notice(error.message, true);
    }
  }
}

function onHistoryChange() {
  const path = location.hash.slice(1) || '/tasks';
  if (path !== activeRoute) navigate(path, {history: false});
}
window.addEventListener('popstate', onHistoryChange);
window.addEventListener('hashchange', onHistoryChange);

(async () => {
  if (state.token) {
    try { state.user = await api('/me'); }
    catch (error) {
      state.token = null;
      state.user = null;
      sessionStorage.removeItem('token');
    }
  }
  await navigate(location.hash.slice(1) || '/tasks', {replace: true});
})();
