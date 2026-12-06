#!/usr/bin/env python3
"""Assemble a self-contained Skill Evolution package and ZIP archive."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from common import has_symlink_component

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ID = "skill-evolution"
PACKAGE_VERSION = "1.0.0"
SCRIPT_FILES = [
    "evolution_intake.py", "evolution_triage.py", "evolution_diagnose.py",
    "evolution_proposal.py", "evolution_candidate.py", "install_skill_evolution.py", "migrate_evolution_workspace.py", "common.py", "git_ops.py",
    "git_release.py", "validate_skill.py", "validate_structure.py", "validate_references.py",
]
SCHEMA_FILES = [
    "evolution-observation.schema.json", "evolution-triage.schema.json",
    "evolution-diagnosis.schema.json", "evolution-proposal.schema.json",
    "evolution-candidate.schema.json", "skill.schema.json",
]


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_package(repo_root, output_dir, archive_path=None):
    root = Path(repo_root).resolve(strict=True)
    source = root / "packages" / PACKAGE_ID
    if not (source / "SKILL.md").is_file():
        raise ValueError("Skill Evolution package source is missing SKILL.md")
    output = Path(output_dir).expanduser().absolute()
    archive = Path(archive_path).expanduser().absolute() if archive_path else output.with_suffix(".zip")
    if output.exists() or archive.exists():
        raise ValueError("Output directory or archive already exists; refusing to overwrite")
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must not overlap the source Skill package directory")
    if archive == output or output in archive.parents:
        raise ValueError("Archive must be outside the package output directory")
    if has_symlink_component(output) or has_symlink_component(archive):
        raise ValueError("Output path or an ancestor is a symlink")
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Source package contains a symlink: {path}")
    output.parent.mkdir(parents=True, exist_ok=True)
    archive.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name + ".staging")
    if staging.exists():
        raise ValueError("Staging path already exists")
    try:
        shutil.copytree(source, staging)
        scripts_dir = staging / "scripts"
        scripts_dir.mkdir(parents=True, exist_ok=True)
        for name in SCRIPT_FILES:
            src = root / "scripts" / name
            if not src.is_file() or src.is_symlink():
                raise ValueError(f"Required script missing or unsafe: {src}")
            shutil.copy2(src, scripts_dir / name)
        schemas_dir = staging / "schemas"
        schemas_dir.mkdir(parents=True, exist_ok=True)
        for name in SCHEMA_FILES:
            src = root / "schemas" / name
            if not src.is_file() or src.is_symlink():
                raise ValueError(f"Required schema missing or unsafe: {src}")
            shutil.copy2(src, schemas_dir / name)
        guide = root / "docs" / "EVOLUTION_USER_GUIDE.md"
        if not guide.is_file():
            raise ValueError("End-to-end operator guide is missing")
        shutil.copy2(guide, staging / "USER_GUIDE.md")
        try:
            commit = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                                    text=True, capture_output=True, timeout=10, check=True).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            commit = None
        files = []
        for path in sorted(staging.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Package contains a symlink: {path}")
            if path.is_file():
                files.append({"path": path.relative_to(staging).as_posix(), "sha256": digest(path)})
        manifest = {
            "schema_version": "1.0", "package_id": PACKAGE_ID,
            "package_version": PACKAGE_VERSION, "source_commit": commit,
            "entrypoint": "SKILL.md", "files": files,
        }
        (staging / "PACKAGE-MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        staging.rename(output)
        archive_tmp = archive.with_name(archive.name + ".tmp")
        if has_symlink_component(archive_tmp) or archive_tmp.exists():
            raise ValueError("Archive temporary path already exists or is unsafe")
        with zipfile.ZipFile(archive_tmp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(output.rglob("*")):
                if path.is_file():
                    zf.write(path, (Path(output.name) / path.relative_to(output)).as_posix())
        archive_tmp.replace(archive)
        return {"package_id": PACKAGE_ID, "package_version": PACKAGE_VERSION,
                "directory": str(output), "archive": str(archive),
                "file_count": len(files) + 1, "source_commit": commit}
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if output.exists() and not archive.exists():
            shutil.rmtree(output, ignore_errors=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(ROOT / "dist" / PACKAGE_ID))
    parser.add_argument("--archive")
    args = parser.parse_args(argv)
    try:
        result = build_package(ROOT, args.output_dir, args.archive)
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
