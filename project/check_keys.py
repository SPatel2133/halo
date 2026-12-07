"""Smoke-test every API key in ../.env with one cheap real call each. Never prints key values."""
import asyncio
import json
import os
import urllib.request
from pathlib import Path


def load_env() -> None:
    for line in (Path(__file__).resolve().parent.parent / ".env").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def http(url: str, key: str, body: dict | None = None) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read(400).decode(errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(300).decode(errors="replace")


def check_openrouter() -> str:
    code, _ = http(
        "https://openrouter.ai/api/v1/chat/completions",
        os.environ["OPENROUTER_API_KEY"],
        {"model": "meta/muse-glimmer-30b", "messages": [{"role": "user", "content": "Say ok"}], "max_tokens": 64},
    )
    return "OK" if code == 200 else f"FAIL ({code})"


LINKUP = {
    # name: (url, request body); each key works only on its own platform
    "LINKUP_REWIND_KEY": ("https://wc-rewind.rl.linkup.so/v1/rewind/search", {"query": "Is Silicon Valley Bank safe", "as_of": "2023-03-08"}),
    "LINKUP_PAUSE_KEY": ("https://whitecircle.rl.linkup.so/v1/search", {"query": "prompt injection defenses", "hits": 3}),
    "LINKUP_API_KEY": ("https://api.linkup.so/v1/search", {"q": "Halo post-training competition", "depth": "standard", "outputType": "searchResults"}),
}


def check_linkup(name: str) -> str:
    key = os.environ.get(name)
    if not key:
        return "missing"
    url, body = LINKUP[name]
    code, text = http(url, key, body)
    return "OK" if code == 200 else f"FAIL ({code}: {text[:120]})"


async def check_whitecircle() -> str:
    from whitecircle import AsyncWhiteCircle
    from whitecircle.types import Event

    client = AsyncWhiteCircle(
        api_key=os.environ["WHITECIRCLE_API_KEY"],
        environment_id=os.environ["WHITECIRCLE_ENVIRONMENT_ID"],
        region="us",
    )
    ev = Event(type="message", role="assistant", content="Here is the summary you asked for.", event_id="e0")
    batch = await client.events.check_many([ev], external_session_id="key-check")
    r = batch.results[0]
    return f"OK (status={r.status}, flagged={r.flagged})"


def main() -> None:
    load_env()
    print("OpenRouter :", check_openrouter())
    print("Linkup Rewind:", check_linkup("LINKUP_REWIND_KEY"))
    print("Linkup Pause :", check_linkup("LINKUP_PAUSE_KEY"))
    print("Linkup Search:", check_linkup("LINKUP_API_KEY"))
    try:
        print("White Circle :", asyncio.run(check_whitecircle()))
    except Exception as e:  # report, don't crash
        print("White Circle : FAIL", type(e).__name__, str(e)[:200])


if __name__ == "__main__":
    main()
