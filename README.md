# 实验室设备预约与报修系统

校园软件系统实训项目。使用 Vue 与 Spring Boot 实现学生预约实验室设备、管理员审批与处理报修，通过轻量 3D 场景展示设备位置与状态。

## 当前状态

系统已接通真实登录、设备预约、审批与签到、报修、图片上传、用户管理、统计看板和空间布置。学生与管理员通过各自的账号进入系统，业务记录与布局保存在 MySQL。

初始台账有六间实验室、29 台设备。除智能制造 A201 和电子创新 B302，还包括生物显微 C203、基础化学 D204、食品检测 E105 和物理光学 F301。学生可切换三维与平面图，点击器材或外围标签查看用途、规格和可约时段。

<a id="ai-start"></a>

## 给 AI 编程助手的启动提示词

在要运行项目的 Windows 电脑上，复制下面整段给能操作本机终端的编程助手。

```text
请在这台 Windows 电脑上实际启动 LabSpace 实验室设备预约与报修系统，最后把可操作的页面打开给我。
仓库地址 https://github.com/abc3026678504-collab/lab-reserve-3d

1. 首次使用就克隆仓库的 main 分支。如果本机已有项目，先查看 Git 状态。在干净的 main 分支上用 git pull --ff-only 更新；如有本地改动或分支分叉，将远端 main 克隆到另一个空目录。阅读根目录的 AGENTS.md 和 README.md。
2. 检查 JDK 8、Node.js/npm 和 MySQL 8。让 JAVA_HOME 指向 JDK 8，在项目根目录用 backend\mvnw.cmd -v 确认 Java 1.8 和 Maven 3.8.8。优先使用仓库自带的 Maven Wrapper。
3. 确认 MySQL 服务可连接，检查 lab_reserve_db。仅在首次建库或空库时，从项目根目录打开 MySQL 客户端，在同一连接依次执行 SOURCE backend/src/main/resources/db/schema.sql 和 SOURCE backend/src/main/resources/db/subject_labs.sql。schema.sql 会重建表，已有业务数据时请保留；需要补齐学科实验室时，先 USE lab_reserve_db，再单独执行 subject_labs.sql。
4. 在根目录执行 npm.cmd --prefix frontend ci。用 VS Code 打开项目根目录，选择“一键启动前后端”，按 F5，让我在密码框输入本机 MySQL 密码。如果使用终端，就通过本机安全输入为后端进程设置 DB_PASSWORD，在 backend 运行 .\mvnw.cmd spring-boot:run，在另一个终端的 frontend 运行 npm.cmd run dev。数据库密码仅用于本机进程。
5. 等后端输出 Started LabReserveApplication，打开 Vite 终端显示的实际地址。用鼠标点击“填入学生演示账号”和“登录”，确认能看到实验室和设备；再退出并用管理员演示账号登录，确认工作台有数据。保留服务运行，告诉我实际访问地址，以及怎样停止服务。
```

## 开始工作

1. 所有开发工具首先阅读根目录 `AGENTS.md`。
2. 反重力从 `docs/handoffs/ANTIGRAVITY-DESIGN.md` 开始，按 `docs/DESIGN-BRIEF.md` 完成前端视觉工作。
3. 项目范围见 `docs/PRODUCT.md`，数据衔接约定见 `docs/FRONTEND-CONTRACT.md`。
4. 阶段状态见 `docs/PROGRESS.md`。任何完成声明都要有实际验证依据。

## 目录

```text
frontend/                 Vue 前端、业务服务与实验室场景
backend/                  Spring Boot 后端及数据库初始化脚本
docs/
  PRODUCT.md              产品边界与后续业务要求
  DESIGN-BRIEF.md         视觉方向与页面设计要求
  FRONTEND-CONTRACT.md    模拟数据与未来接入边界
  PROGRESS.md             阶段进度与交接记录
  handoffs/
    ANTIGRAVITY-DESIGN.md  反重力任务书及启动提示词
```

## 技术基线

- 前端：Vue 3、TypeScript、Vite 5、Vue Router；3D 使用 Three.js。
- 后端：JDK 8、Spring Boot 2.7.18、MyBatis-Plus 3.5.3.1、MySQL 8。
- 前后端分离。业务时间统一按 Asia/Shanghai 解释。
- 版本基线来自课堂资料，为课堂兼容性约束；不代表生产环境最新技术建议。

## 启动后端

在项目根目录打开 PowerShell，运行 `mysql --default-character-set=utf8mb4 -u root -p` 并输入本机 MySQL 密码。**仅在新装或明确需要重置演示库时**，将下面两行一起复制到同一个 MySQL 客户端。第一行选择 `lab_reserve_db` 并重建九张表，第二行补齐四间学科实验室和十二台器材。

```sql
SOURCE backend/src/main/resources/db/schema.sql
SOURCE backend/src/main/resources/db/subject_labs.sql
```

