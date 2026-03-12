#!/usr/bin/env python3
"""统计输入目录下各项目的代码行数，并汇总总行数。"""

from __future__ import annotations

import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path


DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".idea",
    ".svn",
    ".hg",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "target",
    "build",
    "dist",
    "out",
}

SKIP_FILE_SUFFIXES = {
    ".7z",
    ".bmp",
    ".class",
    ".dll",
    ".dylib",
    ".exe",
    ".gif",
    ".gz",
    ".ico",
    ".jar",
    ".jpeg",
    ".jpg",
    ".lock",
    ".o",
    ".obj",
    ".pdf",
    ".png",
    ".pyc",
    ".so",
    ".svg",
    ".tar",
    ".ttf",
    ".woff",
    ".woff2",
    ".xz",
    ".zip",
}


@dataclass
class FileTypeStats:
    file_count: int = 0
    line_count: int = 0


@dataclass
class ProjectStats:
    name: str
    file_count: int = 0
    line_count: int = 0
    type_stats: dict[str, FileTypeStats] = field(default_factory=dict)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="统计输入目录下不同项目的代码行数和总行数。"
    )
    parser.add_argument(
        "root",
        help="待统计的根目录。默认将其下的一级子目录视为不同项目。",
    )
    parser.add_argument(
        "--exclude",
        nargs="*",
        default=sorted(DEFAULT_EXCLUDED_DIRS),
        help="需要排除的目录名，默认已内置常见目录。",
    )
    parser.add_argument(
        "--include-root-files",
        action="store_true",
        help="如果根目录下存在代码文件，单独统计为 __root__ 项目。",
    )
    parser.add_argument(
        "--report-file",
        help="Markdown 报告输出路径。默认写到当前目录下的 audit_line_report.md。",
    )
    return parser.parse_args()


def is_binary_file(path: Path) -> bool:
    if path.suffix.lower() in SKIP_FILE_SUFFIXES:
        return True

    try:
        with path.open("rb") as handle:
            chunk = handle.read(8192)
    except OSError:
        return True

    if not chunk:
        return False

    if b"\x00" in chunk:
        return True

    non_text_bytes = sum(byte < 9 or 13 < byte < 32 for byte in chunk)
    return non_text_bytes / len(chunk) > 0.3


def count_file_lines(path: Path) -> int:
    try:
        with path.open("rb") as handle:
            count = 0
            last_byte = b""
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                count += chunk.count(b"\n")
                last_byte = chunk[-1:]
            if last_byte and last_byte != b"\n":
                count += 1
            return count
    except OSError:
        return 0


def detect_file_type(path: Path) -> str:
    suffixes = path.suffixes
    if suffixes:
        return "".join(suffix.lower() for suffix in suffixes)
    return path.name.lower()


def add_type_stats(
    type_stats: dict[str, FileTypeStats],
    file_type: str,
    file_count: int,
    line_count: int,
) -> None:
    stats = type_stats.setdefault(file_type, FileTypeStats())
    stats.file_count += file_count
    stats.line_count += line_count


def merge_type_stats(
    target: dict[str, FileTypeStats],
    source: dict[str, FileTypeStats],
) -> None:
    for file_type, stats in source.items():
        add_type_stats(target, file_type, stats.file_count, stats.line_count)


def scan_project(project_path: Path, excluded_dirs: set[str]) -> ProjectStats:
    stats = ProjectStats(name=project_path.name)

    for current_root, dirs, files in os.walk(project_path, topdown=True):
        dirs[:] = [
            directory
            for directory in dirs
            if directory not in excluded_dirs
            and not Path(current_root, directory).is_symlink()
        ]

        for filename in files:
            file_path = Path(current_root, filename)
            if file_path.is_symlink() or not file_path.is_file():
                continue
            if is_binary_file(file_path):
                continue

            line_count = count_file_lines(file_path)
            file_type = detect_file_type(file_path)
            stats.file_count += 1
            stats.line_count += line_count
            add_type_stats(stats.type_stats, file_type, 1, line_count)

    return stats


def discover_projects(
    root: Path,
    excluded_dirs: set[str],
    include_root_files: bool,
) -> list[Path]:
    entries = list(root.iterdir())
    child_dirs = sorted(
        path
        for path in entries
        if path.is_dir()
        and not path.is_symlink()
        and path.name not in excluded_dirs
    )
    root_has_files = any(path.is_file() for path in entries)

    projects = list(child_dirs)
    if include_root_files and root_has_files:
        projects.append(root)
    if projects:
        return projects
    if root_has_files:
        return [root]
    return []


