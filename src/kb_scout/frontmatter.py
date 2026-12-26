"""Frontmatter parsers for two formats:

1. YAML frontmatter (kb-scout native): ``---\\nkey: value\\n---\\n`` at the top of the file.
2. Secondbrain inline metadata: ``As of: ... · Sources: ... · Keywords: ...`` at the end of a section.

Deliberately dependency-free.
"""
from __future__ import annotations

import re
from typing import Any

_FM = re.compile(r"^---\n(.*?)\n---\n?", re.DOTALL)
_SB_META = re.compile(
    r"(?im)^\s*As of:?\s*(.+?)(?:\s*·\s*Sources:?\s*(.+?))?(?:\s*·\s*Keywords:?\s*(.+?))?\s*$"
)


def parse(text: str) -> tuple[dict[str, Any], str]:
    """Return (frontmatter dict, body). Tries YAML first, then secondbrain inline."""
    if "\r\n" in text:
        text = text.replace("\r\n", "\n")
    # 1. YAML frontmatter
    m = _FM.match(text)
    if m:
        raw, body = m.group(1), text[m.end():]
        data: dict[str, Any] = {}
        key: str | None = None
        for line in raw.splitlines():
            if not line.strip():
                continue
            if line.lstrip().startswith("- ") and key:
                val = line.lstrip()[2:].strip()
                if not isinstance(data.get(key), list):
                    data[key] = []
                data[key].append(val)
                continue
            if ":" in line:
                key, val = line.split(":", 1)
                key, val = key.strip(), val.strip()
                if val.startswith("[") and val.endswith("]"):
                    data[key] = [v.strip().strip("\"'") for v in val[1:-1].split(",") if v.strip()]
                else:
                    data[key] = val.strip("\"'")
        return data, body
    # 2. Secondbrain inline metadata (no YAML frontmatter)
    # Extract "As of:", "Sources:", "Keywords:" from the last lines
    data = {}
    lines = text.splitlines()
    # Search from the end for metadata lines
    for i in range(len(lines) - 1, -1, -1):
        line = lines[i].strip()
        if not line:
            continue
        # Match "As of: ... · Sources: ... · Keywords: ..."
        m = _SB_META.match(line)
        if m:
            as_of = m.group(1).strip() if m.group(1) else ""
            sources = m.group(2).strip() if m.group(2) else ""
            keywords = m.group(3).strip() if m.group(3) else ""
            if as_of:
                data["as_of"] = as_of.split("·")[0].strip()
            if sources:
                data["sources"] = [s.strip() for s in sources.split(",") if s.strip()]
            if keywords:
                data["keywords"] = [k.strip() for k in keywords.split(",") if k.strip()]
            # Remove the metadata line from body
            body = "\n".join(lines[:i] + lines[i+1:]).rstrip()
            return data, body
        # Also handle standalone "As of:" without ·
        if line.lower().startswith("as of:"):
            data["as_of"] = line.split(":", 1)[1].strip()
            body = "\n".join(lines[:i] + lines[i+1:]).rstrip()
            return data, body
        # Stop searching after 5 non-empty lines from the end
        if i < len(lines) - 6:
            break
    return {}, text


def as_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)]
