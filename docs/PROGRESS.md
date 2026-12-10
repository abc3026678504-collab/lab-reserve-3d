# 阶段进度与交接

## 2026-12-09：仓库准备

- 状态：完成项目目录、Git 仓库初始化（main 分支）、产品边界、协作规则、视觉简报与交接任务。
- 已确认的用户偏好：**前端美术设计交给反重力**。
- 目前没有应用代码、依赖、数据库或运行中的服务。
- 当前任务负责人：反重力（由用户在 Antigravity 中启动）；尚未派发或运行。

## 阶段 A：前端美术与视觉实现

- 状态：已完成，待用户视觉评审。
- 范围：`docs/handoffs/ANTIGRAVITY-DESIGN.md`。
- 交付：Vue 3 + TypeScript + Vite 5 前端、主要页面、轻量 Three.js 3D 场景与 SVG 平面降级视图、集中模拟数据与服务适配层、截图与运行说明。
- 不包含：正式预约/审批/权限逻辑、数据库、后端。
- 完成后由用户评审视觉，再进入后续业务开发。

## 阶段 B：业务设计与后端实现

- 状态：Phase 1、2 已完成，详见下方 2026-12-10 记录。
- 任务：确定时间规则、数据库、HTTP 接口、认证权限、预约冲突控制、报修维修及自动到期处理。
- 接入原则：复用已完成的页面与视觉组件，通过适配层接入真实接口。

## 阶段 C：联调与实训验收

- 状态：未开始。
- 任务：完成真实业务闭环、异常路径与权限验证、运行部署说明及答辩材料。

## 每次交接必须填写

### 日期与执行者

### 完成内容与改动范围

### 启动方式与实际使用版本

### 验证命令及结果

### 浏览器查看与截图位置

### 模拟数据及未实现能力

### 已知问题与下一步

不要将计划写成已完成，不要把模拟提交称为真实业务通过。

---

## 2026-12-09：阶段 A 交接记录（前端美术与视觉实现）

### 日期与执行者

- 日期：2026-12-09
- 执行者：反重力（Antigravity）

### 完成内容与改动范围

- 新建 `docs/DESIGN-NOTES.md`：记录视觉方向（「浅色科研工作台」）、色板、排版、3D 场景与状态映射方案。
- 更新 `docs/FRONTEND-CONTRACT.md`：补充登记视觉阶段加入的可选扩展字段。
- 新建完整前端项目 `frontend/`（Vue 3 + TypeScript + Vite 5 + Vue Router 4 + Three.js + `@lucide/vue`）：
  - 统一设计变量与基础样式：`frontend/src/styles/{tokens,base,components}.css`
  - 领域与视图类型：`frontend/src/types/{domain,view}.ts`
  - 集中模拟数据与统一演示时钟：`frontend/src/mocks/{clock,laboratories,devices,layouts,reservations,repairs}.ts`
  - 服务适配层（Promise 异步返回，深拷贝防污染）：`frontend/src/services/{mockTransport,labService,reservationService,repairService,dashboardService,index}.ts`
  - 语义状态码映射：`frontend/src/constants/status.ts`
  - 应用壳与通用组件：`frontend/src/layouts/*`、`frontend/src/components/common/*`
  - 3D 实验室场景与降级平面图：`frontend/src/components/lab/scene/labSceneBuilder.ts`、`LabScene3D.vue`、`LabPlanFallback.vue`、`DeviceDetailPanel.vue`、`ReservationModal.vue`
  - 页面视图：`DemoEntryView.vue`（`/`）、`LabSpaceView.vue`（`/lab`）、`MyReservationsView.vue`（`/my/reservations`）、`RepairView.vue`（`/my/repairs`）、`AdminDashboardView.vue`（`/admin`）、`AdminDevicesView.vue`（`/admin/devices`）、`AdminReservationsView.vue`（`/admin/reservations`）、`AdminRepairsView.vue`（`/admin/repairs`）
- 新增页面预览截图：`docs/previews/01-demo-entry.png` ～ `08-admin-repairs.png`。
- 更新 `README.md` 与 `docs/PROGRESS.md`。
- 未触碰 `backend/**`，未修改根目录 `.gitignore`。

### 启动方式与实际使用版本

- Node.js：`v26.13.0`；npm：`11.20.0`（Windows PowerShell 禁止脚本执行策略时使用 `npm.cmd`）。
- 依赖锁文件：`frontend/package-lock.json`（已生成）。
- 本地启动：在 `frontend/` 下运行 `npm install` 后执行 `npm run dev`，默认端口 `5173`（`http://localhost:5173/`）。

