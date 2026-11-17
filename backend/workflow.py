"""Task-scoped review permissions; account roles alone never grant review access."""
from fastapi import HTTPException


def manages(task, user):
    return task["owner"] == user["id"]


def inspects(task, user):
    return manages(task, user) or (
        task["review_mode"] == "two_stage" and user["id"] in
        (task["initial_reviewer_id"], task["final_reviewer_id"]))


def review_stage(task, user, status):
    if not task["published"]:
        return None
    if task["review_mode"] == "admin":
        return "admin" if manages(task, user) and status == "pending_admin" else None
    for stage in ("initial", "final"):
        if status == "pending_" + stage and task[stage + "_reviewer_id"] == user["id"]:
            return stage
    return None


def validate_reviewers(db, task, mode, initial, final):
    if mode not in ("admin", "two_stage"):
        raise HTTPException(422, "请选择管理员全权审核或两级审核")
    if mode == "admin":
        if initial or final:
            raise HTTPException(422, "管理员全权审核无需指派审核人")
        return
    if not initial or not final or initial == final:
        raise HTTPException(422, "两级审核必须指定两位不同的审核人")
    submitters = {row["学号"] for row in task["roster"]}
    for identity in (initial, final):
        if identity in submitters:
            raise HTTPException(422, "审核人不能同时是本任务的材料提交人")
        if not db.execute("SELECT 1 FROM users WHERE id=?", (identity,)).fetchone():
            raise HTTPException(422, "指派的审核账号不存在")
    if db.execute("SELECT 1 FROM submissions s JOIN reviews r ON r.submission_id=s.id AND r.version=s.version "
                  "WHERE s.task_id=? AND s.status='pending_final' AND r.stage='initial' "
                  "AND r.decision='approve' AND r.actor=? LIMIT 1", (task["id"], final)).fetchone():
        raise HTTPException(422, "该终审人已完成待审材料的初审，请指派另一位终审人")
