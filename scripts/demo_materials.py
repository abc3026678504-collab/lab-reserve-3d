"""Create fictional handoff fixtures without touching accounts or the database.

Run from the repository root: python -m scripts.demo_materials
"""
import argparse
from pathlib import Path

from docx import Document
from openpyxl import Workbook


def create_materials(folder: Path):
    names = ["01-填写模板.docx", "02-汇总数据.xlsx", "03-公共说明.docx",
             "04-用户甲-正确.docx", "05-用户甲-学时错误.docx", "06-用户甲-姓名错误.docx",
             "07-用户甲-缺少学时.docx", "08-用户乙-零值正确.docx", "测试对照.txt"]
    if any((folder / name).exists() for name in names):
        raise ValueError("样例文件已存在；请保留已修改的测试材料，使用 --output 指定新的输出目录。")
    folder.mkdir(parents=True, exist_ok=True)

    def material(filename, values):
        doc = Document()
        doc.add_heading("培训记录登记表（虚构联调资料）", 0)
        table = doc.add_table(rows=0, cols=2)
        table.style = "Table Grid"
        for field, value in zip(["用户编号", "姓名", "培训学时"], values):
            cells = table.add_row().cells
            cells[0].text, cells[1].text = field, str(value)
        doc.save(folder / filename)

    material(names[0], ["{{用户编号}}", "{{姓名}}", "{{培训学时}}"])
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "虚构培训记录"
    for row in [("用户编号", "姓名", "培训学时"), ("001", "示例用户甲", 89.5), ("002", "示例用户乙", 0)]:
        sheet.append(row)
    workbook.save(folder / names[1])
    instructions = Document()
    instructions.add_heading("填写说明（仅供参考，无需提交）", 0)
    instructions.add_paragraph("只需提交填写后的培训记录登记表。姓名和培训学时按汇总表填写；培训学时0为有效值。")
    instructions.save(folder / names[2])
    for filename, values in [
        (names[3], ["001", "示例用户甲", "89.5"]),
        (names[4], ["001", "示例用户甲", "99.5"]),
        (names[5], ["001", "示例用户乙", "89.5"]),
        (names[6], ["001", "示例用户甲", ""]),
        (names[7], ["002", "示例用户乙", "0"]),
    ]:
        material(filename, values)
    (folder / names[8]).write_text(
        "全部资料为虚构，脚本不创建账号，不修改数据库，不调用AI。\n"
        "先在网页注册：001 / 示例用户甲；002 / 示例用户乙；班级均填联调一组。密码自行设置。\n"
        "管理员发布：01作为待填写模板，02作为汇总数据，03作为公共说明。\n"
        "填写要求：只提交填写后的培训记录登记表；姓名和培训学时须与汇总表一致，培训学时必填，0为有效值。\n"
        "04：001账号的正确案例，学时89.5。\n05：001账号，学时99.5错误，应为89.5。\n"
        "06：001账号，材料写成乙，姓名不符。\n07：001账号，培训学时缺失。\n"
        "08：002账号的正确零值案例，不能把0当缺项。\n"
        "每次只上传对应案例，不要把正确和错误案例混到同一次提交。\n"
        "没有模型密钥时使用直接提交管理员测试人工流程；真实AI的结论需按此对照复核。\n",
        encoding="utf-8")
    print(f"已生成 {len(names)} 份虚构样例：{folder.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("private-data/team-examples"))
    args = parser.parse_args()
    try:
        create_materials(args.output)
    except ValueError as exc:
        parser.exit(1, str(exc) + "\n")
