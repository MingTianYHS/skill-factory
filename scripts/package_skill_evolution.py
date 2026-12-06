#!/usr/bin/env python3
"""Build an optional ZIP from the canonical, self-contained Skill Evolution source."""
import argparse, hashlib, json, shutil, subprocess, zipfile
from pathlib import Path
from common import has_symlink_component

ROOT = Path(__file__).resolve().parent.parent
PACKAGE_ID = "skill-evolution"
PACKAGE_VERSION = "1.0.0"
SCRIPT_FILES = ["evolution_intake.py", "evolution_triage.py", "evolution_diagnose.py",
 "evolution_proposal.py", "evolution_candidate.py", "install_skill_evolution.py",
 "migrate_evolution_workspace.py", "common.py", "git_ops.py", "git_release.py",
 "validate_skill.py", "validate_structure.py", "validate_references.py"]
SCHEMA_FILES = ["evolution-observation.schema.json", "evolution-triage.schema.json",
 "evolution-diagnosis.schema.json", "evolution-proposal.schema.json",
 "evolution-candidate.schema.json", "skill.schema.json"]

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
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def build_package(repo_root, output_dir, archive_path=None):
    root = Path(repo_root).resolve(strict=True)
    source = root / "skills" / PACKAGE_ID
    if not source.is_dir() or source.is_symlink():
        raise ValueError("Canonical Skill Evolution source directory is missing or unsafe")
    if not (source / "SKILL.md").is_file() or not (source / "USER_GUIDE.md").is_file():
        raise ValueError("Canonical Evolution Skill is missing its entrypoint or USER_GUIDE.md")
    required = [source / "scripts" / name for name in SCRIPT_FILES]
    required += [source / "schemas" / name for name in SCHEMA_FILES]
    missing = [str(p.relative_to(source)) for p in required if not p.is_file()]
    if missing:
        raise ValueError("Canonical Evolution Skill is not self-contained; missing: " + ", ".join(missing))
    if (source / "PACKAGE-MANIFEST.json").exists():
        raise ValueError("Canonical source must not contain a generated package manifest")
    output = Path(output_dir).expanduser().absolute()
    archive = Path(archive_path).expanduser().absolute() if archive_path else output.with_suffix(".zip")
    if output.exists() or archive.exists():
        raise ValueError("Output directory or archive already exists; refusing to overwrite")
    if output == source or source in output.parents or output in source.parents:
        raise ValueError("Output must not overlap the canonical Skill source directory")
    if archive == output or output in archive.parents:
        raise ValueError("Archive must be outside the package output directory")
    if has_symlink_component(output) or has_symlink_component(archive):
        raise ValueError("Output path or an ancestor is a symlink")
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Source Skill contains a symlink: {path}")
    sensitive = _sensitive_files(source)
    if sensitive:
        raise ValueError("Credential-like files are prohibited in a Skill package: " + ", ".join(sensitive))
    output.parent.mkdir(parents=True, exist_ok=True)
    archive.parent.mkdir(parents=True, exist_ok=True)
    staging = output.with_name(output.name + ".staging")
    if staging.exists():
        raise ValueError("Staging path already exists")
    try:
        shutil.copytree(source, staging, ignore=_ignore_runtime_artifacts)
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
        manifest = {"schema_version": "1.0", "package_id": PACKAGE_ID,
                    "package_version": PACKAGE_VERSION, "source_commit": commit,
                    "entrypoint": "SKILL.md", "files": files}
        (staging / "PACKAGE-MANIFEST.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        staging.rename(output)
        temp = archive.with_name(archive.name + ".tmp")
        if has_symlink_component(temp) or temp.exists():
            raise ValueError("Archive temporary path already exists or is unsafe")
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(output.rglob("*")):
                if path.is_file():
                    zf.write(path, (Path(output.name) / path.relative_to(output)).as_posix())
        temp.replace(archive)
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