已有项目库升级时，先执行 `USE lab_reserve_db;`，再单独执行第二行。增量脚本跳过已存在的房间，保留布局与业务记录。样例日期在建库时生成。

### IDE 按 F5 启动

1. 安装 JDK 8、Node.js、MySQL 8。令 `JAVA_HOME` 指向 JDK 8，在打开 IDE 的终端用 `backend\mvnw.cmd -v` 确认输出为 Java 1.8。仓库附 Maven 3.8.8 启动脚本，首次运行需要联网下载并校验 Maven 和项目依赖。
2. 在根目录执行 `npm.cmd --prefix frontend ci`，再用 Trae 或 VS Code 打开包含 `.vscode` 的项目根目录。
3. 在“运行和调试”选择“一键启动前后端”，按 **F5**。点击顶部的 MySQL 密码输入框，输入并回车。IDE 通过后端进程的 `DB_PASSWORD` 环境变量传入凭据。两个单独启动项也可以分别运行。
4. 等待后端终端出现 `Started LabReserveApplication`，打开前端终端显示的 Local 地址，通常为 `http://localhost:5173`。点击停止可结束组合启动。上述流程使用 IDE 内置 JavaScript 调试终端执行 Maven 和 Vite，Java 源码断点调试需另配 Java 调试器。

单独从 PowerShell 启动后端时，从项目根目录执行：

```powershell
cd backend
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new('', (Read-Host '本机 MySQL 密码' -AsSecureString)).Password
.\mvnw.cmd spring-boot:run
```

默认数据库为 `127.0.0.1:3306/lab_reserve_db`，用户为 `root`。可设置 `DB_HOST`、`DB_PORT`、`DB_NAME`、`DB_USER` 覆盖。本机数据库密码通过环境变量传入。

服务默认位于 `http://127.0.0.1:8080/api`。预置应用账号为管理员 `admin` 和学生 `student`，两者初始演示密码均为 `123456`。登录返回 `data.token`、`data.expiresIn`（秒）和 `data.user`；后续请求传入 `Authorization: Bearer <token>`。每个账号保留一个有效会话，有效期两小时。

| 方法和路径（相对 `/api`） | 用途与主要参数 |
| --- | --- |
| `POST /auth/login` | JSON 包含 `username`、`password` |
| `GET /auth/me`、`POST /auth/logout` | 获取当前用户、注销会话 |
| `GET /admin/users` | 管理员查询，支持 `page`、`size`（1～100）、`keyword`、`role`、`enabled` |
| `POST /admin/users` | 新建，包含 `username`、`name`、`affiliation`、`role`、`password`，可传 `enabled` |
| `PUT /admin/users/{id}` | 编辑用户名、姓名、组织与角色 |
| `PATCH /admin/users/{id}/status` | 传入布尔值字段 `enabled` |
| `POST /admin/users/{id}/reset-password` | 传入新密码字段 `password` |
| `DELETE /admin/users/{id}` | 逻辑删除并保留历史关联与用户名。当前管理员不能删除自己 |

### 实验室与设备接口

下表路径均相对 `/api`。读取接口供已登录用户使用，`/admin` 下的接口需要管理员身份。

| 方法和路径 | 输入或返回值 |
| --- | --- |
| `GET /laboratories`、`GET /time-slots` | 实验室列表、按开始时间排列的时段 |
| `GET /booking-dates` | `timezone`、带偏移的 `serverTime`、上海当天起七天的 `dates` |
| `GET /devices`、`GET /devices/{id}` | 列表可按 `laboratoryId`、`placedOnly` 筛选；详情包含规格、说明和三维坐标 |
| `GET /admin/devices` | 服务端分页，支持 `page`、`size`、`laboratoryId`、`status`、`keyword` |
| `POST /admin/devices`、`PUT /admin/devices/{id}` | 提交完整 Device 档案，结构见前端 `types/domain.ts`；新增可省略 ID，编辑时同一设备保留原实验室 |
| `PATCH /admin/devices/{id}/status`、`DELETE /admin/devices/{id}` | 状态请求含 `status`、`statusNote`，维修或停用须填写原因；删除保留历史记录 |
| `GET /laboratories/{id}/layout` | 返回已发布 Room，含家具与已摆放设备 |
| `GET /admin/laboratories/{id}/edition` | 返回 `revision`、`published`、`draft`，每个 Room 包含 `layout`、`devices`、`stored` |
| `PUT /admin/laboratories/{id}/edition` | 传入读取时的 `revision`、布尔值 `publish`、完整 `room`。包括已收纳设备，其 ID 另列在 `room.stored`。成功返回新版本号，版本过期返回 409 |
| `GET /devices/{id}/availability?date=YYYY-MM-DD` | 返回 `deviceId`、`date` 和逐时段的 `slotId/status/note` |
| `GET /laboratories/{id}/occupancy?date=YYYY-MM-DD&slotId=…` | 返回已摆放设备 ID 到时段状态的映射，供 3D 场景着色 |

