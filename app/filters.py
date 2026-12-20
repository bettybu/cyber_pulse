"""Walidacja parametrów z formularza i filtrowanie listy artykułów."""

from __future__ import annotations

from collections import Counter

MAX_QUERY_LEN = 100
ALLOWED_LANGS = ("", "pl", "en")
ALLOWED_KINDS = ("", "news", "social")


class ValidationError(ValueError):
    """Niepoprawne dane wejściowe od użytkownika (odpowiedź HTTP 400)."""


def validate_params(args, known_sources: set[str]) -> dict:
    query = (args.get("q") or "").strip()
    source = (args.get("source") or "").strip()
    lang = (args.get("lang") or "").strip().lower()
    kind = (args.get("kind") or "").strip().lower()

    if len(query) > MAX_QUERY_LEN:
        raise ValidationError(f"Search phrase can be at most {MAX_QUERY_LEN} characters long.")
    if source and source not in known_sources:
        raise ValidationError(f"Unknown source: {source!r}.")
    if lang not in ALLOWED_LANGS:
        raise ValidationError("Parameter lang accepts only: pl, en.")
    if kind not in ALLOWED_KINDS:
        raise ValidationError("Parameter kind accepts only: news, social.")
    return {"q": query, "source": source, "lang": lang, "kind": kind}


def filter_articles(articles: list[dict], q: str = "", source: str = "", lang: str = "",
                    kind: str = "") -> list[dict]:
    needle = q.casefold()
    result = []
    for art in articles:
        if source and art["source"] != source:
            continue
        if lang and art["lang"] != lang:
            continue
        if kind and art["kind"] != kind:
            continue
        if needle and needle not in f"{art['title']} {art['summary']}".casefold():
            continue
        result.append(art)
    return result


def source_stats(articles: list[dict]) -> list[tuple[str, int]]:
    """Liczba artykułów na źródło, od największej."""
    return Counter(a["source"] for a in articles).most_common()
