"""Cyber Pulse - aplikacja Flask z przeglądem wiadomości OSINT i cyberbezpieczeństwa."""

from __future__ import annotations

import logging
import os

from flask import Flask, jsonify, render_template, request, url_for

from .feeds import NewsStore
from .filters import ValidationError, filter_articles, source_stats, validate_params
from .version import APP_NAME, GITHUB_URL, GITHUB_USER, REPO_URL, __version__

PUBLIC_FIELDS = ("title", "link", "source", "lang", "kind", "summary", "date")


def create_app(mode: str | None = None) -> Flask:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app = Flask(__name__)
    store = NewsStore(mode or os.environ.get("NEWS_MODE", "live"))
    app.config["NEWS_STORE"] = store

    @app.context_processor
    def inject_meta():
        return {
            "app_name": APP_NAME,
            "version": __version__,
            "github_user": GITHUB_USER,
            "github_url": GITHUB_URL,
            "repo_url": REPO_URL,
            "asset": lambda name: url_for("static", filename=name),
            "static_build": False,
        }

    @app.get("/")
    def index():
        articles = store.get()
        sources = sorted({a["source"] for a in articles})
        try:
            params = validate_params(request.args, set(sources))
        except ValidationError as exc:
            return render_template("error.html", message=str(exc)), 400
        shown = filter_articles(articles, **params)
        return render_template(
            "index.html",
            articles=shown,
            total=len(articles),
            sources=sources,
            stats=source_stats(articles),
            params=params,
            updated=store.updated,
            mode=store.active_mode,
        )

    @app.get("/api/news")
    def api_news():
        articles = store.get()
        try:
            params = validate_params(request.args, {a["source"] for a in articles})
        except ValidationError as exc:
            return jsonify(error=str(exc)), 400
        shown = filter_articles(articles, **params)
        return jsonify(
            count=len(shown),
            mode=store.active_mode,
            updated=store.updated,
            articles=[{k: a[k] for k in PUBLIC_FIELDS} for a in shown],
        )

    @app.get("/health")
    def health():
        return jsonify(status="ok", app=APP_NAME, version=__version__)

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", message="Page not found."), 404

    @app.errorhandler(500)
    def server_error(_):
        return render_template("error.html", message="Internal application error."), 500

    return app
