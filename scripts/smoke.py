import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4


def request(base_url, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = Request(
        base_url.rstrip("/") + path,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=10) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--expect-version")
    state = parser.add_mutually_exclusive_group()
    state.add_argument("--write-state", type=Path)
    state.add_argument("--check-state", type=Path)
    args = parser.parse_args()
    health = request(args.base_url, "/health")
    if health.get("status") != "ok":
        raise SystemExit("Health check failed")
    if args.expect_version and health.get("version") != args.expect_version:
        raise SystemExit(f"Unexpected version: {health}")
    if args.check_state:
        message = json.loads(args.check_state.read_text(encoding="utf-8"))
    else:
        message = {"author": "Проверка", "text": f"Сообщение {uuid4().hex}"}
        if request(args.base_url, "/messages", message) != {"ok": True}:
            raise SystemExit("Message was rejected")
    if message not in request(args.base_url, "/messages"):
        raise SystemExit("Message is missing")
    if args.write_state:
        args.write_state.parent.mkdir(parents=True, exist_ok=True)
        args.write_state.write_text(
            json.dumps(message, ensure_ascii=False), encoding="utf-8"
        )
    print(json.dumps({"health": health, "message": message}, ensure_ascii=False))


if __name__ == "__main__":
    main()
