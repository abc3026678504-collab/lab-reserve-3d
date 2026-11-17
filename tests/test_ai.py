import json
import pytest
import httpx
from backend import ai


@pytest.mark.parametrize("response_body,available", [
    ({"choices": [{"message": {"content": json.dumps({"explanation": "按参考表修正", "changes": {"成绩": "90"}, "font_size": None})}}]}, True),
    ({"choices": [{"message": {"content": json.dumps({"explanation": "非法", "changes": {"学号": "002"}})}}]}, False),
    ({"choices": []}, False),
])
def test_model_response_validation(monkeypatch, response_body, available):
    import asyncio
    monkeypatch.setenv("BANSHEN_AI_BASE_URL", "https://model.example/v1")
    monkeypatch.setenv("BANSHEN_AI_KEY", "test-only-key")
    monkeypatch.setenv("BANSHEN_AI_MODEL", "test-model")
    real_client = httpx.AsyncClient
    def respond(request):
        assert request.url.path == "/v1/chat/completions"
        return httpx.Response(200, json=response_body)
    monkeypatch.setattr(ai.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(respond), **kwargs))
    result = asyncio.run(ai.suggest("修正成绩", {"学号": "001", "成绩": "80"}, {"成绩": "90"}))
    assert result["available"] is available


@pytest.mark.parametrize("mode", ["pass", "reject", "wrong_request", "wrong_scope", "invented_requirement",
                                 "wrong_file_evidence", "contradiction", "missing_binding"])
def test_compliance_requires_current_scope_and_grounded_issues(monkeypatch, mode):
    import asyncio
    requirement = "按模板填写，正文12磅"
    evidence = {"scope": {"scopeId": "current-scope"}, "requestId": "current-request",
                "runs": [{"text": "用户内容", "fontSize": 10, "fontName": None}],
                "template": {"runs": [{"text": "模板标题", "fontSize": 12, "fontName": None}]},
                "templateStructureAndStyleMatch": False}

    async def respond(system, content):
        assert content["adminRequirements"] == requirement
        assert content["requestId"] == "current-request"
        assert set(content) == {"requestId", "scopeId", "adminRequirements", "sources"}
        result = {"request_id": "current-request", "scope_id": "current-scope",
                  "passed": mode == "pass", "summary": "测试", "issues": []}
        if mode != "pass":
            result["issues"] = [{"field": "正文", "message": "字号10磅，要求12磅",
                                 "requirement_quote": "正文12磅", "evidence_ids": ["user_document:0"]}]
        if mode == "wrong_request":
            result["request_id"] = "another-request"
        elif mode == "wrong_scope":
            result["scope_id"] = "another-file"
        elif mode == "invented_requirement":
            result["issues"][0]["requirement_quote"] = "必须使用宋体"
        elif mode == "wrong_file_evidence":
            result["issues"][0]["evidence_ids"] = ["other_task:document:0"]
        elif mode == "contradiction":
            result["passed"] = True
        elif mode == "missing_binding":
            result.pop("scope_id")
        return json.dumps(result, ensure_ascii=False)

    monkeypatch.setattr(ai, "_model_json", respond)
    result = asyncio.run(ai.check_compliance(requirement, {"学号": "001"}, {"学号": "001"}, evidence))
    assert result["available"] is (mode in ("pass", "reject"))
    assert result["passed"] is (mode == "pass")
    if mode == "reject":
        assert result["citations"]["user_document:0"]["fontSize"] == 10


def test_compliance_http_requests_do_not_share_history(monkeypatch):
    import asyncio
    monkeypatch.setenv("BANSHEN_AI_BASE_URL", "https://model.example/v1")
    monkeypatch.setenv("BANSHEN_AI_KEY", "test-only-key")
    monkeypatch.setenv("BANSHEN_AI_MODEL", "test-model")
    real_client = httpx.AsyncClient
    seen = []

    def respond(request):
        messages = json.loads(request.content)["messages"]
        assert len(messages) == 2 and messages[0]["role"] == "system"
        content = json.loads(messages[1]["content"])
        seen.append(content)
        result = {"request_id": content["requestId"], "scope_id": content["scopeId"],
                  "passed": True, "summary": "通过", "issues": []}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(result)}}]})

    monkeypatch.setattr(ai.httpx, "AsyncClient",
                        lambda **kwargs: real_client(transport=httpx.MockTransport(respond), **kwargs))
    async def run(identity):
        evidence = {"scope": {"scopeId": identity}, "requestId": identity,
                    "runs": [{"text": identity}], "template": {"runs": []},
                    "templateStructureAndStyleMatch": True}
        return await ai.check_compliance("核对本人资料", {"学号": identity}, {"学号": identity}, evidence)
    async def concurrent():
        return await asyncio.gather(run("USER_A_SENTINEL"), run("USER_B_SENTINEL"))
    assert all(result["passed"] for result in asyncio.run(concurrent()))
    for content in seen:
        other = "USER_B_SENTINEL" if content["requestId"] == "USER_A_SENTINEL" else "USER_A_SENTINEL"
        assert other not in json.dumps(content)
