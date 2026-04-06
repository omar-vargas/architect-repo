"""
Azure AI Search: endpoint y API key desde .env en la raíz del repo.
Mismas variables que la aplicación principal.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_REPO_ROOT = Path(__file__).resolve().parent.parent


def load_azure_search_from_env() -> tuple[str, str]:
    load_dotenv(_REPO_ROOT / ".env")
    endpoint = (os.getenv("AZURE_SEARCH_ENDPOINT") or "").strip()
    api_key = (os.getenv("AZURE_SEARCH_API_KEY") or "").strip()
    if not endpoint or not api_key:
        raise SystemExit(
            "Faltan AZURE_SEARCH_ENDPOINT y/o AZURE_SEARCH_API_KEY en .env. "
            "Copia .env.example a .env y completa los valores."
        )
    return endpoint, api_key
