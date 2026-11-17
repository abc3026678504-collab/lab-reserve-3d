"""用户提交材料的统一入口。

用户可以上传自己填好的 Word，也可以上传只含本人一行的 Excel。两种输入最终
都归一成一份 docx，交给后续的比对、版本和审核流程。

约定：任何不合规的输入一律抛 ValueError，消息可直接给用户看。
"""

from pathlib import Path

from .documents import fill_template, read_fields, read_roster

# 扩展名 -> 处理方式。大小写不敏感，其余一律拒绝。
SUFFIXES = {".docx": "docx", ".xlsx": "xlsx"}

# 身份字段的候选名，模板里用哪个都可以。
IDENTITY_FIELDS = ("用户编号", "学号")


def _kind(filename):
    suffix = Path(str(filename or "").strip()).suffix.lower()
    kind = SUFFIXES.get(suffix)
    if kind is None:
        raise ValueError("只接受 .docx 或 .xlsx 文件")
    return kind


def _identity(fields):
    """从两列表格里取身份字段；缺字段或为空都视为无法确认本人。"""
    for name in IDENTITY_FIELDS:
        value = (fields.get(name) or "").strip()
        if value:
            return name, value
    raise ValueError("材料缺少用户编号或学号，无法确认是本人")


def _from_docx(data, user_id):
    fields = read_fields(data)
    name, value = _identity(fields)
    if value != str(user_id).strip():
        raise ValueError(f"材料上的{name}为 {value}，与当前账号不符，只能提交本人的材料")
    return data


def _from_xlsx(data, task, user_id):
    headers, roster, issues = read_roster(data)
    me = str(user_id).strip()
    # warning 是缺项提示，留到 fill_template 按映射判断；error 必须当场拦下。
    # 先报 error，重复学号这类问题说得比「行数不对」更具体。
    errors = [issue for issue in issues if issue.get("severity") != "warning"]
    if errors:
        detail = "；".join(
            f"第 {issue['row']} 行：" + "、".join(issue["errors"]) for issue in errors)
        raise ValueError(f"汇总表存在问题，请修正后重新上传：{detail}")
    mine = [row for row in roster if row.get("学号") == me]
    if not mine:
        raise ValueError("汇总表中没有本人的数据，请确认用户编号列填写正确")
    if len(roster) > 1:
        raise ValueError("只能提交本人的一行数据，请删除其他人的行后再上传")
    mapping = task.get("mapping") or {}
    if not mapping:
        raise ValueError("任务缺少字段映射，无法生成材料")
    # read_roster 会把身份列另存一份 学号 别名，映射到它同样合法。
    available = set(headers) | {"学号"}
    unknown = sorted({column for column in mapping.values() if column not in available})
    if unknown:
        raise ValueError("字段映射引用了汇总表中不存在的列：" + "、".join(unknown))
    values = {field: mine[0].get(column, "") for field, column in mapping.items()}
    return fill_template(task["template"], values)


def prepare_submission(data, filename, task, user_id):
    """把用户提交的 docx/xlsx 归一成一份 docx，返回文件字节。

    - .docx：按两列表格读出字段，身份字段（用户编号或学号）必须等于 user_id。
    - .xlsx：按汇总表读取，必须只含本人一行且无 error；再依 task['mapping']
      映射到模板占位符，用模板填充生成 docx。
    """
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise ValueError("没有收到文件内容")
    if not isinstance(task, dict) or not task.get("template"):
        raise ValueError("任务缺少模板，无法处理提交")
    kind = _kind(filename)
    if kind == "docx":
        return _from_docx(bytes(data), user_id)
    return _from_xlsx(bytes(data), task, user_id)
