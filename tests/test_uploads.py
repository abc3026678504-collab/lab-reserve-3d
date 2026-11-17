"""backend/uploads.py 的回归测试。

这里守的是「谁的材料能进系统」这条线：身份不符、混进别人的行、后缀不对，
都必须在归一成 docx 之前被拦下，而不是带着别人的数据流进审核流程。
"""

import sys
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import uploads  # noqa: E402


def template_bytes(fields=("姓名", "成绩")):
    """两列表格模板：左列字段名，右列 {{占位符}}。"""
    document = Document()
    table = document.add_table(rows=len(fields), cols=2)
    for index, field in enumerate(fields):
        table.rows[index].cells[0].text = field
        table.rows[index].cells[1].text = "{{" + field + "}}"
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def task_for(fields=("姓名", "成绩"), identity_header="用户编号"):
    return {
        "template": template_bytes(fields),
        "mapping": {field: field for field in fields},
        "identityHeader": identity_header,
    }


def filled_docx(rows, identity_header="用户编号"):
    """学生交上来的 docx：一张两列表，含身份字段。"""
    document = Document()
    table = document.add_table(rows=len(rows), cols=2)
    for index, (key, value) in enumerate(rows):
        table.rows[index].cells[0].text = key
        table.rows[index].cells[1].text = value
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def filled_xlsx(rows, headers=("用户编号", "姓名", "成绩")):
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def text_of(data):
    document = Document(BytesIO(data))
    return "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)


# --- 后缀 -------------------------------------------------------------------

@pytest.mark.parametrize("filename", ["submission.txt", "submission.doc", "submission.pdf",
                                      "submission", "", None, "submission.xlsx.exe"])
def test_rejects_illegal_suffix(filename):
    with pytest.raises(ValueError, match="只接受 .docx 或 .xlsx"):
        uploads.prepare_submission(b"whatever", filename, task_for(), "u1")


@pytest.mark.parametrize("filename", ["a.docx", "a.DOCX", "a.Xlsx"])
def test_accepts_supported_suffix_case_insensitively(filename):
    suffix = Path(filename).suffix.lower()
    assert uploads._kind(filename) == suffix[1:]


def test_rejects_empty_payload():
    with pytest.raises(ValueError):
        uploads.prepare_submission(b"", "a.docx", task_for(), "u1")


def test_rejects_task_without_template():
    with pytest.raises(ValueError, match="任务缺少模板"):
        uploads.prepare_submission(filled_xlsx([("u1", "张三", "90")]), "a.xlsx", {}, "u1")


# --- docx 分支 --------------------------------------------------------------

def test_docx_of_self_passes_through():
    data = filled_docx([("用户编号", "u1"), ("姓名", "张三"), ("成绩", "90")])
    assert uploads.prepare_submission(data, "mine.docx", task_for(), "u1") == data


def test_docx_with_student_id_field_of_self_passes():
    """模板用 学号 作为身份字段时同样认本人。"""
    data = filled_docx([("学号", "20230001"), ("姓名", "张三"), ("成绩", "90")])
    assert uploads.prepare_submission(data, "mine.docx", task_for(), "20230001") == data


@pytest.mark.parametrize("field", ["用户编号", "学号"])
def test_docx_of_someone_else_is_rejected(field):
    data = filled_docx([(field, "u2"), ("姓名", "李四"), ("成绩", "80")])
    with pytest.raises(ValueError, match="与当前账号不符"):
        uploads.prepare_submission(data, "other.docx", task_for(), "u1")


def test_docx_without_identity_field_is_rejected():
    data = filled_docx([("姓名", "张三"), ("成绩", "90")])
    with pytest.raises(ValueError, match="无法确认是本人"):
        uploads.prepare_submission(data, "anon.docx", task_for(), "u1")


def test_docx_with_blank_identity_value_is_rejected():
    data = filled_docx([("用户编号", "   "), ("姓名", "张三"), ("成绩", "90")])
    with pytest.raises(ValueError, match="无法确认是本人"):
        uploads.prepare_submission(data, "blank.docx", task_for(), "u1")


def test_docx_identity_whitespace_is_trimmed():
    data = filled_docx([("用户编号", " u1 "), ("姓名", "张三"), ("成绩", "90")])
    assert uploads.prepare_submission(data, "mine.docx", task_for(), "u1") == data


# --- xlsx 分支 --------------------------------------------------------------

