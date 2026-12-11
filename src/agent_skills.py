"""Inspect a local Agent Skills directory and copy the reviewed file tree."""
from __future__ import annotations

import hashlib
import os
import shutil
import stat
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

_SKILL_FILE = "SKILL.md"
_MAX_SKILL_BYTES = 1024 * 1024
_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}


class _FrontmatterLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            raise ValueError("YAML 包含重复的键")
        return mapping


def _metadata(source: str, folder_name: str, errors: list[str], warnings: list[str]) -> dict:
    lines = source.splitlines()
    end = next((i for i, line in enumerate(lines[1:], 1) if line.rstrip() == "---"), None)
    if not lines or lines[0].rstrip() != "---" or end is None:
        errors.append("SKILL.md 开头需要用 --- 包围 YAML 元数据。")
        return {}
    try:
        fields = yaml.load("\n".join(lines[1:end]), Loader=_FrontmatterLoader)
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        errors.append(f"无法读取 YAML 元数据：{exc}")
        return {}
    if not isinstance(fields, dict) or any(not isinstance(key, str) for key in fields):
        errors.append("YAML 顶层必须是使用字符串键的映射。")
        return {}

    name = fields.get("name")
    name = unicodedata.normalize("NFKC", name) if isinstance(name, str) else ""
    if (not 1 <= len(name) <= 64 or name != name.lower() or "--" in name
            or any(not part.isalnum() for part in name.split("-"))):
        errors.append("name 必须为 1–64 个小写字母、数字或连字符，连字符不能连续或位于首尾。")
    elif name != unicodedata.normalize("NFKC", folder_name):
        errors.append(f"name 必须与技能目录名「{folder_name}」一致。")
    for key, limit in (("description", 1024), ("compatibility", 500)):
        if key == "compatibility" and key not in fields:
            continue
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            errors.append(f"{key} 必须为 1–{limit} 个字符的非空文本。")
    for key in ("license", "allowed-tools"):
        if key in fields and not isinstance(fields[key], str):
            errors.append(f"{key} 必须为文本。")
    if "metadata" in fields:
        extra = fields["metadata"]
        if not isinstance(extra, dict) or any(
            not isinstance(key, str) or not isinstance(value, str) for key, value in extra.items()
        ):
            errors.append("metadata 的键和值必须为文本。")
    unknown = sorted(fields.keys() - _FIELDS)
    if unknown:
        errors.append("标准未定义的字段：" + "、".join(unknown) + "。自定义字段可放在 metadata 中。")
    if fields.get("allowed-tools"):
        warnings.append("allowed-tools 为实验字段，支持情况取决于目标客户端。")
    if not any(line.strip() for line in lines[end + 1:]):
        warnings.append("SKILL.md 缺少 Markdown 使用说明。")
    return {key: fields[key] for key in ("name", "description", "compatibility", "license", "allowed-tools")
            if isinstance(fields.get(key), str)}


def _is_link(info: os.stat_result) -> bool:
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class _Entry:
    path: str
    size: int | None
    digest: str = ""


@dataclass(frozen=True)
class SkillPreview:
    root: Path
    entries: tuple[_Entry, ...]
    fields: dict
    source: str
    errors: list[str]
    warnings: list[str]

    def as_dict(self) -> dict:
        return {
            "directory": str(self.root), "fields": self.fields, "source": self.source,
            "errors": self.errors, "warnings": self.warnings,
            "entries": [{"path": row.path, "size": row.size} for row in self.entries],
        }


def inspect(root: Path) -> SkillPreview:
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or _is_link(info):
        raise ValueError("请选择实际的技能目录，目录链接或联接点无法导出。")
    root = root.resolve(strict=True)
    entries = []
    fields = {}
    source = ""
    errors = []
    warnings = []
    has_skill_file = False
    directories = [root]
    while directories:
        directory = directories.pop()
        for path in directory.iterdir():
            rel = path.relative_to(root).as_posix()
            info = path.lstat()
            if _is_link(info):
                errors.append(f"无法导出链接或联接点：{rel}")
            elif stat.S_ISDIR(info.st_mode):
                entries.append(_Entry(rel, None))
                directories.append(path)
            elif not stat.S_ISREG(info.st_mode):
                errors.append(f"无法导出特殊文件：{rel}")
            elif rel == _SKILL_FILE:
                has_skill_file = True
                with path.open("rb") as stream:
                    content = stream.read(_MAX_SKILL_BYTES + 1)
                entries.append(_Entry(rel, info.st_size, hashlib.sha256(content).hexdigest()))
                if len(content) > _MAX_SKILL_BYTES:
                    errors.append("SKILL.md 超过 1 MiB，无法预览。")
                    continue
                try:
                    source = content.decode("utf-8-sig")
                except UnicodeDecodeError:
                    errors.append("SKILL.md 必须使用 UTF-8 编码。")
                else:
                    fields = _metadata(source, root.name, errors, warnings)
            else:
                entries.append(_Entry(rel, info.st_size, _file_digest(path)))
    if not has_skill_file:
        errors.append("所选目录根部缺少 SKILL.md。")
    return SkillPreview(root, tuple(sorted(entries, key=lambda row: row.path)),
                        fields, source, errors, warnings)


def export(preview: SkillPreview, parent: Path) -> Path:
    if preview.errors:
        raise ValueError("请修正检查错误后重新预览。")
    parent = parent.resolve(strict=True)
    if parent.is_relative_to(preview.root):
        raise ValueError("请选择源技能目录之外的导出位置。")
    current = inspect(preview.root)
    if current.errors or current.entries != preview.entries:
        raise ValueError("技能目录已变更，请重新选择目录并预览。")
    destination = parent / preview.root.name
    try:
        destination.mkdir()
    except FileExistsError as exc:
        raise ValueError("目标位置已存在同名文件或目录，请选择其他位置。") from exc
    try:
        for row in current.entries:
            source = current.root / row.path
            target = destination / row.path
            if _is_link(source.lstat()) or source.resolve(strict=True) != source:
                raise ValueError("技能目录已变更，请重新选择目录并预览。")
            if row.size is None:
                target.mkdir()
            else:
                shutil.copyfile(source, target)
                if _file_digest(target) != row.digest:
                    raise ValueError("技能文件已变更，请重新选择目录并预览。")
    except (OSError, ValueError):
        shutil.rmtree(destination)
        raise
    return destination
