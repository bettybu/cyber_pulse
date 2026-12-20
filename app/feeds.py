"""Pobieranie i czyszczenie wiadomości z kanałów RSS.

Dwa tryby pracy (zmienna środowiskowa NEWS_MODE):
  * live - pobiera prawdziwe kanały RSS (bez kluczy API),
  * demo - wczytuje fikcyjne dane z data/demo_news.json (testy, CI, praca offline).
W trybie live, gdy żaden kanał nie odpowie, aplikacja przechodzi na dane demo.
"""

from __future__ import annotations

import html
import json
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

log = logging.getLogger(__name__)

FEEDS = [
    {"url": "https://www.bellingcat.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://forensicfocus.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://citizenlab.ca/feed/", "lang": "en", "kind": "news"},
    {"url": "https://thedfirreport.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://feeds.feedburner.com/TheHackersNews", "lang": "en", "kind": "news"},
    {"url": "https://therecord.media/feed/", "lang": "en", "kind": "news"},
    {"url": "https://krebsonsecurity.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://www.darkreading.com/rss.xml", "lang": "en", "kind": "news"},
    {"url": "https://www.securityweek.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://www.cyberscoop.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://www.bleepingcomputer.com/feed/", "lang": "en", "kind": "news"},
    {"url": "https://www.sans.org/rss/dfir.xml", "lang": "en", "kind": "news"},
    {"url": "https://zaufanatrzeciastrona.pl/feed/", "lang": "pl", "kind": "news"},
    {"url": "https://cert.pl/feed/", "lang": "pl", "kind": "news"},
    {"url": "https://sekurak.pl/feed/", "lang": "pl", "kind": "news"},
    {"url": "https://niebezpiecznik.pl/feed/", "lang": "pl", "kind": "news"},
]



def bluesky(handle: str, lang: str = "en") -> dict:
    """Kanał RSS publicznego konta Bluesky - bez logowania i bez klucza API."""
    return {"url": f"https://bsky.app/profile/{handle}/rss", "lang": lang,
            "kind": "social", "name": f"@{handle}"}


def mastodon(instance: str, user: str, lang: str = "en") -> dict:
    """Kanał RSS publicznego konta Mastodon, np. mastodon("infosec.exchange", "nazwa")."""
    return {"url": f"https://{instance}/@{user}.rss", "lang": lang,
            "kind": "social", "name": f"@{user}@{instance}"}


# 🦋 Konta z mediów społecznościowych (v2.1).
# X (Twitter) wymaga płatnego API, więc korzystamy z darmowych RSS Bluesky i Mastodona.
# Kryterium doboru: wyłącznie cyberbezpieczeństwo i OSINT, zero polityki.
# Dopisz zweryfikowane konta, np.:
#   bluesky("nazwa.bsky.social"),
#   mastodon("infosec.exchange", "nazwa"),
SOCIAL_FEEDS: list[dict] = [
    bluesky("shadowserver.bsky.social"),   # The Shadowserver Foundation - skany internetu, botnety, podatne serwery
    bluesky("sansisc.bsky.social"),        # SANS Internet Storm Center - codzienne obserwacje zagrożeń
    bluesky("securityrss.bsky.social"),    # zbiorczy kanał wiadomości o bezpieczeństwie
]

ITEMS_PER_FEED = 2
TITLE_LIMIT = 90
POST_LIMIT = 280
SUMMARY_LIMIT = 150
HTTP_TIMEOUT = 8
CACHE_TTL_SECONDS = 15 * 60
DEMO_FILE = Path(__file__).resolve().parent.parent / "data" / "demo_news.json"

HEADERS = {"User-Agent": "CyberPulse/2.0 (+https://github.com/bettybu/cyber_pulse)"}

_TAG_RE = re.compile(r"<[^>]+>")
_BSKY_EMBED_RE = re.compile(r"\[contains quote post or other embedded content\]")
_WS_RE = re.compile(r"\s+")


def clean_text(raw: str | None, limit: int | None = None) -> str:
    """Usuwa znaczniki HTML i encje, skraca tekst. Escapowanie robi szablon Jinja."""
    if not raw:
        return ""
    text = _TAG_RE.sub(" ", raw)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text).strip()
    if limit and len(text) > limit:
        text = text[:limit].rstrip() + "..."
    return text


