"""Prepare conflict-aware updates of files managed by the EV installer.

This module does not activate Home Assistant changes. Callers must validate the
new configuration and arrange an appropriate reload or restart separately.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

try:
    from .render_ornella import render
except ImportError:
    from render_ornella import render

FILES = {
    "openai_ev.yaml": Path("packages/openai_ev.yaml"),
    "openai_ev_soc.yaml": Path("packages/openai_ev_soc.yaml"),
    "dashboard.yaml": Path("ornella-dashboard-view.yaml"),
}


def digest(data: bytes) -> str:
    """Return the content fingerprint."""
    return hashlib.sha256(data).hexdigest()


def prepare(
    config: Path, settings: Path, previous: dict[str, str], output: Path
) -> dict[str, str]:
    """Prepare an update only when every deployed managed file matches its baseline.

    Never write to the live files. The caller must recheck the baseline before
    applying and validate the generated configuration before activation.
    """
    config = config.resolve(strict=True)
    if set(previous) != set(FILES):
        raise ValueError(
            "An exact fingerprint baseline for all managed files is required"
        )
    for key, relative in FILES.items():
        target = config / relative
        if (
            target.is_symlink()
            or not target.is_file()
            or digest(target.read_bytes()) != previous[key]
        ):
            raise ValueError(
                "Managed file changed or is missing: " + relative.as_posix()
            )
    render(settings, output)
    return {name: digest((output / name).read_bytes()) for name in FILES}


def snapshot(config: Path) -> dict[str, str]:
    """Fingerprint existing managed files; caller explicitly approves baseline."""
    result = {}
    for key, relative in FILES.items():
        path = config / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError(
                "Managed file missing or is a symlink: " + relative.as_posix()
            )
        result[key] = digest(path.read_bytes())
    return result