保存草稿仅更新管理员版本。发布时，同一事务同步布局、新设备、坐标和收纳状态。台账操作也更新版本号，并把实际改变的字段合入已有草稿。未完成预约或未结报修会阻止收纳和删除。收纳标记与设备运行状态独立，恢复摆放后可继续使用原有运行状态。

可约性使用上海时钟。时段开始后停止接受新申请，已有预约继续显示占用状态，时段结束时记为已过。

## 预约、报修与看板接口

路径均相对 `/api`。列表支持 `page`、`size`（1～100）、`status`、`keyword`，分页结果在 `data.records`，总数在 `data.total`。

| 请求 | 输入与结果 |
| --- | --- |
| `POST /reservations` | 学生提交 `deviceId,date,slotIds,purpose`，返回逐时段预约数组。所选时段全部成功才写入。开放日期为上海今天起连续七天。 |
| `GET /my/reservations`、`GET /admin/reservations` | 学生仅查询本人，管理员可按人名、设备名或编号、预约号、用途检索。 |
| `POST /admin/reservations/{id}/approve`、`reject` | 可传 `{"reviewNote":"说明"}`。仅处理待审批预约，批准时重新检查设备、时段、课程及个人冲突。 |
| `POST /reservations/{id}/cancel`、`check-in` | 学生操作本人记录。待审批可取消；已批准可在开始前至少 30 分钟取消。签到默认从开始前 15 分钟至开始后 15 分钟，包含两个端点，且必须早于时段结束。 |
| `POST /files/upload` | 已登录用户上传 multipart 字段 `file`，返回 `data.url`。支持 PNG/JPEG，每张至多 5 MB、1600 万像素。图片保存在 `UPLOAD_DIR` 指定目录。 |
| `POST /repairs` | 学生提交 `deviceId,title,description,severity`（LOW/MEDIUM/HIGH），可附 `attachments`（至多六个已上传 URL）。新工单为 OPEN。 |
| `GET /my/repairs`、`GET /admin/repairs` | 分页记录包含 `attachments`、完整 `timeline` 和 `affectedReservationIds`。 |
| `POST /admin/repairs/{id}/confirm` | OPEN → IN_PROGRESS。可传 `{"strategy":"CANCEL","note":"维修说明"}`，默认取消，也支持 REJECT。未来待批/已批准预约以及仍可签到的预约会保留记录、处置原因和关联工单号。 |
| `POST /admin/repairs/{id}/resolve`、`close` | 修复后转 RESOLVED，最后一张维修中工单修复时恢复设备。OPEN 或 RESOLVED 可关闭。可传 `{"note":"说明"}`。 |
| `GET /admin/dashboard/summary` | 返回前端 `DashboardSummary`。容量为在场 AVAILABLE 设备数 × 每日时段数。收纳设备在分布中归入 DISABLED，保留原始运行状态。 |

签到与取消窗口在 `application.yml` 的 `lab.booking` 下配置。定时任务每分钟整点推进到期记录，时段开始仍待批、超过签到截止仍未签到时记为 EXPIRED，使用中到时结束记为 COMPLETED，并保留系统说明。已有项目库直接运行即可。

前端通过 `GET /booking-policy` 获取签到与取消窗口。预约和工单列表随记录返回设备名称、编号和所属实验室，已删除设备的记录仍可查看。

## 启动与交付

实测环境：Node.js `v26.13.0`，npm `11.20.0`（Windows 下若 PowerShell 禁止脚本策略，请使用 `npm.cmd`）。

```bash
cd frontend
npm ci
npm run dev
```

启动后默认访问 `http://localhost:5173/`（登录页），也可直接进入学生空间 `http://localhost:5173/lab` 或管理员工作台 `http://localhost:5173/admin`。如需强制查看二维平面降级视图，访问 `http://localhost:5173/lab?view=plan`。

常用命令：

```bash
cd frontend
npm run typecheck   # TypeScript 类型检查（vue-tsc -b）
npm run build       # 类型检查并生产构建
npm run preview     # 预览生产构建产物
```

页面预览截图位于 `docs/previews/`，设计执行说明见 `docs/DESIGN-NOTES.md`，阶段验证与交接细节见 `docs/PROGRESS.md`。

GitHub 仓库：[lab-reserve-3d](https://github.com/abc3026678504-collab/lab-reserve-3d)。

## Phase 5 验收与答辩

[测试报告](docs/TEST-REPORT.md) 提供独立测试库的初始化命令、JUnit 结果、真实页面走查和修复记录。[Skill 与 MCP 答辩指南](docs/AI-SKILL-MCP-GUIDE.md) 包含可复现的工具配置、概念问答和现场演示顺序。[项目验收 Skill](.agents/skills/lab-reserve-verifier/SKILL.md) 定义联调检查步骤。
