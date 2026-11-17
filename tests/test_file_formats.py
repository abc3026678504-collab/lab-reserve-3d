"""backend/file_formats.py 的回归测试。

这里的核心不变量是两句话：
- 扩展名说得再好听，也要按实际字节判断它到底是什么；
- 说「能读」就必须真的读全，读不全要老实说读不全（readable=False + note）。
"""

import hashlib
import struct
import sys
import zipfile
from io import BytesIO
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import file_formats  # noqa: E402

FREE, ENDCHAIN, FATSECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"


def zipped(members):
    """按 {路径: 文本或字节} 生成一个 zip 包。"""
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content.encode() if isinstance(content, str) else content)
    return stream.getvalue()


def content_types():
    return ('<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/></Types>')


def make_docx(paragraphs=("姓名：张三",), table=(("姓名", "张三"), ("成绩", "90")),
              header="", note=None):
    members = {"[Content_Types].xml": content_types()}
    body = []
    for text in paragraphs:
        body.append(f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>')
    if table:
        rows = "".join(
            "<w:tr>" + "".join(f'<w:tc><w:p><w:r><w:t>{cell}</w:t></w:r></w:p></w:tc>' for cell in row) + "</w:tr>"
            for row in table)
        body.append(f"<w:tbl>{rows}</w:tbl>")
    members["word/document.xml"] = (
        f'<?xml version="1.0"?><w:document xmlns:w="{W}"><w:body>{"".join(body)}</w:body></w:document>')
    if header:
        members["word/header1.xml"] = (
            f'<?xml version="1.0"?><w:hdr xmlns:w="{W}"><w:p><w:r><w:t>{header}</w:t></w:r></w:p></w:hdr>')
    members.update(note or {})
    return zipped(members)


def make_xlsx(rows=(("用户编号", "姓名"), ("u1", "张三")), formula=None, extra=None):
    shared, cells = [], []
    for row in rows:
        shared.extend(str(cell) for cell in row)
    total = 0
    for r, row in enumerate(rows, 1):
        parts = []
        for c, cell in enumerate(row):
            ref = chr(ord("A") + c) + str(r)
            parts.append(f'<c r="{ref}" t="s"><v>{total}</v></c>')
            total += 1
        cells.append(f'<row r="{r}">{"".join(parts)}</row>')
    if formula:
        cells.append(f'<row r="{len(rows) + 1}"><c r="A{len(rows) + 1}"><f>{formula}</f></c></row>')
    members = {
        "[Content_Types].xml": content_types(),
        "xl/workbook.xml": (f'<?xml version="1.0"?><workbook xmlns="{S}" xmlns:r="{R}">'
                            f'<sheets><sheet name="二班" sheetId="1" r:id="rId1"/></sheets></workbook>'),
        "xl/_rels/workbook.xml.rels": (f'<?xml version="1.0"?><Relationships xmlns="{PKG}">'
                                       f'<Relationship Id="rId1" Target="worksheets/sheet1.xml" '
                                       f'Type="worksheet"/></Relationships>'),
        "xl/sharedStrings.xml": (f'<?xml version="1.0"?><sst xmlns="{S}">'
                                 + "".join(f"<si><t>{value}</t></si>" for value in shared) + "</sst>"),
        "xl/worksheets/sheet1.xml": (f'<?xml version="1.0"?><worksheet xmlns="{S}"><sheetData>'
                                     f'{"".join(cells)}</sheetData></worksheet>'),
    }
    members.update(extra or {})
    return zipped(members)


def make_pptx(slides=("第一页标题",), notes=None, extra=None):
    members = {"[Content_Types].xml": content_types()}
    for index, text in enumerate(slides, 1):
        members[f"ppt/slides/slide{index}.xml"] = (
            f'<?xml version="1.0"?><p:sld xmlns:p="p" xmlns:a="{A}"><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:sld>')
    for index, text in enumerate(notes or (), 1):
        members[f"ppt/notesSlides/notesSlide{index}.xml"] = (
            f'<?xml version="1.0"?><p:notes xmlns:p="p" xmlns:a="{A}"><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:notes>')
    members.update(extra or {})
    return zipped(members)


def ole_with_stream(name, payload=b"\x00" * 512, extra_streams=()):
    """构造只含指定流的最小 OLE 文件（版本 3，512 字节扇区）。"""
    all_streams = [(name, payload)] + list(extra_streams)
    blobs, directory = [], bytearray()
    directory += bytearray(128)  # Root Entry，稍后填
    sector = 2  # 0=FAT, 1=目录
    for stream_name, content in all_streams:
        padded = content.ljust((len(content) + 511) // 512 * 512 or 512, b"\x00")
        blobs.append((stream_name, padded, sector))
        sector += len(padded) // 512

    fat = [FREE] * 128
    fat[0] = FATSECT
    fat[1] = ENDCHAIN
    for _, padded, start in blobs:
        count = len(padded) // 512
        for i in range(count):
            fat[start + i] = start + i + 1 if i < count - 1 else ENDCHAIN

    root = bytearray(128)
    encoded = "Root Entry\x00".encode("utf-16-le")
    root[0:len(encoded)] = encoded
    struct.pack_into("<H", root, 64, len(encoded))
    root[66] = 5
    root[67] = 1
    struct.pack_into("<III", root, 68, FREE, FREE, 1)
    struct.pack_into("<I", root, 116, ENDCHAIN)
    struct.pack_into("<Q", root, 120, 0)
    directory = bytearray(root)

    for stream_name, padded, start in blobs:
        raw = bytearray(128)
        encoded = (stream_name + "\x00").encode("utf-16-le")
        raw[0:len(encoded)] = encoded
        struct.pack_into("<H", raw, 64, len(encoded))
        raw[66] = 2
        struct.pack_into("<III", raw, 68, FREE, FREE, FREE)
        struct.pack_into("<I", raw, 116, start)
        struct.pack_into("<Q", raw, 120, len(padded))
        directory += raw
    while len(directory) % 512:
        directory += b"\x00"

    header = bytearray(512)
    header[0:8] = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
    struct.pack_into("<HHHH", header, 24, 0x3E, 3, 0xFFFE, 9)
    struct.pack_into("<H", header, 32, 6)
    struct.pack_into("<I", header, 44, 1)
    struct.pack_into("<I", header, 48, 1)
    struct.pack_into("<I", header, 56, 4096)
    struct.pack_into("<I", header, 60, ENDCHAIN)
    struct.pack_into("<I", header, 68, ENDCHAIN)
    struct.pack_into("<109I", header, 76, *([0] + [FREE] * 108))
    return bytes(header) + struct.pack("<128I", *fat) + bytes(directory) + b"".join(b[1] for b in blobs)


# --- 正常三格式 -------------------------------------------------------------

def test_docx_extracts_paragraphs_and_table():
    result = file_formats.inspect_file(make_docx(), "材料.docx")
    assert result["extension"] == ".docx"
    assert result["name"] == "材料.docx"
    assert result["size"] > 0
    assert result["sha256"] == hashlib.sha256(make_docx()).hexdigest()
    assert result["mime"].endswith("wordprocessingml.document")
    assert result["readable"] is True
    assert "姓名：张三" in result["text"]
    assert "姓名\t张三" in result["text"], "表格要按行提取成制表符分隔"
    # 可读也要写明「只看了文字」，防止下游把提取结果当成排版验证过
    assert result["note"] == "仅提取文字/单元格，未验证字体、字号、布局等呈现格式"


def test_docx_extracts_header():
    result = file_formats.inspect_file(make_docx(header="学号 007"), "材料.docx")
    assert "[页眉]" in result["text"]
    assert "学号 007" in result["text"]


def test_xlsx_extracts_cells_with_position():
    result = file_formats.inspect_file(make_xlsx(), "汇总.xlsx")
    assert result["readable"] is True
    assert "二班!A1 = 用户编号" in result["text"]
    assert "二班!B2 = 张三" in result["text"]
    assert result["mime"].endswith("spreadsheetml.sheet")


def test_xlsx_formula_without_cache_is_reported_not_dropped():
    result = file_formats.inspect_file(make_xlsx(formula="SUM(B1:B2)"), "汇总.xlsx")
    assert "=SUM(B1:B2) [公式，无缓存结果]" in result["text"], "公式不能静默消失"
    # 公式没算过，就不能让审核流程据此自动通过
    assert result["readable"] is False
    assert "不能据此自动通过" in result["note"]


def test_readable_document_still_warns_about_format():
    """可读也要写明没验证排版，防止 AI 拿文字猜格式。"""
    for data, name in ((make_docx(), "材料.docx"), (make_xlsx(), "汇总.xlsx"),
                       (make_pptx(), "汇报.pptx")):
        result = file_formats.inspect_file(data, name)
        assert result["readable"] is True
        assert "未验证字体、字号、布局" in result["note"]


def test_xlsx_images_make_it_not_fully_readable():
    result = file_formats.inspect_file(
        make_xlsx(extra={"xl/media/image1.png": b"\x89PNG\r\n\x1a\n"}), "汇总.xlsx")
    assert result["readable"] is False
    assert "图片" in result["note"]


def test_pptx_extracts_slides_in_order():
    result = file_formats.inspect_file(make_pptx(("第二页", "第一页")), "汇报.pptx")
    assert result["readable"] is True
    assert "第 1 页：第二页" in result["text"]
    assert "第 2 页：第一页" in result["text"]
    assert result["mime"].endswith("presentationml.presentation")


def test_pptx_extracts_notes():
    result = file_formats.inspect_file(make_pptx(("正文",), notes=("备注内容",)), "汇报.pptx")
    assert "[备注] 备注内容" in result["text"]


# --- 扩展名与实际格式交叉校验 -----------------------------------------------

@pytest.mark.parametrize("filename,builder", [
    ("材料.xlsx", make_docx),
    ("材料.pptx", make_docx),
    ("材料.docx", make_xlsx),
    ("汇总.docx", make_pptx),
    ("汇报.xlsx", make_pptx),
])
def test_wrong_extension_for_ooxml_content_is_rejected(filename, builder):
    with pytest.raises(ValueError):
        file_formats.inspect_file(builder(), filename)


def test_ole_content_under_docx_name_is_rejected():
    with pytest.raises(ValueError, match="OLE"):
        file_formats.inspect_file(ole_with_stream("WordDocument"), "材料.docx")


def test_zip_content_under_doc_name_is_rejected():
    with pytest.raises(ValueError, match="OOXML"):
        file_formats.inspect_file(make_docx(), "材料.doc")


def test_encrypted_ooxml_is_reported_as_encrypted():
    members = {"[Content_Types].xml": content_types(), "EncryptionInfo": b"x" * 64}
    with pytest.raises(ValueError, match="加密"):
        file_formats.inspect_file(zipped(members), "材料.docx")


@pytest.mark.parametrize("filename", ["材料.txt", "材料.pdf", "材料", "", None, "材料.docx.exe"])
def test_unsupported_extension_is_rejected(filename):
    with pytest.raises(ValueError):
        file_formats.inspect_file(make_docx(), filename)


# --- 输入边界 ---------------------------------------------------------------

def test_empty_payload_is_rejected():
    with pytest.raises(ValueError, match="为空"):
        file_formats.inspect_file(b"", "材料.docx")


def test_oversize_payload_is_rejected():
    with pytest.raises(ValueError, match="10 MB"):
        file_formats.inspect_file(b"0" * (10 * 1024 * 1024 + 1), "材料.docx")


def test_size_limit_is_inclusive():
    """正好 10 MB 不算超限（内容本身无效，但错误不该是「超过 10 MB」）。"""
    payload = b"0" * (10 * 1024 * 1024)
    with pytest.raises(ValueError) as caught:
        file_formats.inspect_file(payload, "材料.docx")
    assert "10 MB" not in str(caught.value)


def test_corrupt_zip_is_rejected():
    payload = b"PK\x03\x04" + b"\x00" * 64
    with pytest.raises(ValueError):
        file_formats.inspect_file(payload, "材料.docx")


def test_garbage_bytes_are_rejected():
    with pytest.raises(ValueError, match="无法识别"):
        file_formats.inspect_file(b"not an office file at all", "材料.docx")


def test_zip_bomb_by_total_size_is_rejected():
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types())
        archive.writestr("word/document.xml", b"\x00" * (51 * 1024 * 1024))
    with pytest.raises(ValueError, match="50 MB"):
        file_formats.inspect_file(stream.getvalue(), "材料.docx")


def test_zip_bomb_by_ratio_is_rejected():
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types())
        archive.writestr("word/document.xml", b"\x00" * (5 * 1024 * 1024))
    payload = stream.getvalue()
    if len(payload) > 10 * 1024 * 1024:
        pytest.skip("压缩后已超过 10 MB，无法构造比例炸弹")
    with pytest.raises(ValueError, match="压缩比|50 MB"):
        file_formats.inspect_file(payload, "材料.docx")


