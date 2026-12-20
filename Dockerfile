# Oficjalny, lekki obraz bazowy Pythona (wariant slim = mniejszy rozmiar).
FROM python:3.12-slim

# Bez plików .pyc i bez buforowania logów (od razu widać je w `docker logs`).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NEWS_MODE=live

WORKDIR /app

# Najpierw same zależności - ta warstwa trafia do cache i nie buduje się od nowa
# przy każdej zmianie kodu.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Kod aplikacji i dane demo.
COPY app/ ./app/
COPY data/ ./data/

# Użytkownik bez uprawnień administratora.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 5000

# Docker sam sprawdza, czy aplikacja odpowiada (w obrazie slim nie ma curl).
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=4)" || exit 1

# Produkcyjny serwer WSGI zamiast serwera deweloperskiego Flask.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--worker-class", "gthread", "--threads", "4", "--timeout", "60", "--access-logfile", "-", "app:create_app()"]