def format_table(stats_list: list[ProjectStats], total: ProjectStats) -> str:
    name_width = max(len("项目"), *(len(item.name) for item in stats_list), len(total.name))
    files_width = max(len("文件数"), *(len(str(item.file_count)) for item in stats_list), len(str(total.file_count)))
    lines_width = max(len("代码行数"), *(len(str(item.line_count)) for item in stats_list), len(str(total.line_count)))

    header = f"{'项目':<{name_width}}  {'文件数':>{files_width}}  {'代码行数':>{lines_width}}"
    divider = "-" * len(header)
    rows = [
        f"{item.name:<{name_width}}  {item.file_count:>{files_width}}  {item.line_count:>{lines_width}}"
        for item in stats_list
    ]
    footer = f"{total.name:<{name_width}}  {total.file_count:>{files_width}}  {total.line_count:>{lines_width}}"
    return "\n".join([header, divider, *rows, divider, footer])


def format_type_table(type_stats: dict[str, FileTypeStats]) -> str:
    if not type_stats:
        return "文件类型  文件数  代码行数\n-----------------\n(无)"

    items = sorted(
        type_stats.items(),
        key=lambda item: (-item[1].line_count, -item[1].file_count, item[0]),
    )
    type_width = max(len("文件类型"), *(len(file_type) for file_type, _ in items))
    files_width = max(len("文件数"), *(len(str(stats.file_count)) for _, stats in items))
    lines_width = max(len("代码行数"), *(len(str(stats.line_count)) for _, stats in items))

    header = f"{'文件类型':<{type_width}}  {'文件数':>{files_width}}  {'代码行数':>{lines_width}}"
    divider = "-" * len(header)
    rows = [
        f"{file_type:<{type_width}}  {stats.file_count:>{files_width}}  {stats.line_count:>{lines_width}}"
        for file_type, stats in items
    ]
    return "\n".join([header, divider, *rows])


def format_markdown_project_table(stats_list: list[ProjectStats], total: ProjectStats) -> str:
    rows = ["| 项目 | 文件数 | 代码行数 |", "| --- | ---: | ---: |"]
    rows.extend(
        f"| {item.name} | {item.file_count} | {item.line_count} |"
        for item in stats_list
    )
    rows.append(f"| {total.name} | {total.file_count} | {total.line_count} |")
    return "\n".join(rows)


def format_markdown_type_table(type_stats: dict[str, FileTypeStats]) -> str:
    rows = ["| 文件类型 | 文件数 | 代码行数 |", "| --- | ---: | ---: |"]
    if not type_stats:
        rows.append("| (无) | 0 | 0 |")
        return "\n".join(rows)

    items = sorted(
        type_stats.items(),
        key=lambda item: (-item[1].line_count, -item[1].file_count, item[0]),
    )
    rows.extend(
        f"| {file_type} | {stats.file_count} | {stats.line_count} |"
        for file_type, stats in items
    )
    return "\n".join(rows)


def build_detailed_report(root: Path, stats_list: list[ProjectStats], total: ProjectStats) -> str:
    sections = [
        "# 代码审计行数统计报告",
        "",
        f"- 统计目录: `{root}`",
        "",
        "## 项目汇总",
        "",
        format_markdown_project_table(stats_list, total),
        "",
        "## 整体文件类型统计",
        "",
        format_markdown_type_table(total.type_stats),
        "",
        "## 项目明细",
        "",
    ]

    for item in stats_list:
        sections.append(f"### {item.name}")
        sections.append("")
        sections.append(f"- 文件数: {item.file_count}")
        sections.append(f"- 代码行数: {item.line_count}")
        sections.append("")
        sections.append("#### 文件类型统计")
        sections.append("")
        sections.append(format_markdown_type_table(item.type_stats))
        sections.append("")

    return "\n".join(sections).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()

    if not root.exists():
        print(f"错误：目录不存在 -> {root}")
        return 1
    if not root.is_dir():
        print(f"错误：输入路径不是目录 -> {root}")
        return 1

    excluded_dirs = set(args.exclude)
    projects = discover_projects(root, excluded_dirs, args.include_root_files)
    if not projects:
        print("没有发现可统计的项目。")
        return 0

    stats_list: list[ProjectStats] = []
    total = ProjectStats(name="TOTAL")

    for project_path in projects:
        project_stats = scan_project(project_path, excluded_dirs)
        if project_path == root:
            project_stats.name = root.name or "__root__"
        stats_list.append(project_stats)
        total.file_count += project_stats.file_count
        total.line_count += project_stats.line_count
        merge_type_stats(total.type_stats, project_stats.type_stats)

    stats_list.sort(key=lambda item: (-item.line_count, item.name.lower()))
    summary = format_table(stats_list, total)
    print(summary)
    print("\n整体文件类型统计:")
    print(format_type_table(total.type_stats))

    report_path = (
        Path(args.report_file).expanduser().resolve()
        if args.report_file
        else Path.cwd() / "audit_line_report.md"
    )
    report_path.write_text(
        build_detailed_report(root, stats_list, total),
        encoding="utf-8",
    )
    print(f"\n详细报告已写入: {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
