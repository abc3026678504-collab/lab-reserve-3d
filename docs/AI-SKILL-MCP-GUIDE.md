# 实训答辩与 Skill / MCP 实践

## 从一个缺陷演示自定义 Skill

项目技能位于 [.agents/skills/lab-reserve-verifier/SKILL.md](../.agents/skills/lab-reserve-verifier/SKILL.md)。在支持项目 Skill 的客户端从仓库根目录打开项目，指定 `lab-reserve-verifier`。若当前客户端不能自动发现该目录，可以把该文件明确加入上下文，按其中的步骤执行。

**演示提示词**　“按 lab-reserve-verifier 验收管理员的组织搜索。只选一个不在姓名或用户名中的学院名，先核对权限和分页，再从登录页用鼠标复验，并记录实际命中条数。”

这条指令给出角色、输入和可观察的通过条件。此次按该流程在独立库测得“机械工程学院”只命中林晓舟，同时用 JUnit 验证角色和启停状态组合过滤。Skill 文件通过格式校验。原始用例及结果见[测试报告](TEST-REPORT.md)。

## 在 IDE 中复现一个 MCP 工具调用

本例使用官方 Filesystem MCP Server，固定验收版本 2.4.2。先在 PowerShell 安装到用户自己的工具目录，取得本机实际路径：

```powershell
$mcpHome = Join-Path $env:LOCALAPPDATA 'LabReserveMcp'
npm.cmd install --prefix $mcpHome --ignore-scripts @modelcontextprotocol/server-filesystem@2.4.2
(Get-Command node.exe).Source
Join-Path $mcpHome 'node_modules/@modelcontextprotocol/server-filesystem/dist/index.js'
(Resolve-Path docs).Path
```

在 Trae 的 MCP 服务设置中新增本地 stdio 服务。将下列三个示例路径替换为上面依次输出的值。Windows 路径可写成正斜杠。服务目录只指向本项目的 docs。该服务也提供写工具，本例只调用列目录和读文档。

```json
{
  "mcpServers": {
    "lab-docs": {
      "command": "C:/Program Files/nodejs/node.exe",
      "args": [
        "C:/Users/YOUR_NAME/AppData/Local/LabReserveMcp/node_modules/@modelcontextprotocol/server-filesystem/dist/index.js",
        "D:/projects/lab-reserve-3d/docs"
      ]
    }
  }
}
```

保存并启动服务。在支持工具的聊天中输入“用 lab-docs 列出授权目录，在结果中找出测试报告文件名”。工具清单应出现 `list_directory`，参数 `path` 填入上面第三个绝对路径。现场可进一步调用 `read_text_file`，核对报告中的测试数。

**实际调用记录**　使用本地 stdio 客户端发送 `initialize`、`notifications/initialized`、`tools/list`、`tools/call`。服务报告 `secure-filesystem-server 2.4.2`，协议协商为 `2025-06-18`，列出 16 项工具，`list_directory` 返回项目进度文件。另通过 Computer Use 工具在真实前端点击搜索和新增设备。前者可复现 MCP 握手和工具调用，后者提供真人界面的操作证据。Trae 客户端内的服务连接留待现场验证。[官方参考服务](https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem) · [MCP 协议](https://modelcontextprotocol.io/specification/2025-06-18)

## 答辩问答

| 老师可能问 | 用本项目回答 |
| --- | --- |
| LLM、Token、上下文窗口分别指什么？ | LLM 根据输入预测后续 token；token 是分词器使用的文本单元，一个汉字或英文单词可能对应多个单元。上下文窗口限制单次可处理的信息量，因此每轮只带相关接口、组件和测试结果。 |
| 系统提示和用户提示如何分工？ | 系统提示约束助手整体行为。用户提示给出当次目标，例如要求“学院字段可搜，并用鼠标验收”。仓库协作文件补充项目约定。实际执行时还要检查授权范围与运行结果。 |
| Tool、MCP、Agent 和 Skill 分别做什么？ | Tool 执行一个有参数和返回值的动作，例如列出目录。MCP 约定客户端如何发现和调用服务端工具。Agent 根据目标选择并连续执行动作。Skill 把可复用的验收步骤、条件与证据要求写成项目文件。 |
| 为什么使用 Vue、Spring Boot 2.7 和 JDK 8？ | 课堂指定 JDK 8，Spring Boot 2.7.18 与之兼容。Vue 负责页面和交互，Vite 代理同源请求，Spring 校验身份及业务状态，MyBatis-Plus 与 JDBC 读写 MySQL 8。页面按统一响应体解释业务结果。 |
| 两个人抢同一设备，或一个人同时约两台，如何处理？ | 创建预约先锁设备所属实验室的布局行，再锁申请人行。在同一事务内按日期、时段检查设备和申请人的有效预约，检查收纳、状态及课程封锁，再写入。多时段中途失败时整笔回滚。批准时重新校验。 |
| 选中三维设备怎样同步到详情？怎么释放资源？ | LabScene3D 拾取模型后发出带设备 ID 的 select 事件，页面按相同 ID 更新选中项和详情。卸载时取消动画帧、断开 ResizeObserver、释放控制器、模型资源及 renderer，WebGL 失效可切换平面图。 |
| 确认报修会如何影响已预约的学生？ | 工单由 OPEN 进入 IN_PROGRESS 时设备进入维护，受影响的有效预约依管理员策略取消或拒绝，保留原因与关联 ID。最后一张维修中工单修复后才恢复可用。 |
| 如何判断测试结果可信？ | 无页面入口的时钟、权限和冲突用脚本断言；操作层从登录页点到目标页面，刷新核对数据库写入后的展示。分别报告执行日期、输入、观察结果与未验证范围。 |

## 现场演示顺序

1. 打开项目根目录，选择“一键启动前后端”，按 F5 输入本机 MySQL 密码。先确认工作台能读取六间实验室。
2. 用学生账号在平面图选中一台器材，选未来可约时段并提交；换管理员审批。用独立的演示记录展示维修如何影响预约。签到窗口外可展示固定时钟的 JUnit 断言。
3. 在用户管理按学院搜索，再在台账说明已收纳设备可以保留“正常”运行状态。展示测试报告和一次 MCP 工具调用。
4. 提交前按课堂要求准备源码和一张打印的官方评分表。课堂平台提交、纸质打印及现场评分由答辩人完成。