def test_xlsx_becomes_filled_docx():
    data = filled_xlsx([("u1", "张三", "90")])
    output = uploads.prepare_submission(data, "mine.xlsx", task_for(), "u1")
    assert output[:2] == b"PK", "产出应当是 zip 封装的 docx"
    assert text_of(output) == "姓名\n张三\n成绩\n90"


def test_xlsx_with_user_id_header_keeps_identity_alias():
    """read_roster 会把 用户编号 另存成 学号 别名，映射到 学号 占位符也要能填。"""
    task = task_for(fields=("学号", "姓名"), identity_header="user_id")
    data = filled_xlsx([("u1", "张三")], headers=("用户编号", "姓名"))
    output = uploads.prepare_submission(data, "mine.xlsx", task, "u1")
    assert "u1" in text_of(output)


def test_xlsx_of_another_person_is_rejected():
    data = filled_xlsx([("u2", "李四", "80")])
    with pytest.raises(ValueError, match="没有本人的数据"):
        uploads.prepare_submission(data, "other.xlsx", task_for(), "u1")


def test_xlsx_with_my_row_plus_someone_else_is_rejected():
    """只允许本人一行，避免把别人的数据一起带进生成。"""
    data = filled_xlsx([("u1", "张三", "90"), ("u2", "李四", "80")])
    with pytest.raises(ValueError, match="只能提交本人的一行"):
        uploads.prepare_submission(data, "both.xlsx", task_for(), "u1")


def test_xlsx_with_duplicate_identity_is_rejected():
    data = filled_xlsx([("u1", "张三", "90"), ("u1", "张三", "90")])
    with pytest.raises(ValueError, match="重复学号"):
        uploads.prepare_submission(data, "dup.xlsx", task_for(), "u1")


def test_xlsx_with_numeric_identity_is_rejected():
    """数字单元格会把前导零吃掉，身份就对不上了，必须在入口拦下。"""
    data = filled_xlsx([(20230001, "张三", "90")])
    with pytest.raises(ValueError, match="文本单元格"):
        uploads.prepare_submission(data, "num.xlsx", task_for(), "20230001")


def test_xlsx_warning_on_unmapped_column_does_not_block():
    """缺项只是 warning：缺的列没被映射到模板时，不该拦下这次提交。"""
    task = task_for(fields=("姓名",))
    data = filled_xlsx([("u1", "张三", "")], headers=("用户编号", "姓名", "备注"))
    output = uploads.prepare_submission(data, "sparse.xlsx", task, "u1")
    assert output[:2] == b"PK"
    assert "张三" in text_of(output)


def test_xlsx_missing_template_field_raises_from_fill_template():
    """缺的是模板真要用的字段，就由 fill_template 报错，消息要点出字段名。"""
    data = filled_xlsx([("u1", "")], headers=("用户编号", "姓名"))
    with pytest.raises(ValueError, match="缺少模板字段 姓名"):
        uploads.prepare_submission(data, "sparse.xlsx", task_for(fields=("姓名",)), "u1")


def test_xlsx_mapping_to_missing_column_is_rejected():
    task = task_for(fields=("姓名",))
    task["mapping"] = {"姓名": "不存在的列"}
    data = filled_xlsx([("u1", "张三", "90")])
    with pytest.raises(ValueError, match="不存在的列"):
        uploads.prepare_submission(data, "mine.xlsx", task, "u1")


def test_xlsx_without_mapping_is_rejected():
    task = task_for()
    task["mapping"] = {}
    data = filled_xlsx([("u1", "张三", "90")])
    with pytest.raises(ValueError, match="缺少字段映射"):
        uploads.prepare_submission(data, "mine.xlsx", task, "u1")


# --- 交叉 -------------------------------------------------------------------

def test_xlsx_bytes_under_docx_name_is_rejected():
    """扩展名决定分支，内容不对时给的是可读错误，不是 traceback。"""
    data = filled_xlsx([("u1", "张三", "90")])
    with pytest.raises(ValueError):
        uploads.prepare_submission(data, "mine.docx", task_for(), "u1")


def test_docx_bytes_under_xlsx_name_is_rejected():
    data = filled_docx([("用户编号", "u1"), ("姓名", "张三")])
    with pytest.raises(ValueError):
        uploads.prepare_submission(data, "mine.xlsx", task_for(), "u1")


def test_non_zip_payload_is_rejected():
    with pytest.raises(ValueError, match="有效的 docx 或 xlsx"):
        uploads.prepare_submission(b"not a zip at all", "mine.docx", task_for(), "u1")
