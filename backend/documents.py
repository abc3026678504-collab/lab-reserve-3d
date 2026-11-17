import re
from decimal import Decimal, InvalidOperation
from io import BytesIO
from zipfile import ZipFile, BadZipFile
from lxml.etree import XMLSyntaxError

from docx import Document
from docx.text.run import Run
from openpyxl import load_workbook, Workbook

MAX_SIZE = 10 * 1024 * 1024


def validate_office(data):
    if len(data) > MAX_SIZE:
        raise ValueError("文件超过 10 MB")
    try:
        with ZipFile(BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > 50 * 1024 * 1024:
                raise ValueError("解压后文件过大")
    except BadZipFile as exc:
        raise ValueError("请上传有效的 docx 或 xlsx 文件") from exc


def open_document(data):
    validate_office(data)
    try:
        return Document(BytesIO(data))
    except (KeyError, ValueError, XMLSyntaxError) as exc:
        raise ValueError("无法读取 Word，请上传未加密的有效 docx") from exc


def read_roster(data):
    validate_office(data)
    try:
        workbook = load_workbook(BytesIO(data), data_only=False, read_only=True)
    except (KeyError, ValueError, XMLSyntaxError, OSError) as exc:
        raise ValueError("无法读取 Excel，请上传未加密的有效 xlsx") from exc
    try:
        sheet = workbook.active
        rows = sheet.iter_rows()
        headers = [str(cell.value or "").strip() for cell in next(rows, [])]
        if not ({"学号", "用户编号"} & set(headers)) or len(headers) != len(set(headers)) or "" in headers:
            raise ValueError("表头必须包含用户编号（兼容学号），且不得为空或重复")
        identity_column = "用户编号" if "用户编号" in headers else "学号"
        roster, issues, seen = [], [], set()
        for number, cells in enumerate(rows, 2):
            if all(cell.value is None for cell in cells):
                continue
            values = {key: str(cell.value).strip() if cell.value is not None else ""
                      for key, cell in zip(headers, cells)}
            student_id = values[identity_column]
            values["学号"] = student_id
            errors = []
            if not student_id:
                errors.append("缺少学号")
            if student_id in seen:
                errors.append("重复学号")
            if any(cell.data_type == "f" for cell in cells):
                errors.append("请将公式转换为值后上传")
            if student_id and cells[headers.index(identity_column)].data_type != "s":
                errors.append("学号必须使用文本单元格，以保留前导零")
            seen.add(student_id)
            if errors:
                issues.append({"row": number, "studentId": student_id, "errors": errors})
            missing = [key for key, value in values.items() if not value and key != "学号"]
            if missing:
                issues.append({"row": number, "studentId": student_id,
                               "errors": ["缺少字段 " + key for key in missing], "severity": "warning"})
            roster.append(values)
        if not roster:
            raise ValueError("汇总表没有学生数据")
        return headers, roster, issues
    finally:
        workbook.close()


def paragraphs(document):
    yield from document.paragraphs
    if hasattr(document, "sections"):
        for section in document.sections:
            for part in (section.header, section.footer, section.first_page_header,
                         section.first_page_footer, section.even_page_header, section.even_page_footer):
                yield from paragraphs(part)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from paragraphs(cell)


def template_fields(data):
    validate_office(data)
    document = open_document(data)
    fields = set()
    for paragraph in paragraphs(document):
        fields.update(re.findall(r"\{\{([^{}]+)\}\}", paragraph.text))
    if not fields:
        raise ValueError("模板需包含 {{学号}} 等占位符")
    return sorted(fields)


def fill_template(data, values):
    document = open_document(data)
    # Replace each span across runs while retaining surrounding run formatting.
    for paragraph in paragraphs(document):
        for match in reversed(list(re.finditer(r"\{\{([^{}]+)\}\}", paragraph.text))):
            field = match.group(1)
            if values.get(field) is None or str(values[field]).strip() == "":
                raise ValueError(f"缺少模板字段 {field}")
            start, end = match.span()
            offset = 0
            for run_element in paragraph._p.xpath(".//w:r"):
                run = Run(run_element, paragraph)
                original = run.text
                run_end = offset + len(original)
                if offset < end and run_end > start:
                    left = max(0, start - offset)
                    right = min(len(original), end - offset)
                    replacement = str(values[field]) if offset <= start < run_end else ""
                    run.text = original[:left] + replacement + original[right:]
                offset = run_end
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def read_fields(data):
    validate_office(data)
    document = open_document(data)
    found = {}
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            if len(cells) == 2 and cells[0]:
                if cells[0] in found and found[cells[0]] != cells[1]:
                    raise ValueError(f"文档字段重复且值不同：{cells[0]}")
                found[cells[0]] = cells[1]
    if not found:
        raise ValueError("首版支持两列表格，左列字段名，右列填写值")
    return found


def compare_fields(actual, expected):
    issues = []
    for field, expected_value in expected.items():
        actual_value = actual.get(field, "")
        same = actual_value == expected_value
        if field not in ("学号", "用户编号") and actual_value and expected_value:
            try:
                same = Decimal(actual_value) == Decimal(expected_value)
            except InvalidOperation:
                pass
        if not same:
            issues.append({"field": field, "actual": actual_value, "expected": expected_value,
                           "kind": "missing" if not actual_value else "mismatch"})
    return issues


def export_xlsx(rows):
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    for row in sheet:
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def apply_changes(data, changes, font_size=None):
    from docx.shared import Pt
    actual = read_fields(data)
    if any(field not in actual or field in ("学号", "用户编号") for field in changes):
        raise ValueError("修改字段不存在或试图修改学号")
    document = open_document(data)
    for table in document.tables:
        for row in table.rows:
            if len(row.cells) == 2 and row.cells[0].text.strip() in changes:
                cell = row.cells[1]
                replacement = changes[row.cells[0].text.strip()]
                paragraph = cell.paragraphs[0]
                if paragraph.runs:
                    paragraph.runs[0].text = replacement
                    for run in paragraph.runs[1:]:
                        run.text = ""
                else:
                    paragraph.add_run(replacement)
                for other in cell.paragraphs[1:]:
                    for run in other.runs:
                        run.text = ""
    if font_size is not None:
        for paragraph in paragraphs(document):
            for run in paragraph.runs:
                run.font.size = Pt(font_size)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def document_evidence(data):
    document = open_document(data)
    normal = document.styles["Normal"]
    result = []
    for paragraph in paragraphs(document):
        for element in paragraph._p.xpath(".//w:r"):
            run = Run(element, paragraph)
            if not run.text.strip():
                continue
            size = run.font.size or paragraph.style.font.size or normal.font.size
            name = run.font.name or paragraph.style.font.name or normal.font.name
            result.append({"text": run.text, "fontSize": size.pt if size else None,
                           "fontName": name})
    import hashlib
    from lxml import etree
    parts = []
    with ZipFile(BytesIO(data)) as package:
        for name in sorted(package.namelist()):
            if not name.startswith("word/"):
                continue
            content = package.read(name)
            if name.endswith(".xml"):
                root = etree.fromstring(content, parser=etree.XMLParser(resolve_entities=False, no_network=True))
                for node in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"):
                    node.text = ""
                content = etree.tostring(root, method="c14n")
            parts.append(name.encode() + b"\0" + content)
    signature = hashlib.sha256(b"\0".join(parts)).hexdigest()
    return {"runs": result, "formatSignature": signature,
            "formatNote": "null表示未解析属性；指纹仅辅助比较结构，不能替代明确排版要求的验证"}
