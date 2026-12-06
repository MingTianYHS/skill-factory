#!/usr/bin/env python3
"""Build a combined distribution containing two independently installable Skills."""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from common import has_symlink_component
from package_skill_creator import build_package as build_creator
from package_skill_evolution import build_package as build_evolution

ROOT = Path(__file__).resolve().parent.parent


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_suite(repo_root, output_dir, archive_path=None):
    root = Path(repo_root).resolve(strict=True)
    output = Path(output_dir).expanduser().absolute()
    archive = Path(archive_path).expanduser().absolute() if archive_path else output.with_suffix(".zip")
    if output.exists() or archive.exists():
        raise ValueError("Suite output already exists; refusing to overwrite")
    if output == archive or output in archive.parents or has_symlink_component(output) or has_symlink_component(archive):
        raise ValueError("Suite output paths overlap or contain a symlink")
    staging = output.with_name(output.name + ".staging")
    if staging.exists():
        raise ValueError("Suite staging path already exists")
    staging.mkdir(parents=True)
    try:
        skills = staging / "skills"
        creator_archive = staging / ".creator.zip"
        evolution_archive = staging / ".evolution.zip"
        build_creator(root, skills / "skill-creator", creator_archive)
        build_evolution(root, skills / "skill-evolution", evolution_archive)
        creator_archive.unlink()
        evolution_archive.unlink()
        suite_installer = root / "scripts" / "install_skill_suite.py"
        if not suite_installer.is_file() or suite_installer.is_symlink():
            raise ValueError("Suite installer is missing or unsafe")
        shutil.copy2(suite_installer, staging / "install_skill_suite.py")
        files = [{"path": p.relative_to(staging).as_posix(), "sha256": digest(p)}
                 for p in sorted(staging.rglob("*")) if p.is_file()]
        manifest = {"schema_version": "1.0", "package_id": "skill-suite",
                    "package_version": "1.0.0",
                    "included_skills": ["skill-creator", "skill-evolution"], "files": files}
        (staging / "SUITE-MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        output.parent.mkdir(parents=True, exist_ok=True)
        staging.rename(output)
        archive.parent.mkdir(parents=True, exist_ok=True)
        temp = archive.with_name(archive.name + ".tmp")
        if temp.exists() or has_symlink_component(temp):
            raise ValueError("Suite archive temporary path exists or is unsafe")
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(output.rglob("*")):
                if p.is_file():
                    zf.write(p, (Path(output.name) / p.relative_to(output)).as_posix())
        temp.replace(archive)
        return {"package_id": "skill-suite", "directory": str(output),
                "archive": str(archive), "file_count": len(files) + 1}
    except Exception:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if output.exists() and not archive.exists():
            shutil.rmtree(output, ignore_errors=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default=str(ROOT / "dist" / "skill-suite"))
    parser.add_argument("--archive")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(build_suite(ROOT, args.output_dir, args.archive), indent=2))
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
