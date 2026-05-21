from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class SocialSnapshot:
    platform: str
    status: str
    timestamp_utc: datetime
    followers: float = 0.0
    posts_1h: float = 0.0
    views_1h: float = 0.0
    likes_1h: float = 0.0
    comments_1h: float = 0.0
    mentions_1h: float = 0.0
    engagement_rate: float = 0.0
    source: str | None = None
    source_confidence: float = 1.0
    error: str | None = None
    raw: dict[str, Any] | None = None

    @property
    def engagement_1h(self) -> float:
        return self.likes_1h + self.comments_1h + self.mentions_1h

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["timestamp_utc"] = self.timestamp_utc.isoformat()
        return d


def missing(platform: str, status: str, error: str | None = None) -> SocialSnapshot:
    return SocialSnapshot(platform=platform, status=status, timestamp_utc=datetime.now(timezone.utc), error=error)

