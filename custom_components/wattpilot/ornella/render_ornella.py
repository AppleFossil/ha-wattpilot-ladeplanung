"""Render local EV configuration into a new review directory."""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path


def render(settings_path: Path, output: Path) -> None:
    """Validate all inputs before creating any files; never overwrite output."""
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    if not isinstance(settings, dict):
        msg = "Settings must be a JSON object"
        raise TypeError(msg)
    root = Path(__file__).parent
    rendered = {}
    for source in sorted(root.glob("*.template.json")):
        text = source.read_text(encoding="utf-8")
        keys = set(re.findall(r"@@([A-Z_0-9]+)@@", text))
        missing = sorted(
            k for k in keys if not isinstance(settings.get(k), str) or not settings[k]
        )
        if missing:
            raise ValueError("Missing settings: " + ", ".join(missing))
        for key in keys:
            value = settings[key]
            if re.fullmatch(r"VALUE_[0-9]+", key) and not re.fullmatch(
                r"[a-z0-9_]+\.[a-z0-9_]+|[a-f0-9]{32}", value
            ):
                raise ValueError("Invalid entity or device identifier: " + key)
            text = text.replace(
                "@@" + key + "@@", json.dumps(value, ensure_ascii=False)[1:-1]
            )
        rendered[source.name.replace(".template.json", ".yaml")] = (
            json.dumps(json.loads(text), ensure_ascii=False, indent=2) + "\n"
        )
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, content in rendered.items():
        path = output / name
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(content)


def main() -> None:
    """Run the generator from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings", type=Path)
    parser.add_argument("output", type=Path, help="New directory for review files")
    args = parser.parse_args()
    render(args.settings, args.output)


if __name__ == "__main__":
    main()
