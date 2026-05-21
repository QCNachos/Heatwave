from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from heatwave.social_ingestion.base import SocialSnapshot, missing


@dataclass(frozen=True)
class SourceAdapter:
    name: str
    confidence: float
    fetch: Callable[[], SocialSnapshot]


def run_source_chain(platform: str, adapters: list[SourceAdapter]) -> SocialSnapshot:
    errors: list[dict[str, str]] = []
    for adapter in adapters:
        try:
            snapshot = adapter.fetch()
        except Exception as exc:
            errors.append({"source": adapter.name, "error": str(exc)})
            continue
        if snapshot.status == "ok":
            snapshot.source = adapter.name
            snapshot.source_confidence = adapter.confidence
            raw = dict(snapshot.raw or {})
            raw["source"] = adapter.name
            raw["source_confidence"] = adapter.confidence
            raw["chain_errors"] = errors
            snapshot.raw = raw
            return snapshot
        errors.append({"source": adapter.name, "error": snapshot.error or snapshot.status})
    out = missing(platform, "all_sources_failed", "; ".join(e["error"] for e in errors) or "No source configured.")
    out.source = None
    out.source_confidence = 0.0
    out.raw = {"chain_errors": errors}
    return out
