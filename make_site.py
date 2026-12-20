"""Generuje statyczny index.html dla GitHub Pages (uruchamiany codziennie przez update_news.yml).

Używa tego samego szablonu co aplikacja Flask, więc obie wersje wyglądają identycznie.
Uruchomienie:  python make_site.py            (prawdziwe kanały RSS)
               NEWS_MODE=demo python make_site.py   (fikcyjne dane, bez sieci)
"""

import os
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.feeds import NewsStore
from app.filters import source_stats
from app.version import APP_NAME, GITHUB_URL, GITHUB_USER, REPO_URL, __version__

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "index.html"


def build(output: Path = OUTPUT, mode: str | None = None) -> int:
    store = NewsStore(mode or os.environ.get("NEWS_MODE", "live"), ttl=0)
    articles = store.get()

    env = Environment(
        loader=FileSystemLoader(ROOT / "app" / "templates"),
        autoescape=select_autoescape(["html"]),
    )
    html = env.get_template("index.html").render(
        app_name=APP_NAME,
        version=__version__,
        github_user=GITHUB_USER,
        github_url=GITHUB_URL,
        repo_url=REPO_URL,
        asset=lambda name: f"app/static/{name}",
        static_build=True,
        articles=articles,
        total=len(articles),
        sources=sorted({a["source"] for a in articles}),
        stats=source_stats(articles),
        params={"q": "", "source": "", "lang": "", "kind": ""},
        updated=store.updated,
        mode=store.active_mode,
    )
    output.write_text(html, encoding="utf-8")
    return len(articles)


if __name__ == "__main__":
    n = build()
    print(f"[SUCCESS] {OUTPUT.name} generated with {n} articles")
