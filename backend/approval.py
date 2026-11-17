"""Build an immutable, single-user approval scope from authorized server records."""
import hashlib
import json

from .documents import document_evidence, read_fields


def digest(value):
    if not isinstance(value, bytes):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":")).encode()
    return hashlib.sha256(value).hexdigest()


def approval_scope(task, draft, user_id, version):
    if draft["task_id"] != task["id"] or draft["student_id"] != user_id:
        raise ValueError("审批材料归属不匹配，请重新选择任务")
    rows = [row for row in task["roster"] if row.get("学号") == user_id]
    if len(rows) != 1:
        raise ValueError("管理员汇总表中本人记录缺失或重复，无法确定审批依据")
    row = rows[0]
    mapping = task["mapping"]
    labels = read_fields(task["template"])
    if not mapping or any(field not in labels or column not in row for field, column in mapping.items()):
        raise ValueError("管理员模板与字段映射不一致，无法确定审批依据")
    reference = {field: row[column] for field, column in mapping.items()}
    identities = {"学号", "用户编号"} & set(reference)
    if not identities or any(reference[field] != user_id for field in identities):
        raise ValueError("管理员汇总数据的身份映射不一致，请联系管理员")
    if any(value is None or not str(value).strip() for value in reference.values()):
        raise ValueError("管理员参考数据缺项，不能自动判定通过")
    manifest = {
        "taskId": task["id"], "taskTitle": task["title"], "ownerId": task["owner"],
        "userId": user_id, "draftRevision": draft["revision"], "submissionVersion": version,
        "templateSha256": digest(task["template"]), "documentSha256": digest(draft["document"]),
        "requirementsSha256": digest(task["requirements"]), "mappingSha256": digest(mapping),
        "referenceSha256": digest(reference), "published": bool(task["published"]),
        "publicationRevision": task.get("publication_revision", 0),
        "reviewConfig": {key: task.get(key) for key in
                         ("review_mode", "initial_reviewer_id", "final_reviewer_id", "review_revision")},
    }
    manifest["scopeId"] = digest(manifest)
    return manifest, reference


def approval_evidence(task, draft, scope, request_id):
    evidence = document_evidence(draft["document"])
    evidence["template"] = document_evidence(task["template"])
    evidence["templateStructureAndStyleMatch"] = (
        evidence["formatSignature"] == evidence["template"]["formatSignature"])
    evidence["scope"] = scope
    evidence["requestId"] = request_id
    return evidence
