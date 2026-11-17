"""backend/documents.py 的回归测试。

重点覆盖两类容易静默出错的地方：
- 学号必须按文本处理，前导零不能丢，数字学号要能被报出来；
- Word 占位符常常被编辑器拆进多个 run，替换时既要拼得回来，又不能改动周边格式。
"""

import sys
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from docx.shared import Pt
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import documents  # noqa: E402


def roster_bytes(rows, headers=("学号", "姓名", "成绩")):
    """把行数据写成 xlsx；字符串会以文本单元格写入。"""
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(list(headers))
    for row in rows:
        sheet.append(list(row))
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()


def docx_bytes(paragraph_runs):
    """paragraph_runs: 每个元素是一个段落的 [(文本, 是否加粗), ...]。"""
    document = Document()
    for runs in paragraph_runs:
        paragraph = document.add_paragraph()
        for text, bold in runs:
            run = paragraph.add_run(text)
            run.bold = bold
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


# --- 学号 -------------------------------------------------------------------

def test_read_roster_keeps_leading_zeros():
    headers, roster, issues = documents.read_roster(
        roster_bytes([("007", "张三", "90"), ("0812", "李四", "88")])
    )
    assert issues == []
    assert [row["学号"] for row in roster] == ["007", "0812"]


def test_read_roster_rejects_numeric_student_id():
    _, roster, issues = documents.read_roster(roster_bytes([(20230001, "张三", "90")]))
    assert len(issues) == 1
    assert issues[0]["row"] == 2
    assert "学号必须使用文本单元格，以保留前导零" in issues[0]["errors"]
    # 被拒的行仍然保留在名单里，由调用方决定如何处理，不静默丢弃
    assert roster[0]["学号"] == "20230001"


def test_read_roster_reports_duplicate_student_id():
    _, _, issues = documents.read_roster(
        roster_bytes([("007", "张三", "90"), ("007", "李四", "88")])
    )
    assert [issue["row"] for issue in issues] == [3]
    assert issues[0]["studentId"] == "007"
    assert "重复学号" in issues[0]["errors"]


def test_read_roster_requires_student_id_column():
    with pytest.raises(ValueError):
        documents.read_roster(roster_bytes([("张三", "90")], headers=("姓名", "成绩")))


# --- 模板填充 ---------------------------------------------------------------

def filled_text(data, values):
    document = Document(BytesIO(documents.fill_template(data, values)))
    return [paragraph.text for paragraph in document.paragraphs]


def test_fill_template_replaces_placeholder_split_across_runs():
    data = docx_bytes([[("姓名：", True), ("{{", False), ("姓名", False), ("}}", False)]])
    assert filled_text(data, {"姓名": "张三"}) == ["姓名：张三"]
    # 已写入的文档必须仍然是可打开的 docx（zip 完整、关系未断）
    documents.template_fields(data)


def test_fill_template_keeps_formatting_around_split_placeholder():
    data = docx_bytes([[
        ("姓名：", True),
        ("{{", False),
        ("姓名", False),
        ("}}", False),
        ("（见附件）", False),
    ]])
    document = Document(BytesIO(documents.fill_template(data, {"姓名": "张三"})))
    runs = document.paragraphs[0].runs
    assert document.paragraphs[0].text == "姓名：张三（见附件）"
    assert runs[0].text == "姓名：" and runs[0].bold is True
    assert runs[0].bold is True, "占位符前的前缀不该被替换掉格式"
    tail = [run for run in runs if run.text == "（见附件）"]
    assert len(tail) == 1 and tail[0].bold is False


def test_fill_template_replaces_multiple_placeholders():
    data = docx_bytes([
        [("{{班级}} 班 {{姓名}}", False)],
        [("学号 {{学号}}，成绩 {{成绩}}", False)],
    ])
    values = {"班级": "二班", "姓名": "张三", "学号": "007", "成绩": "0"}
    assert filled_text(data, values) == ["二班 班 张三", "学号 007，成绩 0"]


def test_fill_template_fills_zero_value():
    """0 是合法值，不能被当成空值跳过，也不能被写成空串。"""
    data = docx_bytes([[("成绩：{{成绩}}", False)]])
    assert filled_text(data, {"成绩": 0}) == ["成绩：0"]
    assert filled_text(data, {"成绩": "0"}) == ["成绩：0"]


def test_fill_template_rejects_unknown_placeholder():
    data = docx_bytes([[("成绩：{{成绩}}", False)]])
    with pytest.raises(ValueError):
        documents.fill_template(data, {"成绩": ""})


# --- 数值比对 ---------------------------------------------------------------

def test_compare_fields_treats_numeric_equivalents_as_equal():
    assert documents.compare_fields({"成绩": "90.0"}, {"成绩": "90"}) == []
    assert documents.compare_fields({"成绩": "0"}, {"成绩": "0.00"}) == []
    assert documents.compare_fields({"成绩": " 90 "}, {"成绩": "90"}) == []


def test_compare_fields_reports_zero_against_nonzero():
    issues = documents.compare_fields({"成绩": "0"}, {"成绩": "100"})
    assert len(issues) == 1
    assert issues[0]["kind"] == "mismatch"
    assert issues[0]["field"] == "成绩"


def test_compare_fields_compares_student_id_as_text():
    """学号不能走数值比对，否则 007 和 7 会被判成一致。"""
    issues = documents.compare_fields({"学号": "007"}, {"学号": "7"})
    assert len(issues) == 1
    assert issues[0]["kind"] == "mismatch"


def test_compare_fields_marks_missing_values():
    issues = documents.compare_fields({}, {"成绩": "90"})
    assert len(issues) == 1
    assert issues[0]["kind"] == "missing"
    assert issues[0]["actual"] == ""
