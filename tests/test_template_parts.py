from io import BytesIO
from docx import Document
from docx.oxml import OxmlElement
from backend.documents import fill_template, template_fields, document_evidence


def test_header_and_hyperlink_placeholders():
    document = Document()
    document.sections[0].header.paragraphs[0].text = "学号 {{学号}}"
    paragraph = document.add_paragraph()
    hyperlink = OxmlElement("w:hyperlink")
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = "{{姓名}}"
    run.append(text)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)
    stream = BytesIO()
    document.save(stream)
    assert template_fields(stream.getvalue()) == ["姓名", "学号"]
    result = Document(BytesIO(fill_template(stream.getvalue(), {"学号": "001", "姓名": "示例"})))
    assert result.sections[0].header.paragraphs[0].text == "学号 001"
    assert result.paragraphs[0].text == "示例"
    evidence = document_evidence(stream.getvalue())
    assert any(run["text"] == "{{姓名}}" for run in evidence["runs"])
    assert any(run["text"] == "学号 {{学号}}" for run in evidence["runs"])


def test_header_format_change_is_not_reported_as_identical():
    from docx.shared import Pt
    document = Document()
    document.add_paragraph("正文")
    header = document.sections[0].header.paragraphs[0]
    header.text = "固定页眉"
    header.runs[0].font.size = Pt(12)
    stream = BytesIO()
    document.save(stream)
    before = document_evidence(stream.getvalue())
    header.runs[0].font.size = Pt(20)
    stream = BytesIO()
    document.save(stream)
    after = document_evidence(stream.getvalue())
    assert before["formatSignature"] != after["formatSignature"]
    assert any(run["text"] == "固定页眉" and run["fontSize"] == 20 for run in after["runs"])
