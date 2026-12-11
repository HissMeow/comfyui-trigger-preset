#!/usr/bin/env python3
"""Fail if the repo tracks local mapping, models/media, or absolute paths.

Run from the repository root or any subdirectory:
    python scripts/privacy_check.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKED_NAMES = {
    "trigger_presets.local.json",
    "web/trigger_presets.json",
}
MODEL_SUFFIXES = {
    ".safetensors",
    ".ckpt",
    ".gguf",
    ".pt",
    ".pth",
    ".onnx",
    ".bin",
}
MEDIA_SUFFIXES = {
    ".mp4",
    ".mov",
    ".mkv",
    ".webm",
    ".wav",
    ".mp3",
    ".flac",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
}
TEXT_SUFFIXES = {
    ".md",
    ".txt",
    ".json",
    ".toml",
    ".py",
    ".js",
    ".html",
    ".css",
    ".yml",
    ".yaml",
    ".ini",
    ".cfg",
    ".gitignore",
    ".example",
}
ABS_PATH = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]")
USER_HOME = re.compile(r"(?i)\busers[\\/][^\\/\s]+")


def git_lines(*args: str) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git failed")
    return [line for line in result.stdout.splitlines() if line]


def main() -> int:
    issues: list[str] = []
    tracked = git_lines("ls-files")

    for rel in tracked:
        normalized = rel.replace("\\", "/")
        name = Path(normalized).name
        suffix = Path(normalized).suffix.lower()

        if normalized in BLOCKED_NAMES or normalized.endswith("/trigger_presets.local.json"):
            issues.append(f"tracked local mapping: {rel}")
            continue
        if suffix in MODEL_SUFFIXES:
            issues.append(f"tracked model file: {rel}")
            continue
        if suffix in MEDIA_SUFFIXES:
            issues.append(f"tracked media file: {rel}")
            continue

        path = ROOT / normalized
        if suffix not in TEXT_SUFFIXES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            issues.append(f"cannot read {rel}: {exc}")
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            if ABS_PATH.search(line) or USER_HOME.search(line):
                issues.append(f"absolute/user path in {rel}:{line_no}: {line.strip()[:120]}")

    gitignore = ROOT / ".gitignore"
    if not gitignore.is_file():
        issues.append("missing .gitignore")
    else:
        content = gitignore.read_text(encoding="utf-8", errors="replace")
        for required in ("trigger_presets.local.json", "web/trigger_presets.json"):
            if required not in content:
                issues.append(f".gitignore missing rule for {required}")

    if issues:
        print("PRIVACY_CHECK: FAIL")
        for issue in issues:
            print(" -", issue)
        print(f"\n{len(issues)} issue(s). Do not commit/push until fixed.")
        return 1

    print("PRIVACY_CHECK: PASS")
    print(f"tracked files: {len(tracked)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"PRIVACY_CHECK: ERROR: {exc}")
        raise SystemExit(2)
