#!/usr/bin/env python3
"""Build a self-contained, independently installable Skill Creator package."""
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path

from common import has_symlink_component

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ID = "skill-creator"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def build_package(repo_root, output_dir, archive_path=None):
    root = Path(repo_root).resolve(strict=True)
    source = root / "packages" / PACKAGE_ID
    if not (source / "SKILL.md").is_file():
        raise ValueError("Skill Creator source package is missing SKILL.md")
    output = Path(output_dir).expanduser().absolute()
    archive = Path(archive_path).expanduser().absolute() if archive_path else output.with_suffix(".zip")
    if output.exists() or archive.exists():
        raise ValueError("Output directory or archive already exists; refusing to overwrite")
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must not overlap the source Skill package directory")
    if archive == output or output in archive.parents or has_symlink_component(output) or has_symlink_component(archive):
        raise ValueError("Archive/output path is overlapping or contains a symlink")
    for item in source.rglob("*"):
        if item.is_symlink():
            raise ValueError("Source package contains a symlink: " + str(item))
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name + ".staging")
    if staging.exists():
        raise ValueError("Staging path already exists")
    try:
        shutil.copytree(source, staging)
        schemas = staging / "schemas"
        schemas.mkdir(exist_ok=True)
        schema = root / "schemas" / "skill-handoff.schema.json"
        installer = root / "scripts" / "install_skill_creator.py"
        if not schema.is_file() or schema.is_symlink() or not installer.is_file() or installer.is_symlink():
            raise ValueError("Creator Handoff schema or standalone installer is missing/unsafe")
        shutil.copy2(schema, schemas / schema.name)
        scripts = staging / "scripts"
        scripts.mkdir(exist_ok=True)
        shutil.copy2(installer, scripts / installer.name)
        files = [{"path": p.relative_to(staging).as_posix(), "sha256": digest(p)}
                 for p in sorted(staging.rglob("*")) if p.is_file()]
        manifest = {"schema_version": "1.0", "package_id": PACKAGE_ID,
                    "package_version": "1.0.0", "entrypoint": "SKILL.md", "files": files}
        (staging / "PACKAGE-MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        staging.rename(output)
        archive.parent.mkdir(parents=True, exist_ok=True)
        temp = archive.with_name(archive.name + ".tmp")
        if temp.exists() or has_symlink_component(temp):
            raise ValueError("Archive temporary path already exists or is unsafe")
        with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as zf:
            for p in sorted(output.rglob("*")):
                if p.is_file():
                    zf.write(p, (Path(output.name) / p.relative_to(output)).as_posix())
        temp.replace(archive)
        return {"package_id": PACKAGE_ID, "directory": str(output), "archive": str(archive),
                "file_count": len(files) + 1}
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
        print(json.dumps(build_package(ROOT, args.output_dir, args.archive), indent=2))
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
