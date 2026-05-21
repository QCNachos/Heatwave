from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CreatorConfig:
    symbol: str
    name: str
    instagram: str | None = None
    x: str | None = None
    tiktok: str | None = None
    youtube_channel_id: str | None = None
    youtube_handle: str | None = None
    tier: str = "Creator"

    def platforms_configured(self) -> list[str]:
        out: list[str] = []
        if self.instagram:
            out.append("instagram")
        if self.x:
            out.append("x")
        if self.tiktok:
            out.append("tiktok")
        if self.youtube_channel_id or self.youtube_handle:
            out.append("youtube")
        return out

    def has_any_source(self) -> bool:
        return bool(self.platforms_configured())


CREATORS: list[CreatorConfig] = [
    CreatorConfig("RAIN", "Sophie Rain", "sophieraiin", "sophieraiin", "sophiaraiin", youtube_handle="@SophieRain", tier="Icon"),
    CreatorConfig("ALIX", "Alix Earle", "alix_earle", "alixearle", "alixearle", youtube_handle="@AlixEarle", tier="Prime"),
    CreatorConfig("BRECKIE", "Breckie Hill", "breckiehill", "breckiehill", "breckiehill", youtube_handle="@breckiehill", tier="Breakout"),
    CreatorConfig("LIVVY", "Livvy Dunne", "livvydunne", "livvydunne", "livvy", youtube_handle="@livvy", tier="Prime"),
    CreatorConfig("CORINNA", "Corinna Kopf", "corinnakopf", "corinnakopf", "corinnakopf", youtube_handle="@CorinnaKopf", tier="Prime"),
    CreatorConfig("NARA", "Nara Smith", "naraaziza", "naraaziza", "naraazizasmith", youtube_handle="@narasmith", tier="Rising"),
    CreatorConfig("ADIN", "Adin Ross", "adinross", "adinross", "adinross", youtube_handle="@AdinRoss", tier="Icon"),
    CreatorConfig("MIKAYLA", "Mikayla", "mikaylajmakeup", "mikaylajmakeup", "mikaylajmakeup", youtube_handle="@MikaylaJMakeup", tier="Experimental"),
    CreatorConfig("CHARLI", "Charli D'Amelio", "charlidamelio", "charlidamelio", "charlidamelio", youtube_handle="@charlidamelio", tier="Icon"),
    CreatorConfig("ADDISON", "Addison Rae", "addisonraee", "whoisaddison", "addisonre", youtube_handle="@AddisonRae", tier="Icon"),
    CreatorConfig("MRBEAST", "MrBeast", "mrbeast", "mrbeast", "mrbeast", youtube_handle="@MrBeast", tier="Icon"),
    CreatorConfig("KAI", "Kai Cenat", "kaicenat", "kaicenat", "kaicenat", youtube_handle="@KaiCenat", tier="Icon"),
    CreatorConfig("ISHOW", "IShowSpeed", "ishowspeed", "ishowspeedsui", "ishowspeed", youtube_handle="@IShowSpeed", tier="Icon"),
    CreatorConfig("EMMA", "Emma Chamberlain", "emmachamberlain", "emmachamberlain", "emmachamberlain", youtube_handle="@emmachamberlain", tier="Prime"),
    CreatorConfig("LOGAN", "Logan Paul", "loganpaul", "loganpaul", "loganpaul", youtube_handle="@LoganPaul", tier="Prime"),
    CreatorConfig("JAKE", "Jake Paul", "jakepaul", "jakepaul", "jakepaul", youtube_handle="@jakepaul", tier="Prime"),
    CreatorConfig("BELLA", "Bella Poarch", "bellapoarch", "bellapoarch", "bellapoarch", youtube_handle="@bellapoarch", tier="Prime"),
    CreatorConfig("DIXIE", "Dixie D'Amelio", "dixiedamelio", "dixiedamelio", "dixiedamelio", youtube_handle="@dixiedamelio", tier="Prime"),
    CreatorConfig("KSI", "KSI", "ksi", "ksi", "ksiofficial", youtube_handle="@ksi", tier="Prime"),
    CreatorConfig("DUKE", "Duke Dennis", "dukedennis", "dukedennis", "dukedennis", youtube_handle="@DukeDennis", tier="Breakout"),
]


def get_creator(symbol: str) -> CreatorConfig | None:
    sym = symbol.upper()
    return next((c for c in CREATORS if c.symbol == sym), None)


def all_creators() -> list[CreatorConfig]:
    return CREATORS.copy()
