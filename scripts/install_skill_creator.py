#!/usr/bin/env python3
"""Verify and install Skill Creator without overwriting an existing Skill."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_package(source):
    raw_root = Path(source).expanduser()
    if any(part.is_symlink() for part in [raw_root, *raw_root.parents]):
        raise ValueError("Package source path contains a symlink")
    root = raw_root.resolve(strict=True)
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Package source is not a safe directory")
    manifest_path = root / "PACKAGE-MANIFEST.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Package manifest is missing or unsafe")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "1.0" or manifest.get("package_id") != "skill-creator":
        raise ValueError("Unsupported Skill Creator package manifest")
    expected = {}
    for item in manifest.get("files", []):
        rel = item.get("path")
        if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("Invalid manifest path")
        path = root / rel
        if path.is_symlink() or not path.is_file() or digest(path) != item.get("sha256"):
            raise ValueError("Missing, unsafe, or hash-mismatched package file: " + rel)
        expected[Path(rel).as_posix()] = True
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Package contains a symlink: " + str(path))
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name != "PACKAGE-MANIFEST.json"}
    if actual != set(expected) or not (root / "SKILL.md").is_file():
        raise ValueError("Package inventory or Skill entrypoint is invalid")
    return root, manifest


def install_package(source, skills_root):
    package, manifest = verify_package(source)
    root = Path(skills_root).expanduser().absolute()
    if any(part.is_symlink() for part in [root, *root.parents]):
        raise ValueError("Skills root contains a symlink")
    destination = root / "skill-creator"
    if destination.exists() or destination.is_symlink():
        raise ValueError("Destination already exists or is unsafe; refusing to overwrite")
    root.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copytree(package, destination)
        verify_package(destination)
    except Exception:
        shutil.rmtree(destination, ignore_errors=True)
        raise
    return {"installed": str(destination), "package_id": "skill-creator"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--skills-root", default=str(Path.home() / ".agents" / "skills"))
    args = parser.parse_args(argv)
    try:
        print(json.dumps(install_package(args.source, args.skills_root), indent=2))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
