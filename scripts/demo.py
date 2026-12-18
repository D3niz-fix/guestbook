import argparse
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from smoke import request


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="ghcr.io/d3niz-fix/guestbook")
    parser.add_argument("--previous", default="v1.0.0")
    parser.add_argument("--current", default="v1.1.0")
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--report", type=Path, default=Path("artifacts/rollback.json"))
    args = parser.parse_args()
    for tag in (args.previous, args.current):
        if not re.fullmatch(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", tag):
            raise SystemExit(f"Invalid tag: {tag}")
    artifacts = Path("artifacts")
    artifacts.mkdir(exist_ok=True)
    image_env = artifacts / "demo-image.env"
    compose = [
        "docker",
        "compose",
        "--env-file",
        ".env",
        "--env-file",
        str(image_env),
        "-p",
        "guestbook-demo",
    ]
    base_url = f"http://127.0.0.1:{args.port}"
    messages = []
    steps = []

    def run(*command, capture=False):
        result = subprocess.run(command, check=True, text=True, capture_output=capture)
        return result.stdout.strip() if capture else None

    def select(tag):
        image_env.write_text(
            f"APP_IMAGE={args.image}:{tag}\nAPP_HOST=127.0.0.1\nAPP_PORT={args.port}\n",
            encoding="utf-8",
        )

    def deploy(tag):
        select(tag)
        run(*compose, "pull", "app")
        run(*compose, "up", "-d", "--no-build", "--wait", "--wait-timeout", "120")

    def record(stage, tag, add_message=False):
        health = request(base_url, "/health")
        if health != {"status": "ok", "version": tag[1:]}:
            raise SystemExit(f"Unexpected health response: {health}")
        if add_message:
            message = {"author": "Проверка релиза", "text": uuid4().hex}
            if request(base_url, "/messages", message) != {"ok": True}:
                raise SystemExit("Message was rejected")
            messages.append(message)
        saved = request(base_url, "/messages")
        if not all(message in saved for message in messages):
            raise SystemExit("Data was lost")
        container = run(*compose, "ps", "-q", "app", capture=True)
        digest = run(
            "docker",
            "image",
            "inspect",
            "--format",
            "{{index .RepoDigests 0}}",
            f"{args.image}:{tag}",
            capture=True,
        )
        step = {
            "stage": stage,
            "at": datetime.now(UTC).isoformat(),
            "image": f"{args.image}:{tag}",
            "digest": digest,
            "container": container,
            "health": health,
            "messages_checked": len(messages),
            "data_preserved": True,
        }
        steps.append(step)
        print(json.dumps(step, ensure_ascii=False), flush=True)

    deploy(args.previous)
    record("initial", args.previous, add_message=True)
    run(*compose, "down")
    run(*compose, "up", "-d", "--no-build", "--wait", "--wait-timeout", "120")
    record("restart", args.previous)
    deploy(args.current)
    record("upgrade", args.current, add_message=True)
    deploy(args.previous)
    record("rollback", args.previous)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(
        json.dumps({"steps": steps, "messages": messages}, ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