def safe_link(url: str | None) -> str:
    """Przepuszcza tylko linki http/https - blokuje np. javascript: z obcego kanału."""
    if not url:
        return "#"
    parsed = urlparse(url.strip())
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return url.strip()
    return "#"


def source_name(url: str) -> str:
    return urlparse(url).netloc.replace("www.", "")


def _entry_date(entry) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        value = getattr(entry, attr, None)
        if value:
            return datetime(*value[:6], tzinfo=timezone.utc)
    return None


def _article(title, link, source, lang, summary, date: datetime | None, kind: str = "news") -> dict:
    if kind == "social":
        # Posty z Bluesky/Mastodona nie mają tytułu - tytułem jest początek treści.
        text = clean_text(_BSKY_EMBED_RE.sub("", summary or ""))
        title_text = clean_text(title) or clean_text(text, TITLE_LIMIT)
        summary_text = clean_text(text, POST_LIMIT)
    else:
        title_text = clean_text(title)
        summary_text = clean_text(summary, SUMMARY_LIMIT)
    return {
        "title": title_text or "(no title)",
        "link": safe_link(link),
        "source": source,
        "lang": lang,
        "kind": kind,
        "summary": summary_text,
        "date": date.strftime("%Y-%m-%d %H:%M") if date else "",
        "_ts": date.timestamp() if date else 0.0,
    }


def _fetch_one(feed: dict) -> list[dict]:
    import feedparser  # import tutaj: tryb demo i testy nie potrzebują sieci
    import requests

    try:
        resp = requests.get(feed["url"], headers=HEADERS, timeout=HTTP_TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as exc:
        log.warning("[SKIP] %s: %s", feed["url"], exc)
        return []

    parsed = feedparser.parse(resp.content)
    name = feed.get("name") or source_name(feed["url"])
    kind = feed.get("kind", "news")
    items = []
    for entry in parsed.entries[:ITEMS_PER_FEED]:
        summary = getattr(entry, "summary", getattr(entry, "description", ""))
        items.append(
            _article(entry.get("title"), entry.get("link"), name, feed["lang"],
                     summary, _entry_date(entry), kind)
        )
    log.info("[OK] %s (%d)", name, len(items))
    return items


def fetch_live(feeds: list[dict] | None = None) -> list[dict]:
    """Pobiera wszystkie kanały równolegle (zamiast 16 x 8 s po kolei)."""
    feeds = feeds if feeds is not None else FEEDS + SOCIAL_FEEDS
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = pool.map(_fetch_one, feeds)
    return sort_articles([a for batch in results for a in batch])


def load_demo(path: Path = DEMO_FILE) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    articles = []
    for item in raw:
        date = datetime.strptime(item["date"], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        articles.append(_article(item.get("title"), item["link"], item["source"],
                                 item["lang"], item["summary"], date, item.get("kind", "news")))
    return sort_articles(articles)


def sort_articles(articles: list[dict]) -> list[dict]:
    return sorted(articles, key=lambda a: a["_ts"], reverse=True)


class NewsStore:
    """Prosta pamięć podręczna, żeby nie pobierać RSS przy każdym odświeżeniu strony."""

    def __init__(self, mode: str = "live", ttl: int = CACHE_TTL_SECONDS):
        self.mode = mode if mode in ("live", "demo") else "live"
        self.ttl = ttl
        self._lock = threading.Lock()
        self._articles: list[dict] = []
        self._fetched_at = 0.0
        self.updated = ""
        self.active_mode = self.mode

    def get(self) -> list[dict]:
        with self._lock:
            if self._articles and time.time() - self._fetched_at < self.ttl:
                return self._articles
            articles, used = self._load()
            self._articles, self.active_mode = articles, used
            self._fetched_at = time.time()
            self.updated = datetime.now().strftime("%Y-%m-%d %H:%M")
            return self._articles

    def _load(self) -> tuple[list[dict], str]:
        if self.mode == "demo":
            return load_demo(), "demo"
        articles = fetch_live()
        if not articles:
            log.warning("Brak danych z kanałów RSS - przełączam na dane demo.")
            return load_demo(), "demo"
        return articles, "live"
