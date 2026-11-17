from io import BytesIO
from docx import Document
from docx.oxml import OxmlElement
from backend.documents import fill_template, template_fields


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
