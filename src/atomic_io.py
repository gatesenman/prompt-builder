"""Crash-safe JSON persistence shared by the prompt library and settings.

write_json_atomic():
  1. serialise first (a serialisation error never touches the file on disk)
  2. write <name>.<pid>.<tid>.tmp, flush + fsync
  3. keep the previous good file as <name>.bak (copy, so the main file is never missing)
  4. os.replace(tmp, path) — atomic on NTFS; retried because antivirus / indexers may
     briefly lock the target on Windows
read_json_safe():
  main file → .bak → newest snapshot in backups/; a corrupt main file is preserved as
  <name>.corrupt-<timestamp>.json before anything else happens.
"""
from __future__ import annotations
import json, os, shutil, threading, time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

_lock = threading.RLock()


def _fsync_dir(path: Path) -> None:
    if os.name == "nt":
        return  # directories cannot be fsynced on Windows; NTFS journals the rename
    try:
        fd = os.open(str(path), os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    except OSError:
        pass


def write_json_atomic(path: Path, data: Any, backup: bool = True, indent: int | None = 2) -> None:
    path = Path(path)
    payload = json.dumps(data, ensure_ascii=False, indent=indent)
    json.loads(payload)  # paranoia: never write something we cannot read back
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        if backup and path.exists():
            try:
                if _readable_json(path):
                    shutil.copy2(path, path.with_name(path.name + ".bak"))
            except OSError:
                pass
        last: Exception | None = None
        for attempt in range(12):
            try:
                os.replace(tmp, path)
                last = None
                break
            except PermissionError as e:  # file briefly locked (AV / indexer / sync client)
                last = e
                time.sleep(0.05 * (attempt + 1))
        if last is not None:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise last
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        _fsync_dir(path.parent)


def _readable_json(path: Path) -> bool:
    try:
        json.loads(path.read_text(encoding="utf-8-sig"))
        return True
    except Exception:
        return False


def snapshot(path: Path, folder: Path, keep: int = 10, min_interval_s: int = 6 * 3600) -> Path | None:
    """Rolling dated copies (at most one per `min_interval_s`, newest `keep` kept)."""
    path, folder = Path(path), Path(folder)
    if not path.exists() or not _readable_json(path):
        return None
    with _lock:
        folder.mkdir(parents=True, exist_ok=True)
        snaps = sorted(folder.glob(path.stem + "-*.json"))
        if snaps and time.time() - snaps[-1].stat().st_mtime < min_interval_s:
            return None
        dst = folder / f"{path.stem}-{datetime.now():%Y%m%d-%H%M%S}.json"
        shutil.copy2(path, dst)
        snaps.append(dst)
        for old in snaps[:-keep]:
            try:
                old.unlink()
            except OSError:
                pass
        return dst


def read_json_safe(path: Path, default: Any = None, backups_dir: Path | None = None) -> tuple[Any, str]:
    """Return (data, source) where source is 'main' | 'bak' | 'snapshot:<name>' | 'missing' | 'default'."""
    path = Path(path)
    if not path.exists():
        return default, "missing"
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), "main"
    except Exception:
        pass
    # corrupt: preserve it, then fall back
    try:
        shutil.copy2(path, path.with_name(f"{path.stem}.corrupt-{datetime.now():%Y%m%d-%H%M%S}.json"))
    except OSError:
        pass
    candidates: list[tuple[Path, str]] = [(path.with_name(path.name + ".bak"), "bak")]
    if backups_dir and Path(backups_dir).exists():
        for p in sorted(Path(backups_dir).glob(path.stem + "-*.json"), reverse=True):
            candidates.append((p, "snapshot:" + p.name))
    for cand, label in candidates:
        if cand.exists():
            try:
                return json.loads(cand.read_text(encoding="utf-8-sig")), label
            except Exception:
                continue
    return default, "default"


ALLOWED_BACKUP_FILES = {
    "prompts.json", "settings.json", "revisions.json", "fill_history.json", "evaluations.json",
    "prompts.json.bak", "settings.json.bak", "revisions.json.bak",
    "fill_history.json.bak", "evaluations.json.bak",
}
MAX_BACKUP_FILE_BYTES = 8 * 1024 * 1024
MAX_BACKUP_TOTAL_BYTES = 32 * 1024 * 1024


def safe_backup_target(root: Path, name: str) -> Path | None:
    """Map a zip member name to a path inside `root`, or None if it is unsafe.

    Rejects absolute paths, Windows drive letters, parent-directory segments,
    and anything that would resolve outside the data directory. Only known
    library/settings files and backups/*.json snapshots are allowed.
    """
    root = Path(root).resolve()
    norm = str(name or "").replace("\\", "/")
    if not norm or norm.startswith("/") or norm.startswith("\\\\"):
        return None
    parts = [part for part in norm.split("/") if part and part != "."]
    if not parts:
        return None
    first = parts[0]
    if first in ("..",) or any(part == ".." for part in parts):
        return None
    if len(first) >= 2 and first[1] == ":":
        return None  # Windows drive or UNC-like "C:"
    if first.startswith("\\\\") or first.startswith("//"):
        return None
    base = parts[-1]
    allowed_root_file = len(parts) == 1 and base in ALLOWED_BACKUP_FILES
    allowed_snapshot = len(parts) >= 2 and parts[0] == "backups" and base.endswith(".json")
    if not allowed_root_file and not allowed_snapshot:
        return None
    target = root.joinpath(*parts).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        return None
    return target


def extract_backup_zip(zip_path: Path, root: Path) -> list[str]:
    """Extract a PromptBuilder data backup into `root`. Skips unsafe members."""
    import zipfile
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    extracted: list[str] = []
    total = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = safe_backup_target(root, info.filename)
            if target is None:
                continue
            size = info.file_size
            if size > MAX_BACKUP_FILE_BYTES or total + size > MAX_BACKUP_TOTAL_BYTES:
                raise ValueError("备份文件过大，已拒绝解压")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                remaining = MAX_BACKUP_FILE_BYTES
                while True:
                    chunk = src.read(min(65536, remaining + 1))
                    if not chunk:
                        break
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("备份文件过大，已拒绝解压")
                    dst.write(chunk)
                    total += len(chunk)
                    if total > MAX_BACKUP_TOTAL_BYTES:
                        raise ValueError("备份文件过大，已拒绝解压")
            extracted.append(str(target.relative_to(Path(root).resolve())))
    return extracted
