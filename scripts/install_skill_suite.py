#!/usr/bin/env python3
"""Verify and atomically install the Skill Creator + Skill Evolution suite."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

# Dynamic package-verifier imports must not mutate the verified package with __pycache__ files.
sys.dont_write_bytecode = True


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_suite(source):
    raw_root = Path(source).expanduser()
    if any(p.is_symlink() for p in [raw_root, *raw_root.parents]):
        raise ValueError("Suite source path contains a symlink")
    root = raw_root.resolve(strict=True)
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Suite source is not a safe directory")
    manifest_path = root / "SUITE-MANIFEST.json"
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("Suite manifest is missing or unsafe")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != "1.0" or manifest.get("package_id") != "skill-suite":
        raise ValueError("Unsupported suite manifest")
    expected = {}
    for item in manifest.get("files", []):
        rel = item.get("path")
        if not isinstance(rel, str) or not rel or "\\" in rel or ":" in rel or Path(rel).is_absolute() or ".." in Path(rel).parts:
            raise ValueError("Invalid suite manifest path")
        path = root / rel
        if path.is_symlink() or not path.is_file() or digest(path) != item.get("sha256"):
            raise ValueError("Missing, unsafe, or hash-mismatched suite file: " + rel)
        expected[Path(rel).as_posix()] = True
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Suite contains a symlink: " + str(path))
    actual = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name != "SUITE-MANIFEST.json"}
    if actual != set(expected):
        raise ValueError("Suite inventory differs from its manifest")
    if manifest.get("included_skills") != ["skill-creator", "skill-evolution"]:
        raise ValueError("Suite must contain exactly Creator and Evolution in canonical order")
    creator = root / "skills" / "skill-creator"
    evolution = root / "skills" / "skill-evolution"
    if not (creator / "PACKAGE-MANIFEST.json").is_file() or not (evolution / "PACKAGE-MANIFEST.json").is_file():
        raise ValueError("Suite is missing an independently installable Skill package")
    return root, creator, evolution, manifest


def _load_evolution_verifier(evolution_package):
    import importlib.util
    scripts = evolution_package / "scripts"
    installer_path = scripts / "install_skill_evolution.py"
    if installer_path.is_symlink() or not installer_path.is_file():
        raise ValueError("Bundled Evolution installer is missing or unsafe")
    previous_common = sys.modules.get("common")
    sys.path.insert(0, str(scripts))
    try:
        spec = importlib.util.spec_from_file_location("_suite_evolution_installer", installer_path)
        if spec is None or spec.loader is None:
            raise ValueError("Could not load bundled Evolution installer")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.verify_package
    finally:
        sys.path.pop(0)
        if previous_common is None:
            sys.modules.pop("common", None)
        else:
            sys.modules["common"] = previous_common


def install_suite(source, skills_root):
    suite, creator, evolution, manifest = verify_suite(source)
    verify_evolution = _load_evolution_verifier(evolution)
    creator_scripts = creator / "scripts"
    import importlib.util
    spec = importlib.util.spec_from_file_location("creator_installer", creator_scripts / "install_skill_creator.py")
    if spec is None or spec.loader is None:
        raise ValueError("Bundled Creator installer is missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.verify_package(creator)
    verify_evolution(evolution)

    root = Path(skills_root).expanduser().absolute()
    if any(p.is_symlink() for p in [root, *root.parents]):
        raise ValueError("Skills root contains a symlink")
    destinations = [root / "skill-creator", root / "skill-evolution"]
    if any(p.exists() or p.is_symlink() for p in destinations):
        raise ValueError("At least one destination exists or is unsafe; refusing partial installation")
    root.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for source_package, destination in zip((creator, evolution), destinations):
            created.append(destination)
            shutil.copytree(source_package, destination, ignore=shutil.ignore_patterns(
                "__pycache__", "*.pyc", "*.pyo", "workspace", "logs", "cache", "tmp", "temp"
            ))
        module.verify_package(destinations[0])
        verify_evolution(destinations[1])
    except Exception:
        for path in reversed(created):
            shutil.rmtree(path, ignore_errors=True)
        raise
    return {"installed": [str(p) for p in destinations], "package_id": manifest["package_id"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--skills-root", default=str(Path.home() / ".agents" / "skills"))
    args = parser.parse_args(argv)
    try:
        print(json.dumps(install_suite(args.source, args.skills_root), indent=2))
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