### 验证命令及结果

- `npm.cmd run build`（即 `vue-tsc -b && vite build`）：**通过**（退出码 0，0 类型错误，耗时 2.51s，Three.js 已拆分为独立 chunk `three-*.js`）。
- 后端联调与业务规则测试：**未验证**（阶段 A 不开发后端与真实业务逻辑）。

### 浏览器查看与截图位置

- 在真实桌面浏览器（`http://localhost:5173`）完成交互检查：
  - 检查了 `/`、`/lab`（3D 与平面切换、切换设备、切换 A201/B302、维护中设备禁用预约）、预约弹窗（选时段、填用途、演示提交反馈）、`/my/reservations`（状态筛选与演示操作）、`/my/repairs`、`/admin`、`/admin/devices`、`/admin/reservations`、`/admin/repairs`。
  - 确认全程 **0 控制台错误 / 0 页面异常**。
  - 检查了 `1440×900` 与 `1366×768` 两个桌面视口：**无横向溢出、无主要按钮遮挡**。
  - 检查中发现 `<select>` 存在双重下拉箭头问题，已在 `components.css` 与 `LabSpaceView.vue` 中修复，并重新构建与复查截图确认解决。
- 截图保存于 `docs/previews/`：
  - `01-demo-entry.png`（演示入口 1440×900）
  - `02-lab-space-3d-1440.png`（学生实验室 3D 空间 1440×900）
  - `03-lab-space-plan-1440.png`（二维平面降级视图 1440×900）
  - `04-lab-space-3d-1366.png`（学生实验室 3D 空间 1366×768）
  - `05-my-reservations.png`（我的预约 1440×900）
  - `06-my-repairs.png`（设备报修与进度 1440×900）
  - `07-admin-dashboard.png`（管理员工作台 1440×900）
  - `08-admin-repairs.png`（报修工单管理 1440×900）

### 模拟数据及未实现能力

- 所有实验室（A201、B302 共 17 台设备）、预约记录（28 条）、报修工单（7 条）和演示用户均为虚构数据，集中存放于 `frontend/src/mocks/`，演示时钟固定为 `2026-12-10 10:20 (Asia/Shanghai)`。
- 工作台指标（今日占用率、待审批数、待处理报修、使用中设备）由 `dashboardService.ts` 根据模拟数据实时计算，无随机数字。
- **未实现能力**：真实登录与鉴权、角色权限控制、预约冲突校验与状态机流转、审批/取消/签到持久化、报修图片真实上传、维修确认与受影响预约的联动处置、定时过期任务、后端接口与数据库。所有提交按钮仅弹出明确标注的“演示提交，尚未连接后端”提示。

### 已知问题与下一步

- 视觉阶段无阻塞问题；`frontend/package.json` 使用 `@lucide/vue`（替代已弃用的 `lucide-vue-next`）。
- 建议下一步：待用户完成阶段 A 视觉评审后，进入阶段 B（后端设计与接口实现）；接入真实接口时仅需替换 `frontend/src/services/*.ts` 中的模拟实现，并补充真实登录态与错误处理，无需重写页面布局与 3D 场景。

## 2026-12-09 前端视觉优化

