"""Gemini API client wrapper for structured JSON responses."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


class AIEngineError(Exception):
    """Raised when the Gemini API call fails or returns invalid data."""


class AIEngine:
    def __init__(self, api_key: str | None = None, model: str = DEFAULT_MODEL) -> None:
        key = api_key or os.getenv("GEMINI_API_KEY")
        if not key:
            raise AIEngineError(
                "GEMINI_API_KEY introuvable. Créez un fichier .env à la racine avec votre clé API."
            )
        self.client = genai.Client(
            api_key=key,
            http_options=types.HttpOptions(timeout=20_000),
        )
        self.model = model

    def generate_structured(
        self,
        user_prompt: str,
        system_prompt: str,
        response_schema: dict[str, Any],
        temperature: float = 0.2,
    ) -> dict[str, Any]:
        """Call Gemini and return a parsed JSON dictionary matching response_schema."""
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=temperature,
                ),
            )
        except Exception as exc:
            raise AIEngineError(f"Erreur lors de l'appel à l'API Gemini : {exc}") from exc

        if not response.text:
            raise AIEngineError("Réponse vide reçue de l'API Gemini.")

        try:
            return json.loads(response.text)
        except json.JSONDecodeError as exc:
            raise AIEngineError(f"JSON invalide retourné par Gemini : {exc}") from exc