#!/usr/bin/env python3
"""Build an optional ZIP from the canonical, self-contained Skill Creator source."""
import argparse, hashlib, json, shutil, zipfile
from pathlib import Path
from common import has_symlink_component

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ID = "skill-creator"
REQUIRED_FILES = ("SKILL.md", "references/architecture-decision.md", "references/create.md",
                  "references/skill-architecture-standard.md", "schemas/skill-handoff.schema.json",
                  "scripts/install_skill_creator.py", "scripts/validate_handoff.py")

RUNTIME_DIRS={"__pycache__","workspace","logs","cache","tmp","temp",".pytest_cache",".mypy_cache",".ruff_cache",".venv","venv"}

def _is_runtime_artifact(path,root):
    rel=path.relative_to(root)
    return any(part in RUNTIME_DIRS for part in rel.parts) or path.suffix.lower() in {".pyc",".pyo"}

def _package_files(root):
    return [p for p in root.rglob("*") if p.is_file() and p.name!="PACKAGE-MANIFEST.json" and not _is_runtime_artifact(p,root)]

def _ignore_runtime_artifacts(directory,names):
    return [name for name in names if name in RUNTIME_DIRS or name.endswith((".pyc",".pyo"))]

SENSITIVE_DIRS={"secrets","credentials",".ssh"}
SENSITIVE_NAMES={".env","id_rsa","id_ed25519","known_hosts","authorized_keys","credentials.json","secrets.json"}
SENSITIVE_SUFFIXES={".pem",".key",".p12",".pfx",".token"}

def _sensitive_files(root):
    findings=[]
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel=path.relative_to(root)
        parts={part.lower() for part in rel.parts}
        name=path.name.lower()
        suffix=path.suffix.lower()
        if parts & SENSITIVE_DIRS or name in SENSITIVE_NAMES or suffix in SENSITIVE_SUFFIXES:
            findings.append(rel.as_posix())
        elif name.startswith(".env.") and name != ".env.example":
            findings.append(rel.as_posix())
    return sorted(set(findings))

def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def build_package(repo_root, output_dir, archive_path=None):
    root = Path(repo_root).resolve(strict=True)
    source = root / "skills" / PACKAGE_ID
    if not source.is_dir() or source.is_symlink():
        raise ValueError("Canonical Skill Creator source directory is missing or unsafe")
    missing = [name for name in REQUIRED_FILES if not (source / name).is_file()]
    if missing:
        raise ValueError("Canonical Creator Skill is not self-contained; missing: " + ", ".join(missing))
    if (source / "PACKAGE-MANIFEST.json").exists():
        raise ValueError("Canonical source must not contain a generated package manifest")
    output = Path(output_dir).expanduser().absolute()
    archive = Path(archive_path).expanduser().absolute() if archive_path else output.with_suffix(".zip")
    if output.exists() or archive.exists():
        raise ValueError("Output directory or archive already exists; refusing to overwrite")
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must not overlap the canonical Skill source directory")
    if archive == output or output in archive.parents or has_symlink_component(output) or has_symlink_component(archive):
        raise ValueError("Archive/output path is overlapping or contains a symlink")
    for item in source.rglob("*"):
        if item.is_symlink():
            raise ValueError("Source Skill contains a symlink: " + str(item))
    sensitive = _sensitive_files(source)
    if sensitive:
        raise ValueError("Credential-like files are prohibited in a Skill package: " + ", ".join(sensitive))
    output.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name + ".staging")
    if staging.exists():
        raise ValueError("Staging path already exists")
    try:
        shutil.copytree(source, staging, ignore=_ignore_runtime_artifacts)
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
