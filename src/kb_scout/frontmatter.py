"""Minimal YAML frontmatter parser (subset: scalars, inline lists, block lists).

Deliberately dependency-free: the KB format is a small, predictable subset so that a
hand-rolled parser is both faster to start (no PyYAML import) and sufficient.
"""
from __future__ import annotations

import re
from typing import Any

_FM = re.compile(r"^---\n(.*?)\n---\n?", re.DOTALL)


def parse(text: str) -> tuple[dict[str, Any], str]:
    """Return (frontmatter dict, body). No frontmatter -> ({}, text)."""
    if "\r\n" in text:
        text = text.replace("\r\n", "\n")
    m = _FM.match(text)
    if not m:
        # Secondbrain format: inline metadata "As of: ... Sources: ... Keywords: ..."
        data = {}
        keywords = set()
        as_of = None
        for line in text.splitlines():
            m2 = re.search(r'As of:?\s*(\d{4}-\d{2}(?:-\d{2})?)', line, re.IGNORECASE)
            if m2:
                as_of = m2.group(1)
            m3 = re.search(r'Keywords:?\s*(.+)', line, re.IGNORECASE)
            if m3:
                for kw in m3.group(1).split(','):
                    kw = kw.strip().strip('·').strip()
                    if kw:
                        keywords.add(kw.lower())
        if as_of or keywords:
            data["as_of"] = as_of or ""
            data["keywords"] = sorted(keywords)
            return data, text
        return {}, text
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


def as_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)]
