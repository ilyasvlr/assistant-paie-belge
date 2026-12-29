"""Réglages, modifiables par variables d'environnement."""

import os
from pathlib import Path

INDEX_PATH = Path(os.getenv("INDEX_PATH", "index.db"))

# Tout service compatible OpenAI convient. Par défaut : Ollama, sur cette machine.
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://127.0.0.1:11434/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "assistant-paie-belge")
