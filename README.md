# 实验室设备预约与报修系统

校园软件系统实训项目。使用 Vue 与 Spring Boot 实现学生预约实验室设备、管理员审批与处理报修，通过轻量 3D 场景展示设备位置与状态。

## 当前状态

已完成**阶段 A：前端美术设计与视觉实现**（由反重力 Antigravity 交付），包含可运行的 Vue 3 + TypeScript + Vite 5 前端原型、轻量 Three.js 实验室 3D 场景与二维平面降级视图、学生端与管理端全套核心页面及集中模拟数据。

管理员可在 `/admin/layout` 拖放家具和设备、调整布局并发布到当前浏览器的学生视图。草稿与发布版本保存在浏览器本地。预约、审批与报修使用虚构演示数据，正式认证、业务接口与数据库留待阶段 B 接入。

## 开始工作

1. 所有开发工具首先阅读根目录 `AGENTS.md`。
2. 反重力从 `docs/handoffs/ANTIGRAVITY-DESIGN.md` 开始，按 `docs/DESIGN-BRIEF.md` 完成前端视觉工作。
3. 项目范围见 `docs/PRODUCT.md`，数据衔接约定见 `docs/FRONTEND-CONTRACT.md`。
4. 阶段状态见 `docs/PROGRESS.md`。任何完成声明都要有实际验证依据。

## 目录

```text
frontend/                 前端，当前由反重力负责设计实现
backend/                  后端预留，当前不开发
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
- 后端计划：JDK 8、Spring Boot 2.7.18、MyBatis-Plus 3.5.3.1、MySQL 8。
- 前后端分离。业务时间统一按 Asia/Shanghai 解释。
- 版本基线来自课堂资料，为课堂兼容性约束；不代表生产环境最新技术建议。
- 前端依赖由反重力实现时选择兼容版本，提交锁文件；后端不在本阶段初始化。

## 启动与交付

实测环境：Node.js `v26.13.0`，npm `11.20.0`（Windows 下若 PowerShell 禁止脚本策略，请使用 `npm.cmd`）。

```bash
cd frontend
npm install
npm run dev
```

启动后默认访问 `http://localhost:5173/`（演示入口），也可直接进入学生空间 `http://localhost:5173/lab` 或管理员工作台 `http://localhost:5173/admin`。如需强制查看二维平面降级视图，访问 `http://localhost:5173/lab?view=plan`。

常用命令：

```bash
cd frontend
npm run typecheck   # TypeScript 类型检查（vue-tsc -b）
npm run build       # 类型检查并生产构建
npm run preview     # 预览生产构建产物
```

页面预览截图位于 `docs/previews/`，设计执行说明见 `docs/DESIGN-NOTES.md`，阶段验证与交接细节见 `docs/PROGRESS.md`。

GitHub 仓库：[lab-reserve-3d](https://github.com/abc3026678504-collab/lab-reserve-3d)。
