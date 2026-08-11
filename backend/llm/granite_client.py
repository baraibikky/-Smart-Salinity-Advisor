"""
backend/llm/granite_client.py
------------------------------
IBM Granite LLM client via watsonx.ai REST API.

Responsibilities:
  - Obtain and cache an IBM IAM Bearer token (refreshed before expiry)
  - POST text-generation requests to watsonx.ai
  - Return generated text; fall back gracefully on any error

Usage:
    from llm.granite_client import GraniteClient
    client = GraniteClient()
    text = client.generate("Explain saline soil to a farmer in 3 sentences.")
"""

from __future__ import annotations

import logging
import time
from typing import Optional

import requests

# Use absolute import so this works whether run directly or as part of the package
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import settings

logger = logging.getLogger(__name__)


class GraniteClient:
    """
    Thin wrapper around IBM watsonx.ai text-generation REST endpoint.

    Token lifecycle
    ---------------
    IBM IAM tokens are valid for ~3600 s.  We re-fetch 5 minutes before
    expiry (i.e. after 3300 s) to avoid using a stale token mid-request.
    """

    _token: Optional[str] = None
    _token_expiry: float = 0.0          # epoch seconds when token expires
    _TOKEN_REFRESH_BUFFER: int = 300    # refresh 5 min early

    def __init__(self) -> None:
        self.model_id = settings.GRANITE_MODEL_ID
        self.project_id = settings.WATSONX_PROJECT_ID
        self.generation_url = settings.watsonx_generation_url
        self.request_timeout = settings.LLM_REQUEST_TIMEOUT

    # ── Token management ──────────────────────────────────────────────────

    def _fetch_token(self) -> str:
        """Exchange the IBM API key for a short-lived IAM Bearer token."""
        resp = requests.post(
            settings.IAM_TOKEN_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={
                "grant_type": "urn:ibm:params:oauth:grant-type:apikey",
                "apikey": settings.IBM_API_KEY,
            },
            timeout=15,
        )
        resp.raise_for_status()
        payload = resp.json()
        token: str = payload["access_token"]
        # IBM tokens include expiration; default to 3600 s if absent
        expires_in: int = payload.get("expires_in", 3600)
        self.__class__._token = token
        self.__class__._token_expiry = time.time() + expires_in
        logger.debug("IBM IAM token refreshed (expires in %s s)", expires_in)
        return token

    def _get_token(self) -> str:
        """Return a valid Bearer token, refreshing if necessary."""
        now = time.time()
        if (
            self.__class__._token is None
            or now >= self.__class__._token_expiry - self._TOKEN_REFRESH_BUFFER
        ):
            self._fetch_token()
        return self.__class__._token  # type: ignore[return-value]

    # ── Text generation ───────────────────────────────────────────────────

    def generate(
        self,
        prompt: str,
        max_new_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
    ) -> str:
        """
        Send a prompt to IBM Granite and return the generated text.

        Falls back to a template message if the API is unreachable or returns
        an error, so the rest of the agent pipeline is never blocked by LLM
        availability.

        Parameters
        ----------
        prompt:          Fully-formed prompt string (no template substitution here).
        max_new_tokens:  Override config default.
        temperature:     Override config default.
        top_p:           Override config default.

        Returns
        -------
        Generated text string, or a fallback string starting with "[FALLBACK]".
        """
        if not settings.is_ibm_configured:
            logger.warning(
                "IBM credentials not configured — returning fallback LLM response."
            )
            return self._fallback_response(prompt)

        payload = {
            "model_id": self.model_id,
            "input": prompt,
            "parameters": {
                "decoding_method": "greedy",
                "max_new_tokens": max_new_tokens or settings.LLM_MAX_NEW_TOKENS,
                "temperature": temperature or settings.LLM_TEMPERATURE,
                "top_p": top_p or settings.LLM_TOP_P,
                "repetition_penalty": 1.05,
            },
            "project_id": self.project_id,
        }

        try:
            token = self._get_token()
            response = requests.post(
                self.generation_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=self.request_timeout,
            )
            response.raise_for_status()
            result = response.json()
            generated_text: str = result["results"][0]["generated_text"].strip()
            logger.debug(
                "Granite generated %d chars for prompt[:80]='%s...'",
                len(generated_text),
                prompt[:80],
            )
            return generated_text

        except requests.exceptions.Timeout:
            logger.error("Granite API request timed out after %s s", self.request_timeout)
            return self._fallback_response(prompt, reason="timeout")

        except requests.exceptions.HTTPError as exc:
            logger.error("Granite API HTTP error: %s", exc)
            return self._fallback_response(prompt, reason=str(exc))

        except requests.exceptions.RequestException as exc:
            logger.error("Granite API connection error: %s", exc)
            return self._fallback_response(prompt, reason=str(exc))

        except (KeyError, IndexError) as exc:
            logger.error("Unexpected Granite response format: %s", exc)
            return self._fallback_response(prompt, reason="unexpected response format")

    # ── Fallback ──────────────────────────────────────────────────────────

    @staticmethod
    def _fallback_response(prompt: str, reason: str = "unavailable") -> str:
        """
        Return a clearly-labelled fallback string.
        The 'llm_fallback: true' flag is set by the calling agent on the
        Cloudant document so the frontend can show the appropriate badge.
        """
        return (
            "[FALLBACK] AI Advisory is temporarily unavailable "
            f"({reason}). "
            "Please consult your local agricultural extension officer or "
            "Krishi Vigyan Kendra for personalised guidance. "
            "Structured recommendations above are rule-based and remain valid."
        )


# ── Module-level singleton ─────────────────────────────────────────────────

_client: Optional[GraniteClient] = None


def get_granite_client() -> GraniteClient:
    """Return the module-level GraniteClient singleton."""
    global _client
    if _client is None:
        _client = GraniteClient()
    return _client
