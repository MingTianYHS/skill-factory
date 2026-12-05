from pathlib import Path
import hashlib, json, re, datetime

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha256_file(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def sha256_tree(root, max_file_bytes=5*1024*1024):
    root=Path(root); h=hashlib.sha256()
    for p in sorted(x for x in root.rglob("*") if x.is_file() and not x.is_symlink()):
        if p.stat().st_size > max_file_bytes: continue
        rel=p.relative_to(root).as_posix()
        h.update(rel.encode()); h.update(b"\0"); h.update(sha256_file(p).encode())
    return h.hexdigest()

def safe_id(value):
    value=re.sub(r"[^a-zA-Z0-9._-]+","-",str(value).strip().lower()).strip("-")
    return value[:64] or "unnamed-skill"

def write_json(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    tmp.replace(path)

def append_jsonl(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8") as f:
        f.write(json.dumps(data,ensure_ascii=False)+"\n")

def parse_frontmatter(text):
    if not text.startswith("---\n") and not text.startswith("---\r\n"): return {}
    lines=text.splitlines()
    try: end=lines[1:].index("---")+1
    except ValueError: return {}
    result={}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line: continue
        k,v=line.split(":",1); result[k.strip()]=v.strip().strip('"').strip("'")
    return result

def is_within(path,root):
    try: Path(path).resolve().relative_to(Path(root).resolve()); return True
    except ValueError: return False


def has_symlink_component(path):
    """Return True when an existing component of a path is a symlink."""
    p = Path(path).expanduser()
    try:
        absolute = p.absolute()
    except Exception:
        absolute = p
    for candidate in (absolute, *absolute.parents):
        try:
            if candidate.exists() and candidate.is_symlink():
                return True
        except OSError:
            return True
    return False

def safe_component(value, label="identifier"):
    """Validate a single filesystem path component without silently rewriting it."""
    value = str(value)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value) or value in {".", ".."}:
        raise ValueError(f"Invalid {label}: use 1-80 letters, digits, dots, underscores, or hyphens")
    return value
