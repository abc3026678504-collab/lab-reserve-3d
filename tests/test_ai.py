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
