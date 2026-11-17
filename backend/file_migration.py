"""Idempotent adapters for the original single-document workflow."""
import json
import secrets
from .documents import export_xlsx

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def sync_legacy_draft(db, task_id, user_id, document, created):
    task = db.execute("SELECT collection_mode FROM tasks WHERE id=?", (task_id,)).fetchone()
    if task["collection_mode"] != "structured":
        return
    template = db.execute("SELECT id FROM task_files WHERE task_id=? AND role='template' AND deleted=0 ORDER BY id LIMIT 1",
                          (task_id,)).fetchone()
    existing = db.execute("SELECT id,document,deleted FROM user_files WHERE task_id=? AND user_id=? AND legacy=1 AND deleted=0 ORDER BY created DESC LIMIT 1",
                          (task_id, user_id)).fetchone()
    db.execute("INSERT OR IGNORE INTO file_drafts VALUES(?,?,0)", (task_id, user_id))
    if existing and existing["document"] == document and not existing["deleted"]:
        return
    if existing:
        db.execute("UPDATE user_files SET document=?,deleted=0 WHERE id=?", (document, existing["id"]))
    else:
        db.execute("INSERT INTO user_files(id,task_id,user_id,name,mime,document,template_id,legacy,created) "
                   "VALUES(?,?,?,'我的材料.docx',?,?,?,1,?)",
                   (secrets.token_hex(12), task_id, user_id, DOCX, document, template[0] if template else None, created))
    db.execute("UPDATE file_drafts SET revision=revision+1 WHERE task_id=? AND user_id=?", (task_id, user_id))


def migrate_files(db):
    for task in db.execute("SELECT * FROM tasks WHERE files_migrated=0").fetchall():
        if task["template"]:
            db.execute("INSERT INTO task_files(id,task_id,name,mime,document,role,created) VALUES(?,?,'收集模板.docx',?,?,'template','migration')",
                       (secrets.token_hex(12), task["id"], DOCX, task["template"]))
        rows = json.loads(task["roster"])
        if rows:
            columns = list(rows[0])
            if "用户编号" in columns and "学号" in columns and all(row.get("用户编号") == row.get("学号") for row in rows):
                columns.remove("学号")
            data = export_xlsx([columns] + [[row.get(k, "") for k in columns] for row in rows])
            db.execute("INSERT INTO task_files(id,task_id,name,mime,document,role,created) VALUES(?,?,'汇总数据.xlsx',?,?,'reference','migration')",
                       (secrets.token_hex(12), task["id"], XLSX, data))
        db.execute("UPDATE tasks SET files_migrated=1 WHERE id=?", (task["id"],))
    for draft in db.execute("SELECT * FROM drafts d WHERE NOT EXISTS (SELECT 1 FROM file_drafts f "
                            "WHERE f.task_id=d.task_id AND f.user_id=d.student_id)").fetchall():
        sync_legacy_draft(db, draft["task_id"], draft["student_id"], draft["document"], draft["updated"])
