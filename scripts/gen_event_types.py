#!/usr/bin/env python3
"""从 shared/reagent_event_types.json 生成前后端的事件类型常量。

单一事实来源: shared/reagent_event_types.json
生成目标:
    frontend/src/constants/reagentUsage.ts
    backend/constants/event_type.py

用法:
    python scripts/gen_event_types.py           # 重新生成并写入
    python scripts/gen_event_types.py --check   # 只校验是否为最新, 有差异则退出码 1
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "shared" / "reagent_event_types.json"
TS_TARGET = ROOT / "frontend" / "src" / "constants" / "reagentUsage.ts"
PY_TARGET = ROOT / "backend" / "constants" / "event_type.py"

SOURCE_HINT = "AUTO-GENERATED from shared/reagent_event_types.json - DO NOT EDIT."
REGEN_HINT = "Regenerate: python scripts/gen_event_types.py"

PRINT_WIDTH = 100  # 与 .prettierrc.json 的 printWidth 保持一致
NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
REQUIRED_FIELDS = ("code", "name", "text", "tag")

Event = dict[str, Any]


def load_events(path: Path) -> list[Event]:
    """读取并校验事实来源, 任何一处不合法都直接报错而不是生成半截常量。"""
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, list) or not entries:
        raise ValueError("内容必须是非空数组")

    seen_codes: set[int] = set()
    seen_names: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"第 {index} 项不是对象: {entry!r}")
        if missing := [f for f in REQUIRED_FIELDS if f not in entry]:
            raise ValueError(f"第 {index} 项缺少字段: {', '.join(missing)}")
        if not isinstance(entry["code"], int) or isinstance(entry["code"], bool):
            raise ValueError(f"第 {index} 项 code 必须是整数: {entry['code']!r}")
        if not isinstance(entry["name"], str) or not NAME_RE.match(entry["name"]):
            raise ValueError(f"第 {index} 项 name 不是合法常量名: {entry['name']!r}")
        if entry["code"] in seen_codes:
            raise ValueError(f"code 重复: {entry['code']}")
        if entry["name"] in seen_names:
            raise ValueError(f"name 重复: {entry['name']}")
        seen_codes.add(entry["code"])
        seen_names.add(entry["name"])

    return entries


def ts_string(value: str) -> str:
    """按 .prettierrc.json 的 singleQuote 输出 TS 字符串字面量。"""
    escaped = value.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def ts_tag_union(events: list[Event]) -> str:
    """标签联合类型由数据推导, 不在生成器里写死。超宽时按 prettier 的折行形式输出。"""
    tags = list(dict.fromkeys(event["tag"] for event in events))
    inline = "export type EventTagType = " + " | ".join(ts_string(tag) for tag in tags)
    if len(inline) <= PRINT_WIDTH:
        return inline
    return "export type EventTagType =\n" + "\n".join(f"  | {ts_string(tag)}" for tag in tags)


def render_ts(events: list[Event]) -> str:
    lines = [
        f"// {SOURCE_HINT}",
        f"// {REGEN_HINT}",
        "",
        "export enum EventType {",
        *(f"  {event['name']} = {event['code']}," for event in events),
        "}",
        "",
        ts_tag_union(events),
        "",
        "export const EventTypeMap: Record<EventType, { text: string; type: EventTagType }> = {",
        *(
            f"  [EventType.{event['name']}]: "
            f"{{ text: {ts_string(event['text'])}, type: {ts_string(event['tag'])} }},"
            for event in events
        ),
        "}",
        "",
    ]
    return "\n".join(lines)


def render_py(events: list[Event]) -> str:
    lines = [f"# {SOURCE_HINT}", f"# {REGEN_HINT}", ""]
    for event in events:
        note = f"  # {event['note']}" if event.get("note") else ""
        lines.append(f"{event['name']} = {event['code']}{note}")
    lines += ["", "EVENT_TEXT = {"]
    lines += [
        f"    {event['name']}: {json.dumps(event['text'], ensure_ascii=False)}," for event in events
    ]
    lines += ["}", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="生成前后端事件类型常量")
    parser.add_argument("--check", action="store_true", help="只校验生成文件是否为最新, 不写入")
    args = parser.parse_args()

    try:
        events = load_events(SOURCE)
    except (OSError, ValueError) as exc:
        print(f"读取 {SOURCE.relative_to(ROOT)} 失败: {exc}", file=sys.stderr)
        return 1

    targets = [(TS_TARGET, render_ts(events)), (PY_TARGET, render_py(events))]

    if not args.check:
        for path, content in targets:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode("utf-8"))
            print(f"已生成 {path.relative_to(ROOT)}")
        return 0

    stale = [
        path.relative_to(ROOT)
        for path, content in targets
        if not path.exists() or path.read_bytes() != content.encode("utf-8")
    ]
    if stale:
        print("以下文件与 shared/reagent_event_types.json 不一致:", file=sys.stderr)
        for path in stale:
            print(f"  {path}", file=sys.stderr)
        print(f"请运行: python {Path(__file__).resolve().relative_to(ROOT)}", file=sys.stderr)
        return 1

    print("生成文件均为最新")
    return 0


if __name__ == "__main__":
    sys.exit(main())
