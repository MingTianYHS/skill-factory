#!/usr/bin/env python3
"""Verify and install a self-contained Skill Feedback Flywheel package without overwriting."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from common import has_symlink_component


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_package(source):
    raw_root = Path(source).expanduser()
    if has_symlink_component(raw_root):
        raise ValueError("Package source path contains a symlink")
    root = raw_root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Package source is missing or contains a symlink")
    manifest_path = root / "PACKAGE-MANIFEST.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Package manifest is missing or unsafe")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "1.0" or manifest.get("package_id") != "skill-feedback-flywheel":
        raise ValueError("Unsupported package manifest")
    for entry in root.rglob("*"):
        if entry.is_symlink():
            raise ValueError(f"Package contains a symlink: {entry}")
    expected = {}
    for item in manifest.get("files", []):
        rel = item.get("path")
        if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("Invalid package manifest path")
        path = root / rel
        if has_symlink_component(path) or not path.is_file() or digest(path) != item.get("sha256"):
            raise ValueError(f"Package file missing, unsafe, or hash-mismatched: {rel}")
        expected[Path(rel).as_posix()] = True
    actual = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*") if path.is_file() and path.name != "PACKAGE-MANIFEST.json"
    }
    if actual != set(expected):
        raise ValueError("Package file inventory differs from its manifest")
    if not (root / "SKILL.md").is_file() or not (root / "scripts" / "flywheel_intake.py").is_file():
        raise ValueError("Package is missing its Skill entrypoint or Feedback Intake CLI")
    return root, manifest


def install_package(source, skills_root):
    package, manifest = verify_package(source)
    target_root = Path(skills_root).expanduser().absolute()
    if has_symlink_component(target_root):
        raise ValueError("Install root or an ancestor is a symlink")
    destination = target_root / manifest["package_id"]
    if has_symlink_component(destination) or destination.exists():
        raise ValueError(f"Destination already exists or is unsafe; refusing to overwrite: {destination}")
    target_root.mkdir(parents=True, exist_ok=True)
    shutil.copytree(package, destination)
    try:
        verify_package(destination)
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return {"installed": str(destination), "package_id": manifest["package_id"],
            "package_version": manifest.get("package_version"),
            "next_step": "Refresh/reopen DSH and verify skill-feedback-flywheel is visible."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="Extracted package directory")
    parser.add_argument("--skills-root", default=str(Path.home() / ".agents" / "skills"))
    args = parser.parse_args(argv)
    try:
        result = install_package(args.source, args.skills_root)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
