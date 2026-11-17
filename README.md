# 班审通

班级材料收集与分步审核后端，供成员 A 的学生端和成员 B 的管理端接入。

## 本地运行

使用 Python 3.11 或更新版本，在仓库根目录运行。

~~~powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python -m backend.manage examples
.venv/Scripts/python -m backend.manage user --username admin --role admin
.venv/Scripts/python -m backend.manage user --username first --role reviewer
.venv/Scripts/python -m backend.manage user --username last --role final_reviewer
.venv/Scripts/python -m backend.manage user --username 001 --role student
.venv/Scripts/python -m backend.manage user --username 002 --role student
.venv/Scripts/python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
~~~

创建账号时交互输入密码。默认数据存放在被 Git 忽略的 private-data 目录，可以用 BANSHEN_DATA_DIR 指定独立目录。示例文件生成于 private-data/examples，全部为虚构资料。

打开 http://127.0.0.1:8000/docs 可以浏览和试调接口，http://127.0.0.1:8000/openapi.json 提供机器可读的接口契约。登录获得 token 后，在请求头传 Authorization: Bearer <token>。

~~~powershell
.venv/Scripts/python -m pytest -q
~~~

## 已实现

- 角色登录、学生数据隔离、管理员任务归属检查。
- Word/Excel 预览、字段映射、发布、批量生成和逐人失败清单。
- 个人草稿、参考附件、规则预检、提交版本、初审、终审、退回和重交。
- 审核历史、旧版本下载、Excel 汇总导出。
- 可选的模型建议、修改确认和管理端 AI 检查，模型故障时保留规则检查和人工路径。

首版支持 .docx 两列表格，左侧为字段名，右侧为值。模板右侧使用 {{学号}}、{{姓名}} 等占位符。Excel 第一行是唯一且非空的列名，学号使用文本单元格。公式需要先转换为值。批量包内 results.json 记录学号和文件名的对应关系。

首版为单班级实例，reviewer 与 final_reviewer 可审核本实例的全部任务。admin 管理自己创建的任务。重新提交统一从初审开始。页面由 A、B 开发，目前通过业务接口验证流程。

## 外部模型配置

按用户要求在本地业务完成后实现外部调用适配。仅在服务端配置环境变量。

- BANSHEN_AI_BASE_URL 为兼容 Chat Completions 的 HTTPS 服务根地址，例如 https://your-provider.example/v1。
- BANSHEN_AI_KEY 为模型服务密钥。
- BANSHEN_AI_MODEL 为模型名。

程序直接读取环境变量，.env 文件不会自动加载。尚无真实服务配置，因此真实模型连通性和生成质量待验证。支持现有表格字段值修改和统一 8–24 磅字号，其他格式指令通过建议说明交给人工处理。

## 团队与交付

组长负责约 65% 的代码工作，A 负责学生端约 17%，B 负责管理端约 18%。详见 [开发任务书](班审通开发任务书.md)、[接口与联调说明](docs/接口与联调.md) 和 [协作约定](AGENTS.md)。

按组长最新指示，开发与验证由 Codex 完成，Claude 辅助少量测试代码，DeepSeek 辅助边界检查，Qoder 负责提交环节。实际使用过程见 [开发记录](docs/开发记录.md)。Qoder Sites 公网部署、前端完整流程和赛事作品帖仍待完成。
