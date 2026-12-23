import argparse
import json
import os
import sys
from pathlib import Path

from .classify import DEFAULT_MODEL, classify_email


def load_env_file(path: Path) -> None:
    """Read KEY=value lines from .env without overriding variables that are already set."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def read_email(source: str) -> str:
    if source == "-":
        return sys.stdin.read()
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {source}")
    return path.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ticket", description="Turn a support email into a structured ticket.")
    parser.add_argument("source", help="Path to an email text file, or - to read from stdin")
    parser.add_argument("--model", default=None, help=f"Claude model (default {DEFAULT_MODEL})")
    parser.add_argument("--usage", action="store_true", help="Print attempts and token usage to stderr")
    args = parser.parse_args(argv)

    load_env_file(Path(".env"))
    model = args.model or os.environ.get("ANTHROPIC_MODEL") or DEFAULT_MODEL

    try:
        email = read_email(args.source)
        if not os.environ.get("ANTHROPIC_API_KEY"):
            raise RuntimeError("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.")

        import anthropic

        client = anthropic.Anthropic(max_retries=3, timeout=60.0)
        result = classify_email(email, client, model=model)
    except Exception as error:  # noqa: BLE001 - one clear line for any failure
        message = getattr(error, "message", None) or str(error)
        print(message, file=sys.stderr)
        return 1

    print(json.dumps(result.ticket.model_dump(), indent=2, ensure_ascii=False))
    if args.usage:
        print(
            f"model {model}, {result.attempts} attempt(s), "
            f"{result.usage['input_tokens']} input / {result.usage['output_tokens']} output tokens",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
