# 实验室设备预约与报修系统

校园软件系统实训项目。使用 Vue 与 Spring Boot 实现学生预约实验室设备、管理员审批与处理报修，通过轻量 3D 场景展示设备位置与状态。

## 当前状态

仅建立了 Git 仓库、需求边界与协作规则，尚未创建应用代码，也没有启动服务。

**当前安排：反重力（Antigravity）负责前端美术设计与视觉实现。业务逻辑、数据库和后端留到后续阶段。**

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

目前没有启动命令。反重力生成前端后应在此补充实际使用的 Node 版本、安装、运行、构建命令和端口，并说明哪些内容仍是演示数据。

本仓库仅在本地初始化，尚未创建或关联 GitHub/Gitee 远程仓库。