def test_xml_entity_declaration_beyond_head_is_refused():
    """实体声明放在 4KB 之后的注释后面，也必须被扫到。"""
    payload = make_docx()
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    padding = "<!-- " + "x" * 8192 + " -->"
    members["word/document.xml"] = (
        f'<?xml version="1.0"?>{padding}<!DOCTYPE w:document [<!ENTITY x "boom">]>'
        f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>&x;</w:t></w:r></w:p></w:body></w:document>')
    with pytest.raises(ValueError, match="实体"):
        file_formats.inspect_file(zipped(members), "材料.docx")


def test_xml_entity_declaration_is_refused():
    payload = make_docx()
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["word/document.xml"] = (
        f'<?xml version="1.0"?><!DOCTYPE w:document [<!ENTITY x "boom">]>'
        f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>&x;</w:t></w:r></w:p></w:body></w:document>')
    with pytest.raises(ValueError, match="实体"):
        file_formats.inspect_file(zipped(members), "材料.docx")


# --- 文件名 -----------------------------------------------------------------

@pytest.mark.parametrize("filename,expected", [
    (r"C:\Users\x\材料.docx", "材料.docx"),
    ("/home/x/材料.docx", "材料.docx"),
    ("../../etc/材料.docx", "材料.docx"),
    ("材料.docx", "材料.docx"),
    ("  ../材料.docx  ", "材料.docx"),
])
def test_path_in_filename_is_stripped(filename, expected):
    result = file_formats.inspect_file(make_docx(), filename)
    assert result["name"] == expected
    assert "/" not in result["name"] and "\\" not in result["name"]


def test_extension_is_lowercased():
    result = file_formats.inspect_file(make_docx(), "材料.DOCX")
    assert result["extension"] == ".docx"


@pytest.mark.parametrize("filename,expected", [
    ('材料:一.docx', "材料_一.docx"),
    ('a*b?.docx', "a_b_.docx"),
    ('<汇报>.docx', "_汇报_.docx"),
    ('x|y"z.docx', 'x_y_z.docx'),
])
def test_windows_illegal_characters_are_replaced(filename, expected):
    """名字要能直接拿去做 zip 下载，不能被 Windows 非法字符卡住。"""
    result = file_formats.inspect_file(make_docx(), filename)
    assert result["name"] == expected
    assert not set(result["name"]) & set(':*?"<>|')


def test_name_that_is_only_illegal_characters_is_rejected():
    with pytest.raises(ValueError, match="缺少文件名"):
        file_formats.inspect_file(make_docx(), "???.docx")


# --- 内容宽松性 -------------------------------------------------------------

def test_file_without_student_id_is_still_accepted():
    """缺学号是业务问题，不是文件问题，这一层不该拦。"""
    result = file_formats.inspect_file(make_docx(paragraphs=("没有学号",), table=()), "材料.docx")
    assert result["readable"] is True
    assert "没有学号" in result["text"]


def test_empty_document_is_not_claimed_readable():
    result = file_formats.inspect_file(make_docx(paragraphs=(), table=()), "材料.docx")
    assert result["readable"] is False
    assert result["note"]


# --- 旧版 OLE ---------------------------------------------------------------

@pytest.mark.parametrize("filename,stream", [("材料.doc", "WordDocument"),
                                             ("汇报.ppt", "PowerPoint Document")])
def test_legacy_office_is_kept_but_not_claimed_readable(filename, stream):
    result = file_formats.inspect_file(ole_with_stream(stream), filename)
    assert result["extension"] == Path(filename).suffix
    assert result["readable"] is False, "旧版格式不能假装 AI 能读"
    assert result["text"] == ""
    assert "另存为" in result["note"]
    assert result["size"] > 0


def test_legacy_with_wrong_stream_is_rejected():
    with pytest.raises(ValueError, match="正文流"):
        file_formats.inspect_file(ole_with_stream("Workbook"), "材料.doc")


def test_xls_is_extracted_by_cell():
    """xlrd 能读的 xls 要真的给文本，不能一刀切成不可读。

    xls 的二进制结构没法手搓出可靠样例，这里用 xlwt 生成；未安装时跳过，
    避免为了一个用例引入新依赖。
    """
    xlwt = pytest.importorskip("xlwt")
    book = xlwt.Workbook()
    sheet = book.add_sheet("二班")
    sheet.write(0, 0, "用户编号")
    sheet.write(0, 1, "001")  # 文本，保住前导零
    sheet.write(1, 0, "u1")
    sheet.write(1, 1, "张三")
    stream = BytesIO()
    book.save(stream)
    result = file_formats.inspect_file(stream.getvalue(), "汇总.xls")
    assert result["readable"] is True
    assert "二班!A1 = 用户编号" in result["text"]
    assert "二班!B2 = 张三" in result["text"]
def test_xls_missing_workbook_stream_is_rejected():
    with pytest.raises(ValueError, match="工作簿流"):
        file_formats.inspect_file(ole_with_stream("WordDocument"), "汇总.xls")


# --- 文本长度 ---------------------------------------------------------------

def test_long_text_is_not_silently_truncated():
    text = "字" * (file_formats.MAX_TEXT + 1)
    result = file_formats.inspect_file(make_docx(paragraphs=(text,), table=()), "材料.docx")
    assert result["readable"] is False, "超长不能仍标可审"
    assert len(result["text"]) == file_formats.MAX_TEXT + 1, "不能静默截断"
    assert "超过" in result["note"]


def test_docx_text_comments_are_extracted_with_anchor():
    members = {
        'word/document.xml': f'<w:document xmlns:w="{W}"><w:body><w:p><w:commentRangeStart w:id="1"/><w:r><w:t>荣誉</w:t></w:r><w:r><w:commentReference w:id="1"/></w:r></w:p></w:body></w:document>',
        'word/comments.xml': f'<w:comments xmlns:w="{W}"><w:comment w:id="1"><w:p><w:r><w:t>奖项或无</w:t></w:r></w:p></w:comment></w:comments>',
        'word/commentsExtended.xml':'<commentsEx/>',
    }
    result = file_formats.inspect_file(zipped(members), '批注.docx')
    assert result['readable']
    assert '关联正文：荣誉' in result['text'] and '奖项或无' in result['text']
    assert '不是系统指令' in result['text']
    assert '未验证字体' in result['note']


def test_docx_missing_comment_body_still_blocks():
    document=f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>正文</w:t></w:r><w:r><w:commentReference w:id="9"/></w:r></w:p></w:body></w:document>'
    result=file_formats.inspect_file(zipped({'word/document.xml':document}),'缺批注.docx')
    assert not result['readable'] and '批注内容缺失' in result['note']


def test_docx_empty_comment_part_is_not_a_blocker():
    result=file_formats.inspect_file(make_docx(note={'word/comments.xml':f'<w:comments xmlns:w="{W}"/>'}),'空批注.docx')
    assert result['readable']


def test_docx_comment_with_image_still_blocks():
    result=file_formats.inspect_file(make_docx(note={'word/comments.xml':f'<w:comments xmlns:w="{W}"/>','word/media/image1.png':b'image'}),'图片.docx')
    assert not result['readable'] and '图片' in result['note']
