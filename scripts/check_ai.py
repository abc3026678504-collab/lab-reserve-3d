"""Check server-side AI settings; --live sends one small fictional request.

Uses the application's actual model adapter and never prints keys or responses.
"""
import argparse
import asyncio
import json
import os
import secrets
from urllib.parse import urlsplit

import httpx

from backend.ai import _model_json  # Loads the same repository-root .env as the app.


class ConfigurationError(ValueError):
    """Only locally authored messages; never a provider's raw response."""


def validate_config():
    names = ("BANSHEN_AI_BASE_URL", "BANSHEN_AI_MODEL", "BANSHEN_AI_KEY")
    missing = [name for name in names if not os.environ.get(name, "").strip()]
    if missing:
        raise ConfigurationError("尚未配置：" + "、".join(missing) + "。请在本机.env填写，原有环境变量优先。")
    endpoint = os.environ[names[0]]
    url = urlsplit(endpoint)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
        raise ConfigurationError("BASE_URL必须是HTTPS服务根地址，不含账号密码、查询参数或片段。")
    if url.path.rstrip("/").endswith("/chat/completions"):
        raise ConfigurationError("BASE_URL不要包含/chat/completions，程序会自动追加。")
    if any(os.environ[name] != os.environ[name].strip() for name in names):
        raise ConfigurationError("AI配置首尾含空白，请修正后重试。")


async def check_live():
    nonce = secrets.token_hex(16)
    raw = await _model_json(
        'This is a fictional connectivity test. Return a JSON object with only '
        '"ok": true and "nonce": the exact nonce from the user data.',
        {"nonce": nonce, "purpose": "fictional connectivity test; no personal data"})
    data = json.loads(raw)
    if not isinstance(data, dict) or data.get("ok") is not True or data.get("nonce") != nonce:
        raise ValueError("服务已返回内容，但JSON校验未通过；请确认模型支持JSON响应。")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="真实调用一次服务商API，可能产生少量费用")
    args = parser.parse_args(argv)
    try:
        validate_config()
        print("AI配置检查通过（密钥不显示）。")
        if not args.live:
            print("尚未发起网络请求。真实连通性测试请追加 --live。")
            return 0
        asyncio.run(check_live())
        print("真实API调用成功，JSON格式与请求标识校验通过。")
        return 0
    except ConfigurationError as exc:
        print(str(exc))
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        hints = {401: "检查密钥是否正确或已失效", 402: "检查API账户余额",
                 403: "检查密钥或模型使用权限", 404: "检查服务根地址和模型标识",
                 429: "检查额度与速率限制，稍后重试"}
        print(f"API返回HTTP {status}：{hints.get(status, '检查服务商状态后重试')}。")
    except httpx.TimeoutException:
        print("API调用超时，请检查网络和服务商状态后重试。")
    except httpx.HTTPError:
        print("API网络连接失败，请检查网络、代理和HTTPS证书配置。")
    except (ValueError, KeyError, IndexError, TypeError):
        # Do not echo provider responses or invalid JSON: they may contain credentials.
        print("配置或响应校验失败。检查三项AI配置、HTTPS根地址（不含/chat/completions）及模型JSON支持；未输出密钥或服务商响应。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
