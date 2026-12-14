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
import json, os, re, shutil, tempfile, threading, time, zipfile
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
    "prompt_db.json", "prompt_db_meta.json",
}
MAX_BACKUP_FILE_BYTES = 64 * 1024 * 1024
MAX_BACKUP_TOTAL_BYTES = 512 * 1024 * 1024
MAX_BACKUP_MEMBERS = 128


def safe_backup_target(root: Path, name: str) -> Path | None:
    """Map a zip member name to a path inside `root`, or None if it is unsafe.

    Rejects absolute paths, Windows drive letters, parent-directory segments,
    and anything that would resolve outside the data directory. Only known
    library/settings files and backups/*.json snapshots are allowed.
    """
    root = Path(root).resolve()
    norm = str(name or "").replace("\\", "/")
    parts = norm.split("/")
    base = parts[-1]
    allowed_root_file = len(parts) == 1 and base in ALLOWED_BACKUP_FILES
    allowed_snapshot = (len(parts) == 2 and parts[0] == "backups"
                        and re.fullmatch(r"[a-zA-Z0-9_-]+\.json", base)
                        and not re.fullmatch(r"(?:con|prn|aux|nul|(?:com|lpt)[0-9])\.json", base, re.I))
    if not allowed_root_file and not allowed_snapshot:
        return None
    target = root.joinpath(*parts)
    return target if not target.is_symlink() and target.resolve() == target else None


def _backup_size(size: int, total: int) -> int:
    if size > MAX_BACKUP_FILE_BYTES or total + size > MAX_BACKUP_TOTAL_BYTES:
        raise ValueError("备份文件超过大小上限")
    return total + size


def create_backup_zip(zip_path: Path, root: Path) -> int:
    """Save the restorable data only; replace the destination after a complete write."""
    path, root = Path(zip_path), Path(root).resolve()
    if path.suffix.lower() != ".zip":
        raise ValueError("请选择 ZIP 备份文件")
    total = 0
    count = 0
    with _lock, tempfile.TemporaryDirectory(prefix=".pb-backup-", dir=path.parent) as tmp:
        archive = Path(tmp) / "backup.zip"
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            candidates = [*(root / name for name in sorted(ALLOWED_BACKUP_FILES)),
                          *sorted((root / "backups").glob("*.json"))]
            for fp in candidates:
                member = fp.relative_to(root).as_posix()
                if safe_backup_target(root, member) != fp or not fp.is_file():
                    continue
                if count >= MAX_BACKUP_MEMBERS:
                    raise ValueError("备份文件数量超过上限")
                total = _backup_size(fp.stat().st_size, total)
                zf.write(fp, member)
                count += 1
        os.replace(archive, path)
    return path.stat().st_size


def _check_backup_json(path: Path, member: Path) -> None:
    try:
        with path.open(encoding="utf-8-sig") as stream:
            value = json.load(stream)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"备份中的 {member} 不是有效 JSON") from exc
    if member.name == "prompts.json":
        from prompts_store import FORMAT, VERSION
        if (not isinstance(value, dict) or value.get("format") != FORMAT
                or type(value.get("version")) is not int or not 1 <= value["version"] <= VERSION
                or not isinstance(value.get("prompts"), list)
                or any(not isinstance(value.get(key, []), list) for key in ("roles", "categories"))):
            raise ValueError("备份中的提示词库格式不受支持")
    fields = {"fill_history.json": ("items", list), "revisions.json": ("items", dict),
              "evaluations.json": ("runs", list), "prompt_db.json": ("prompts", list)}
    if len(member.parts) == 1 and not member.name.endswith(".bak"):
        field = fields.get(member.name)
        if not isinstance(value, dict) or (field and not isinstance(value.get(field[0]), field[1])):
            raise ValueError(f"备份中的 {member} 格式不受支持")


def extract_backup_zip(zip_path: Path, root: Path, *,
                       require_library: bool = False, recovery_zip: Path | None = None) -> list[str]:
    """Validate and stage accepted members before replacing any live files."""
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".pb-restore-", dir=root) as tmp:
        stage = Path(tmp)
        files: dict[Path, Path] = {}
        seen: set[str] = set()
        total = 0
        with zipfile.ZipFile(zip_path) as zf:
            for info in zf.infolist():
                name = info.orig_filename.replace("\\", "/")
                if require_library and (name.startswith("/") or ":" in name or "\0" in name
                                        or ".." in name.split("/")):
                    raise ValueError("备份包含不安全的路径")
                target = safe_backup_target(root, info.filename)
                if info.is_dir() or target is None:
                    continue
                member = target.relative_to(root)
                key = member.as_posix().casefold()
                if key in seen:
                    raise ValueError(f"备份包含重复文件：{member}")
                if len(seen) >= MAX_BACKUP_MEMBERS:
                    raise ValueError("备份文件数量超过上限")
                seen.add(key)
                size = info.file_size
                total = _backup_size(size, total)
                staged = stage / str(len(files))
                remaining = size
                with zf.open(info) as src, staged.open("wb") as dst:
                    while chunk := src.read(65536):
                        remaining -= len(chunk)
                        if remaining < 0:
                            raise ValueError(f"备份文件大小不符：{member}")
                        dst.write(chunk)
                if remaining:
                    raise ValueError(f"备份文件不完整：{member}")
                _check_backup_json(staged, member)
                files[member] = staged
        if require_library and Path("prompts.json") not in files:
            raise ValueError("备份中没有 PromptBuilder 提示词库")

        with _lock:
            previous = {}
            for member, staged in files.items():
                target = safe_backup_target(root, member.as_posix())
                if target is None or (target.exists() and not target.is_file()):
                    raise ValueError(f"无法覆盖当前文件：{member}")
                if target.exists():
                    previous[member] = staged.with_suffix(".before")
                    shutil.copy2(target, previous[member])
            if recovery_zip is not None:
                recovery_zip.parent.mkdir(parents=True, exist_ok=True)
                create_backup_zip(recovery_zip, root)
            applied = []
            try:
                for member, staged in files.items():
                    target = root / member
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(staged, target)
                    applied.append(member)
            except OSError as exc:
                failed = []
                for member in reversed(applied):
                    try:
                        if member in previous:
                            os.replace(previous[member], root / member)
                        else:
                            (root / member).unlink()
                    except OSError:
                        failed.append(str(member))
                if failed:
                    raise OSError(f"还原当前文件失败：{', '.join(failed)}；恢复前备份：{recovery_zip}") from exc
                raise
        return [str(member) for member in files]
