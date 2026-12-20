"""Testy automatyczne aplikacji Cyber Pulse (uruchamiane lokalnie i w GitHub Actions).

Wszystkie testy działają w trybie demo - na fikcyjnych danych, bez dostępu do sieci.
"""

import pytest

from app import create_app
from app.feeds import clean_text, load_demo, safe_link
from app.filters import filter_articles
from app.version import __version__


@pytest.fixture()
def client():
    app = create_app(mode="demo")
    app.config["TESTING"] = True
    return app.test_client()


# --- endpointy HTTP -------------------------------------------------------

def test_health_returns_ok_and_version(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok", "app": "Cyber Pulse", "version": "2.1.0"}


def test_index_shows_articles_version_and_author(client):
    resp = client.get("/")
    body = resp.get_data(as_text=True)
    assert resp.status_code == 200
    assert "SnowCrypt" in body
    assert f"v{__version__}" in body
    assert "@bettybu" in body


def test_search_filters_articles(client):
    data = client.get("/api/news?q=ransomware").get_json()
    assert data["count"] == 1
    assert "SnowCrypt" in data["articles"][0]["title"]


def test_language_filter_returns_only_polish(client):
    data = client.get("/api/news?lang=pl").get_json()
    assert data["count"] == 99
    assert all(a["lang"] == "pl" for a in data["articles"])


# --- walidacja danych wejściowych ----------------------------------------

@pytest.mark.parametrize("query", [
    "source=evil.example",
    "lang=de",
    "kind=tweets",
    "q=" + "a" * 101,
])
def test_invalid_input_returns_400(client, query):
    assert client.get(f"/?{query}").status_code == 400
    assert client.get(f"/api/news?{query}").status_code == 400


def test_unknown_page_returns_404(client):
    assert client.get("/no-such-page").status_code == 404


# --- bezpieczeństwo danych z zewnętrznych kanałów RSS --------------------

def test_clean_text_strips_html_and_limits_length():
    assert clean_text("<p>Hello <b>world</b> &amp; more</p>") == "Hello world & more"
    assert clean_text("x" * 200, limit=10) == "x" * 10 + "..."


def test_unsafe_links_are_blocked():
    assert safe_link("javascript:alert(1)") == "#"
    assert safe_link("https://example.com/a") == "https://example.com/a"


def test_titles_are_html_escaped(client):
    app = client.application
    store = app.config["NEWS_STORE"]
    store.get()
    store._articles[0]["title"] = "<script>alert(1)</script>"
    body = client.get("/").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in body
    assert "&lt;script&gt;" in body


def test_filter_function_combines_conditions():
    articles = load_demo()
    result = filter_articles(articles, q="demo", source="fikcyjny-cert.example", lang="pl")
    assert len(result) == 2


# --- 🦋 posty z mediów społecznościowych (v2.1) ----------------------------

def test_social_filter_returns_only_posts(client):
    data = client.get("/api/news?kind=social").get_json()
    assert data["count"] == 2
    assert all(a["kind"] == "social" for a in data["articles"])


def test_social_post_without_title_gets_title_from_text():
    post = next(a for a in load_demo() if a["kind"] == "social" and a["lang"] == "en")
    assert post["title"].startswith("[DEMO] Quick OSINT tip")
    assert len(post["title"]) <= 93                      # 90 znaków + "..."
    assert "[contains quote post" not in post["summary"]  # znacznik Bluesky usunięty


def test_snow_button_is_on_the_page(client):
    body = client.get("/").get_data(as_text=True)
    assert 'id="snow-toggle"' in body