按用户提供的 [apple-design](https://github.com/emilkowalski/skills/tree/main/skills/apple-design) 调整入口、实验室空间、预约面板和管理端层级。入口预览图取自项目的 A201 模型。场景控件使用磨砂背景、边缘折射和随指针移动的高光。减少透明度或增强对比度时使用实色，减少动态效果时关闭跟随高光。

前端启动方式沿用 README。数据仍由原有演示服务提供。已通过 npm run build（含类型检查）。在 Chromium 检查角色入口、设备切换、3D 与平面切换、预约弹窗开关、管理端审批导航及减少透明度回退。截图见 docs/previews/glass-entry.png、glass-lab.png、glass-reserve.png、glass-admin.png。

## 2026-12-09 彩色卡片玻璃材质

Vue 界面使用 rdev/liquid-glass-react 的标准位移贴图，并适配其 RGB 分色折射。上游版本 ac48eab18d1f7f444ae30002d240cae29c863a21。贴图与上游许可证保存在 frontend/public/third-party/liquid-glass。应用范围包括入口模型卡、设备详情与时段、预约和报修选项、管理员指标卡。演示数据服务照常提供样例数据。

已运行 npm run build，含 TypeScript 检查。Chromium 验证了位移图加载、设备及预约时段选择、禁用状态、管理指标跳转、减少透明度回退。检查尺寸为 1440×900 与 1366×768。截图保存为 docs/previews/liquid-cards-lab.png 和 docs/previews/liquid-cards-admin.png。启动方式见 README。

## 2026-12-09 班审通按钮动效

依据班审通源码归档中 web/styles.css 的通用按钮及登录主按钮，将两档动效接入项目。角色入口、预约设备、预约提交和报修提交采用扫光与回弹。普通按钮、设备速选与分段控件按压缩到 98%。减少动态效果时关闭这些运动，只有精细指针悬停才触发扫光。

运行 npm --prefix frontend run build 通过。Chromium 实测入口悬停上浮 2px、光带位移、按下缩到 97% 并下移 1px，学生入口跳转和预约弹窗正常；减少动态效果时变形及光带均关闭。演示数据、启动命令沿用 README。

## 2026-12-09 实验室空间布置

管理员从「空间布置」进入三维编辑器，拖放、旋转、吸附、撤销并发布家具和设备。两间房间使用原有场景模型，可切换平面编辑。桌台会带动其上的设备移动与旋转。设备支持按模板新增、修改名称和型号规格、收纳并恢复。草稿与发布数据保存在当前浏览器，服务层统一向学生空间、设备台账和统计提供发布版本。

运行 `npm --prefix frontend run build` 通过。Chromium 实测三维拖动和台面落点、桌台联动、草稿刷新和房间切换、学生跨标签页更新、预约对收纳的限制，以及 WebGL 不可用时的平面编辑与键盘微调。检查了 1440×900、1366×768 和 390×844 视口。正式服务器持久化与跨设备同步留待后端阶段接入。

## 2026-12-10 · Phase 1 后端与数据库

Codex 在 `backend/` 新建 Spring Boot 2.7.18 工程。MySQL 8.0.26 的 `lab_reserve_db` 已初始化。九张表包含 2 间实验室、17 台设备、5 个时段、5 条教学或闭馆占用、28 条预约、7 张报修工单、18 条工单时间线事件及 11 个账号。发布布局保留 A201 的 20 件家具和 B302 的 17 件家具。学生账号沿用前端的 `stu-demo-01`（林晓舟），可关联已有预约和工单。

- 构建使用 Amazon Corretto 1.8.0_492、Maven 3.9.9、MyBatis-Plus 3.5.3.1。以 UTF-8 执行 `mvn clean package` 成功，class 文件主版本为 52。已通过 `backend/.mvn/jvm.config` 固定 Maven 默认文件编码，解决中文工作目录在本机 JDK 8 下导致的编译状态文件写入失败。启动命令和 API 字段见 README。
- 认证使用 BCrypt 和两小时有效的随机 Bearer Token，数据库仅保存令牌摘要。重新登录替换旧会话，退出、禁用、变更角色或重置密码会使原会话失效。管理员可筛选分页、新建、编辑、启停、重置密码和逻辑删除用户。
- 本轮在用户指定鼠标验收前已执行 37 次真实 HTTP 请求，覆盖认证、权限、分页、增改删、校验错误、禁用、重置密码、旧令牌及过期处理、自身保护。临时测试账号已清理。
- 按后续要求，使用 Computer Use 在可见浏览器中用鼠标操作本地 Swagger UI。学生登录成功，当前用户为林晓舟、角色 STUDENT，查询管理员用户列表返回 403。管理员登录后按“林晓舟”检索，返回 1 条记录；提交已有用户名返回 409；退出后再次检索返回 401。
- Vue 演示页的鼠标验收覆盖学生入口、A201 切到 B302、3D 切平面、点击 B302 的焊接工作台 2 号并看到五个维护时段和禁用预约按钮，以及管理员工作台打开预约审批列表。
- Vue 正式登录、用户管理页面和业务写入的端到端验收须等后续前后端联调。预约与报修状态流转、空间布局发布接口属于 Phase 2、3。

## 2026-12-10 · Phase 2 实验室、设备与空间布置

- 新增 15 个后端接口。设备台账和空间布置共用实验室行锁和版本号；过期编辑返回 409。草稿对学生不可见，发布时同步台账；维修状态、未结工单和有效预约参与对应的时段或收纳判断。实验室场景与设备详情复用同一套时段计算。Phase 1 数据库可直接使用，本次运行保留了项目库原有 17 台设备与两个初始布局。
- 将用户名冲突、设备编号冲突和标识冲突区分处理。复核发现 MyBatis 默认会话缓存会复用同一事务内的旧设备对象，已改为语句级缓存，保证获取布局行锁后重新读取设备。
- 脚本与构建：JDK 8 下 Maven clean package 成功。独立 MySQL 验收库中 63 次 Phase 2 HTTP 请求通过，覆盖权限、分页、可约性、台账写入、草稿隔离、版本竞争、收纳约束、发布同步以及错误反馈；同一版本的两个并发保存分别返回 200、409。另复跑 Phase 1 的 37 次 HTTP 检查通过。
- 已加入三个可重跑的 JUnit/MySQL 集成测试，覆盖草稿与台账的并发编辑保护、未结业务对删除和收纳的约束，以及上海时钟下使用中、课程占用和时段结束优先级。使用含初始样例的独立数据库，设置 DB_NAME、DB_PASSWORD 后在 backend 下执行 `mvn "-Dtest=LabIntegrationIT" test`，3 项通过。各测试事务结束时回滚。
- 鼠标验收：在可见的本地 Swagger UI 中登录管理员，点击保存 B302 草稿得到版本 1，重复提交旧版得到 409，选择发布并点击执行得到版本 2。新增一台示波器后重复提交同一编号，界面返回“设备编号已被使用”；点击查询示波器 12 月 11 日的可约性，第 3、4 时段显示“课程教学占用”。上述写入均位于验收库。
- Vue 页面操作：在现有 A201 空间布置页用鼠标从三维切到平面，选中并拖动盆栽，坐标从 (6.20, 3.90) 变为 (4.25, 3.00)，点击取消后恢复原位置。该页面仍走浏览器本地存储；连接真实后端后的最终用户操作验收安排在 Phase 4。
- Phase 5 交接：配置 `.vscode/launch.json` 时，在后端启动项为 `env.DB_PASSWORD` 引用本机环境变量或密码输入项，并在 F5 说明中列出设置方式。真实数据库密码不写入仓库。

## 2026-12-10 · Phase 3 预约、报修与工作台

- 多时段申请在同一事务内写入。实验室与申请人行锁分别保护同一设备和学生跨实验室的并发申请。预约校验同时检查运行状态与收纳标记，批准时复核时段、课程及冲突。取消、签到和每分钟状态推进使用上海时间。默认取消截止为开始前 30 分钟，默认签到窗口为开始前后各 15 分钟。
- 工单支持图片、时间线及受影响预约 ID。确认维修时更新台账与布局，可按策略取消或拒绝关联预约，并在预约上写入原因。仍有其他维修中工单时，台账继续显示维护。看板容量只统计在场可用设备；库房设备在看板分布中计入 DISABLED，台账保留实际运行状态。
- 代码验收使用独立 MySQL 库。JDK 8 下 `mvn "-Dtest=*IT" clean package` 通过 9 项集成测试；复跑时使用含初始样例的测试库，并设 `LAB_SCHEDULING_ENABLED=false`。72 次 HTTP 请求覆盖并发、越权、部分冲突整批回滚、审批、取消、附件校验、维修处置、分页及收纳统计。另在开启定时器的运行实例中观察到到期测试记录自动转为 EXPIRED 并写入系统备注。验收库与临时服务已清理，8080 已运行验收版本，项目库保留 28 条原预约，定时任务已按业务规则推进到期状态。
- **实际前端鼠标验收**从 Vue 首页进入。学生在 A201 打印机上选择两个时段、填写用途并提交，页面提示两条申请均为演示；在设备报修页选择严重、填写故障并提交，页面提示报修尚未发送。管理员从工作台批准预约、进入审批列表拒绝预约、从工单详情确认维修、标记修复和关闭工单，并看到了维修工单关联预约 r-1009。上述页面使用模拟数据。接口客户端操作未计入前端验收。
- **发现并修复**次日已批准预约在签到窗口前可点击签到。复验预约 r-1002 的列表及详情，两个入口均已禁用，详情显示“12月11日 13:45 开放签到”，取消入口仍可使用。Vue 类型检查及生产构建通过。
- **Phase 4 交接**：正式页面需从服务端时间和配置取得操作窗口，再用鼠标从同一用户入口验证预约提交、跨角色审批/报修、刷新后的持久化结果和看板变化。空间页的 `getLabLayout(id)` 返回接口 Room 中的 `data.layout`；报修页还需将现有故障描述等字段适配到工单 `title`、`description` 与附件 URL。
