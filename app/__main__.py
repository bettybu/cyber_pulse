"""Uruchomienie lokalne: python -m app  (serwer deweloperski Flask, port 5000)."""

import os

from . import create_app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    create_app().run(host="127.0.0.1", port=port, debug=False)
