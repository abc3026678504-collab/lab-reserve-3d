"""Create local fictional fixtures and explicitly provision local accounts."""
import argparse
import getpass
from io import BytesIO
from pathlib import Path
from docx import Document
from openpyxl import Workbook
from .app import password_hash
from .db import initialize, connection


def create_user(username, role, password):
    if len(password) < 8:
        raise ValueError("密码至少 8 位")
    initialize()
    with connection() as db:
        db.execute("INSERT INTO users(id,role,password) VALUES(?,?,?)", (username, role, password_hash(password)))


def fixtures():
    folder = Path("private-data/examples")
    folder.mkdir(parents=True, exist_ok=True)
    document = Document()
    document.add_heading("虚构用户信息材料", 0)
    table = document.add_table(rows=0, cols=2)
    for field in ["用户编号", "姓名", "培训学时"]:
        cells = table.add_row().cells
        cells[0].text = field
        cells[1].text = "{{" + field + "}}"
    document.save(folder / "template.docx")
    for name, rows in {
        "normal": [["001", "示例用户甲", 89.5], ["002", "示例用户乙", 0]],
        "invalid": [["001", "示例用户甲", 89.5], ["001", "重复记录", 90], ["", "缺少编号", 20]],
    }.items():
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["用户编号", "姓名", "培训学时"])
        for row in rows:
            sheet.append(row)
        workbook.save(folder / (name + ".xlsx"))
    print("已生成 private-data/examples 中的虚构样例")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["examples", "user"])
    parser.add_argument("--username")
    parser.add_argument("--role", choices=["user", "student", "admin", "reviewer", "final_reviewer"])
    args = parser.parse_args()
    if args.action == "examples":
        fixtures()
    else:
        if not args.username or not args.role:
            parser.error("创建账号需要 --username 和 --role")
        create_user(args.username, "student" if args.role == "user" else args.role, getpass.getpass("请输入密码（至少8位）: "))
        print("账号创建成功")
