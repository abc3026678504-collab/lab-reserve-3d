"""Explicit, atomic permanent deletion of already deleted tasks or own files."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .db import connection, decode_task
from .workflow import inspects

router = APIRouter(prefix="/api")


def current_user(request: Request):
    from .app import current_user as authenticate
    return authenticate(request)


class PurgeItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1)
    expected_revision: int = Field(ge=0)


class PurgeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[PurgeItem] = Field(min_length=1, max_length=100)
    confirmation: Literal["永久删除"]

    @model_validator(mode="after")
    def unique_items(self):
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("不能重复选择同一项")
        return self


@router.post("/tasks/purge")
def purge_tasks(body: PurgeRequest, user=Depends(current_user)):
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        # Validate the entire selection before deleting any rows.
        for item in body.items:
            row = db.execute("SELECT * FROM tasks WHERE id=?", (item.id,)).fetchone()
            if row is None:
                raise HTTPException(404, "所选任务不存在，请刷新列表")
            task = decode_task(row)
            if not inspects(task, user):
                raise HTTPException(403, "仅所属管理员或已指派审批员可永久删除任务")
            if not task["archived"] or task["publication_revision"] != item.expected_revision:
                raise HTTPException(409, "任务已恢复或状态已变化，请刷新列表")
        for item in body.items:
            # All documents are DB BLOBs; child rows must go before their parents.
            for table in ("ai_checks", "bundle_checks", "drafts", "file_drafts", "user_files",
                          "task_files", "review_config_history", "task_publication_history"):
                db.execute(f"DELETE FROM {table} WHERE task_id=?", (item.id,))
            for table in ("version_files", "reviews", "versions"):
                db.execute(f"DELETE FROM {table} WHERE submission_id IN (SELECT id FROM submissions WHERE task_id=?)", (item.id,))
            db.execute("DELETE FROM submissions WHERE task_id=?", (item.id,))
            db.execute("DELETE FROM tasks WHERE id=?", (item.id,))
    return {"deleted": [item.id for item in body.items]}


@router.post("/recycle-bin/purge")
def purge_recycled_files(body: PurgeRequest, user=Depends(current_user)):
    from .files import bump, revision
    if user["role"] != "student":
        raise HTTPException(403, "只能永久删除本人回收站中的文件")
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        task_ids = set()
        for item in body.items:
            row = db.execute("SELECT f.task_id,f.deleted FROM user_files f JOIN tasks t ON t.id=f.task_id "
                             "WHERE f.id=? AND f.user_id=? AND t.archived=0", (item.id, user["id"])).fetchone()
            if row is None:
                raise HTTPException(404, "回收站文件不存在，请刷新列表")
            if not row["deleted"] or revision(db, row["task_id"], user["id"]) != item.expected_revision:
                raise HTTPException(409, "文件已恢复或材料已变化，请刷新回收站")
            task_ids.add(row["task_id"])
        for item in body.items:
            # The legacy editor stores another copy of its current draft. Remove
            # that copy only when it is exactly this recycled file and no active
            # legacy file represents a newer draft; never remove a newer edit.
            db.execute("DELETE FROM drafts WHERE student_id=? AND EXISTS (SELECT 1 FROM user_files f "
                       "WHERE f.id=? AND f.task_id=drafts.task_id AND f.legacy=1 AND f.document=drafts.document "
                       "AND NOT EXISTS (SELECT 1 FROM user_files live WHERE live.task_id=f.task_id "
                       "AND live.user_id=f.user_id AND live.legacy=1 AND live.deleted=0))", (user["id"], item.id))
            db.execute("DELETE FROM user_files WHERE id=? AND user_id=?", (item.id, user["id"]))
        for task_id in task_ids:
            bump(db, task_id, user["id"])
        # version_files holds independent immutable submission snapshots.
    return {"deleted": [item.id for item in body.items]}
