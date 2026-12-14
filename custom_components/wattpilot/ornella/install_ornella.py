"""
Install reviewed EV packages into a Home Assistant configuration directory.

Dry-run by default; --apply is required to write. This tool never edits the main
configuration or an existing dashboard. Existing package files are never replaced.
"""

from __future__ import annotations

import argparse
import os
import tempfile
from pathlib import Path

try:
    from .render_ornella import render
except ImportError:
    from render_ornella import render


OUTPUTS = {
    "openai_ev.yaml": Path("packages/openai_ev.yaml"),
    "openai_ev_soc.yaml": Path("packages/openai_ev_soc.yaml"),
    "dashboard.yaml": Path("ornella-dashboard-view.yaml"),
}


def install(settings: Path, config: Path, *, apply: bool = False) -> list[str]:
    """Prepare packages; refuse existing targets and duplicates before writing."""
    config = config.resolve(strict=True)
    if not config.is_dir() or not (config / "configuration.yaml").is_file():
        msg = "The configuration directory must contain configuration.yaml"
        raise ValueError(msg)
    packages = config / "packages"
    if not packages.is_dir() or packages.is_symlink():
        msg = "Create a real packages directory and enable packages first"
        raise ValueError(msg)
    targets = {name: config / relative for name, relative in OUTPUTS.items()}
    conflicts = [
        str(path.relative_to(config))
        for path in targets.values()
        if path.exists() or path.is_symlink()
    ]
    for name in ("openai_ev.yaml", "openai_ev_soc.yaml"):
        conflicts.extend(
            str(path.relative_to(config))
            for path in config.rglob(name)
            if path not in targets.values()
        )
    if conflicts:
        raise FileExistsError(
            "Existing files require manual migration: "
            + ", ".join(sorted(set(conflicts)))
        )
    with tempfile.TemporaryDirectory(prefix="ornella-install-") as temp:
        stage = Path(temp) / "review"
        render(settings, stage)
        plan = [str(path.relative_to(config)) for path in targets.values()]
        if not apply:
            return plan
        created = []
        try:
            for source, target in targets.items():
                data = (stage / source).read_bytes()
                descriptor = os.open(
                    target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
                )
                created.append(target)
                with os.fdopen(descriptor, "wb") as out:
                    out.write(data)
        except BaseException:
            for path in created:
                path.unlink(missing_ok=True)
            raise
    return plan


def main() -> None:
    """Run dry-run or explicit installation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--apply", action="store_true", help="Create the new files")
    args = parser.parse_args()
    plan = install(args.settings, args.config, apply=args.apply)
    print("Created:" if args.apply else "Would create:")  # noqa: T201
    for path in plan:
        print("  " + path)  # noqa: T201
    print(  # noqa: T201
        "Confirm package loading and import the dashboard view separately; run Home Assistant configuration checks before restarting."
    )


if __name__ == "__main__":
    main()
