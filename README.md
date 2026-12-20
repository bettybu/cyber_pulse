# 🛡️ Cyber Pulse – OSINT & Cyber Daily Feed

[![CI](https://github.com/bettybu/cyber_pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/bettybu/cyber_pulse/actions/workflows/ci.yml)
[![Update OSINT News Daily](https://github.com/bettybu/cyber_pulse/actions/workflows/update_news.yml/badge.svg)](https://github.com/bettybu/cyber_pulse/actions/workflows/update_news.yml)

**Wersja:** 2.1.0 · **Autor:** [@bettybu](https://github.com/bettybu) · **Wersja online (statyczna):** https://bettybu.github.io/cyber_pulse/

> ⚠️ **Projekt demonstracyjny i edukacyjny.** Powstał w ramach zadania „Opcja B – tworzenie aplikacji z wykorzystaniem AI, GitHub, GitHub Actions i Docker”. Nie jest produktem komercyjnym. Aplikacja nie przetwarza danych osobowych, nie wymaga kluczy API ani płatnych usług. Dane w trybie demo (`data/demo_news.json`) są w całości fikcyjne.

## Cel projektu

Celem jest przećwiczenie uproszczonego cyklu życia aplikacji: kod źródłowy → wersjonowanie w Git/GitHub → testy automatyczne → obraz Docker → automatyczny proces CI w GitHub Actions. Punktem wyjścia był mój wcześniejszy skrypt generujący stronę z wiadomościami OSINT. W wersji 2.0 przebudowałam go na aplikację internetową Flask.

## Funkcjonalności

1. **Przegląd wiadomości** z 16 kanałów RSS o cyberbezpieczeństwie i OSINT (w tym 4 polskich, oznaczonych flagą 🇵🇱), posortowanych od najnowszych.
2. **Wyszukiwanie i filtrowanie** po frazie, źródle i języku (PL/EN), z walidacją danych wejściowych. Błędne parametry zwracają czytelny komunikat i kod HTTP 400.
3. **Statystyki**: liczba artykułów z każdego źródła (panel boczny).
4. **API JSON**: `/api/news` (te same filtry co na stronie) oraz `/health` (status i numer wersji).
5. **Tryb demo / live**: `NEWS_MODE=demo` korzysta z fikcyjnych danych (testy, CI, praca offline). W trybie `live`, gdy żaden kanał nie odpowie, aplikacja sama przechodzi na dane demo.
6. **🦋 Posty z mediów społecznościowych** (v2.1): obsługa publicznych kont Bluesky i Mastodon przez ich darmowe kanały RSS, z filtrem „Type: News / Social”. X (Twitter) wymaga płatnego API, dlatego nie jest używany. Posty nie mają tytułu, więc aplikacja tworzy go z początku treści.
7. **❄️ Tryb śniegu** (v2.1): świąteczny przycisk w nagłówku. Wybór jest zapamiętywany w przeglądarce, a osoby z wyłączonymi animacjami w systemie widzą nieruchomy śnieg.
8. **Wersja statyczna na GitHub Pages**, generowana codziennie o 8:00 tym samym szablonem; filtrowanie działa tam w JavaScript.

Bezpieczeństwo: treść z obcych kanałów RSS jest czyszczona z HTML i escapowana przez szablony Jinja (ochrona przed XSS). Linki inne niż `http/https` (np. `javascript:`) są blokowane, a kontener działa jako użytkownik bez uprawnień administratora.

## Zrzut ekranu

![Cyber Pulse – widok główny](docs/screenshot.png)

## Wykorzystane technologie

| Obszar | Technologia |
|---|---|
| Język | Python 3.12 |
| Framework WWW | Flask 3, szablony Jinja2 |
| Serwer w kontenerze | Gunicorn |
| Dane | feedparser, requests (RSS, bez kluczy API) |
| Testy | pytest |
| Konteneryzacja | Docker (`python:3.12-slim`) |
| CI/CD | GitHub Actions |
| Hosting wersji statycznej | GitHub Pages |
| Wsparcie AI | Claude (Anthropic) |

## Wymagania systemowe

- Python 3.10+ (zalecany 3.12) i `pip`
- Git
- Docker Desktop / Docker Engine (do uruchomienia w kontenerze)
- Przeglądarka internetowa; dostęp do internetu tylko w trybie `live`

## Struktura katalogów i plików

```
cyber_pulse/
├── app/
│   ├── __init__.py        # fabryka aplikacji Flask, trasy: /, /api/news, /health
│   ├── __main__.py        # uruchomienie lokalne: python -m app
│   ├── version.py         # numer wersji i autor (jedno źródło prawdy)
│   ├── feeds.py           # pobieranie RSS, czyszczenie tekstu, cache, tryb demo
│   ├── filters.py         # walidacja parametrów i filtrowanie
│   ├── templates/         # szablony Jinja (base, index, error, karta z krówką)
│   └── static/            # style.css, app.js, favicon, grafika
├── data/demo_news.json    # fikcyjne dane demonstracyjne
├── tests/test_app.py      # testy automatyczne (pytest)
├── docs/                  # zrzut ekranu, prompt AI z pierwszej wersji
├── make_site.py           # generator statycznego index.html dla GitHub Pages
├── index.html             # strona GitHub Pages (generowana automatycznie)
├── Dockerfile             # definicja obrazu kontenera
├── .dockerignore          # pliki pomijane przy budowaniu obrazu
├── .gitignore             # pliki pomijane przez Git
├── requirements.txt       # zależności aplikacji
├── requirements-dev.txt   # zależności do testów
├── pytest.ini             # konfiguracja pytest
└── .github/workflows/
    ├── ci.yml             # CI: testy, budowa obrazu, test kontenera curl
    └── update_news.yml    # codzienna aktualizacja strony GitHub Pages
```

## Uruchomienie lokalne

```bash
git clone https://github.com/bettybu/cyber_pulse.git
cd cyber_pulse
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt

python -m app                     # prawdziwe kanały RSS
# lub dane fikcyjne, bez internetu:
# macOS/Linux:  NEWS_MODE=demo python -m app
# PowerShell:   $env:NEWS_MODE="demo"; python -m app
```

Aplikacja działa pod adresem http://127.0.0.1:5000.

## Docker

### Budowanie obrazu

```bash
docker build -t cyber-pulse:v1 .
docker images
```

### Uruchamianie i zatrzymywanie kontenera

```bash
# uruchomienie (aplikacja w kontenerze nasłuchuje na porcie 5000)
docker run -d --name cyber-pulse -p 127.0.0.1:8080:5000 cyber-pulse:v1
# wariant z danymi demo:
# docker run -d --name cyber-pulse -e NEWS_MODE=demo -p 127.0.0.1:8080:5000 cyber-pulse:v1

docker ps                    # lista kontenerów (kolumna STATUS pokazuje też healthcheck)
docker logs cyber-pulse         # logi aplikacji
docker stats --no-stream     # zużycie CPU i pamięci
docker inspect cyber-pulse      # szczegóły konfiguracji

docker stop cyber-pulse         # zatrzymanie
docker rm cyber-pulse           # usunięcie kontenera
```

Adres aplikacji: http://localhost:8080

## GitHub Actions

### `ci.yml` – ciągła integracja

Uruchamia się po każdym `push` do gałęzi `main`, po utworzeniu pull requesta oraz ręcznie (`workflow_dispatch`). Ma minimalne uprawnienia (`contents: read`) i nie publikuje obrazu w żadnym rejestrze.

| Job | Kroki |
|---|---|
| `test` | pobranie kodu → Python 3.12 → instalacja zależności → `pytest` |
| `docker` (startuje tylko, gdy `test` przejdzie) | budowa obrazu → uruchomienie kontenera w trybie demo → sprawdzenie `/health`, `/` i `/api/news` przez `curl` → logi i `docker stats` → podsumowanie w zakładce Summary → sprzątanie |

### `update_news.yml` – codzienna aktualizacja strony

Codziennie ok. 8:00 czasu polskiego pobiera kanały RSS, generuje `index.html` (`make_site.py`) i zapisuje go w repozytorium. Commit ma dopisek `[skip ci]`, żeby nie uruchamiać niepotrzebnie CI.

## Testy automatyczne

```bash
pytest
```

Testy (`tests/test_app.py`) działają na danych demo, bez sieci, i sprawdzają:

- `/health` zwraca status `ok` i numer wersji,
- strona główna pokazuje artykuły, wersję i autora,
- wyszukiwanie frazy, filtr języka i filtr typu (news/social) zwracają właściwe artykuły,
- post bez tytułu dostaje tytuł z treści, a techniczny znacznik Bluesky jest usuwany,
- przycisk trybu śniegu jest na stronie,
- niepoprawne dane wejściowe (nieznane źródło, zły język lub typ, za długa fraza) dają HTTP 400,
- nieistniejąca strona daje HTTP 404,
- czyszczenie HTML, blokada linków `javascript:` oraz escapowanie tytułów (XSS).

## Wykorzystanie AI

- **Wersja 1 (lipiec 2026):** skrypt `make_site.py` generujący statyczną stronę; prompt AI, którego używałam do pisania posta na LinkedIn na podstawie zebranych wiadomości, jest w `docs/ai/`.
- **Wersja 2.0 (grudzień 2026):** z pomocą Claude (Anthropic) przebudowałam projekt na aplikację Flask i przygotowałam testy, `Dockerfile`, `.dockerignore`, workflow `ci.yml` oraz tę dokumentację.
- Każdy wygenerowany fragment przejrzałam i przetestowałam. Przykład poprawki: pierwsza wersja wstawiała tytuły z RSS do HTML bez escapowania (ryzyko XSS) i po cichu ignorowała błędy (`except Exception: pass`). W v2.0 tekst jest escapowany, linki filtrowane, a błędy logowane.

## Identyfikator studenta

GitHub: **[@bettybu](https://github.com/bettybu)**
