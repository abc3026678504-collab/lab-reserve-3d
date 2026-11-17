# 班审通

面向通用材料收集与审核的应用，包含用户端、管理端及同源后端。

## 本地运行

使用 Python 3.11 或更新版本，在仓库根目录运行。

~~~powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m backend.manage examples
.venv/Scripts/python -m backend.manage user --username admin --role admin
.venv/Scripts/python -m backend.manage user --username first --role reviewer
.venv/Scripts/python -m backend.manage user --username last --role final_reviewer
.venv/Scripts/python -m backend.manage user --username 001 --role user
.venv/Scripts/python -m backend.manage user --username 002 --role user
.venv/Scripts/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
~~~

创建账号时交互输入密码。默认数据存放在被 Git 忽略的 private-data 目录，可以用 BANSHEN_DATA_DIR 指定独立目录。示例文件生成于 private-data/examples，全部为虚构资料。

打开 http://127.0.0.1:8000 使用用户端和管理端。打开 http://127.0.0.1:8000/docs 可以浏览和试调接口，http://127.0.0.1:8000/openapi.json 提供机器可读的接口契约。登录获得 token 后，在请求头传 Authorization: Bearer <token>。

~~~powershell
.venv/Scripts/python -m pytest -q
~~~

## 已实现

- 角色登录、用户数据隔离、管理员任务归属检查。
- 用户注册（姓名、用户编号、班级/小组），管理员按班级/小组和姓名筛选及导出名录。
- Word/Excel 上传、字段映射、发布、批量生成预览和逐人失败清单。
- 个人草稿、参考附件、规则预检、提交版本、初审、终审、退回和重交。
- 审核历史、旧版本下载、Excel 汇总导出。
- 可选的模型建议、修改确认和管理端 AI 检查，模型故障时保留规则检查和人工路径。
- 用户「AI 检查并提交」：与当前任务管理员要求及本人汇总记录核对；不通过保留草稿，通过自动进入当前任务的人工审核流程。

首版支持 .docx 两列表格，左侧为字段名，右侧为值。模板右侧使用 {{学号}}、{{姓名}} 等占位符。Excel 第一行是唯一且非空的列名，学号使用文本单元格。公式需要先转换为值。批量包内 results.json 记录学号和文件名的对应关系。

首版为单组织实例，管理员管理自己创建的任务。新任务默认由管理员全权审核，一次通过即可完成；可在任务详情的“审核方式”中选择“两级审核”，指派两位不同的已注册账号。审核人不能在本任务提交名单中，且仅获得本任务权限，无需修改账号角色。退回重交从当前流程的起点开始。

切换审核方式时，待审材料转入新流程起点；已通过、已退回、提交版本和历史记录保留。只更换审核人时保持当前阶段，配置变更有记录并使用版本校验。旧数据库启动时将待初审/待终审材料转为待管理员审核，不自动判定通过；原审核角色须获得任务指派后才可访问材料。

## 外部模型配置

按用户要求在本地业务完成后实现外部调用适配。仅在服务端配置环境变量。

- BANSHEN_AI_BASE_URL 为兼容 Chat Completions 的 HTTPS 服务根地址，例如 https://your-provider.example/v1。
- BANSHEN_AI_KEY 为模型服务密钥。
- BANSHEN_AI_MODEL 为模型名。

程序自动读取仓库根目录的 .env，已有环境变量优先。可参考 .env.example 配置；真实密钥文件被 Git 忽略。DeepSeek 的真实连通性已用虚构资料验证。支持现有表格字段值修改和统一 8–24 磅字号，其他格式指令通过建议说明交给人工处理。

### AI 审批依据与隔离

审批只读取当前登录用户、当前任务的已保存草稿、本任务模板和管理员汇总表中本人唯一一条映射记录。个人参考附件用于修改建议，不能替代管理员审批依据。字段与模板不符、数值不符或依据缺失时先在服务端拦截；不会让模型自行寻找文件或决定参考对象。

每次审批记录任务、用户、草稿修订、提交版本及模板、文件、要求、映射、本人参考数据的 SHA-256 指纹。模型仅接收一次请求的必要证据，无共享对话历史；返回的请求编号和依据编号必须匹配。模型拒绝理由必须逐字引用已发布要求，并引用本次证据编号。无法验证的要求或无效响应不会自动通过。

模型返回后，在提交事务内重新读取文件、任务与提交状态；期间发生变化返回 409，必须重新检查。旧结果不会展示为新版草稿的审批结果。通过时提交的正是被检查的字节内容，随后按管理员全权审核或已指派的两级审核继续。指纹保证依据和文件关联，不代表模型语义判断绝对正确。

## 团队与交付

组长负责约 65% 的代码工作，A 负责用户端约 17%，B 负责管理端约 18%。详见 [开发任务书](班审通开发任务书.md)、[接口与联调说明](docs/接口与联调.md) 和 [协作约定](AGENTS.md)。

按组长最新指示，开发与验证由 Codex 完成，Claude 辅助少量测试代码，DeepSeek 辅助边界检查，Qoder 负责提交环节。实际使用过程见 [开发记录](docs/开发记录.md)。Qoder Sites 公网部署和赛事作品帖仍待完成。

## 用户端和管理端

使用无构建依赖的 HTML/CSS/JavaScript，静态页面由 FastAPI 同源提供，接口鉴权与角色校验仍在服务端执行。用户上传的 .xlsx 会转换为任务 Word 模板后进入草稿与审核流程，.docx 会验证本人身份后保留原文件。

模板及汇总表支持“用户编号”字段，兼容历史“学号”字段。数据库与部分接口保留 student_id、studentId 和 student 角色代码，以兼容已有记录。创建新普通用户使用 --role user；界面统一显示为用户。

当前本地演示运行在 http://127.0.0.1:8001，使用隔离的 private-data/ui-demo 数据。演示账号为 admin、reviewer、final、001、002，密码统一为 Demo2026!，仅用于本机虚构资料演示。常规启动使用 8000 和自己创建的账号。
