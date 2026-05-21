from __future__ import annotations

import html
import re


def compact_number(value: str | None) -> float:
    if not value:
        return 0.0
    s = value.strip().replace(",", "").replace(" ", "")
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)([kKmMbB]?)", s)
    if not match:
        return 0.0
    num = float(match.group(1))
    suffix = match.group(2).lower()
    if suffix == "k":
        num *= 1_000
    elif suffix == "m":
        num *= 1_000_000
    elif suffix == "b":
        num *= 1_000_000_000
    return num


def meta_content(markup: str, property_name: str) -> str | None:
    pattern = rf'<meta[^>]+(?:property|name)=["\']{re.escape(property_name)}["\'][^>]+content=["\']([^"\']+)["\']'
    match = re.search(pattern, markup, flags=re.I)
    if not match:
        pattern = rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(property_name)}["\']'
        match = re.search(pattern, markup, flags=re.I)
    return html.unescape(match.group(1)) if match else None


def unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out
