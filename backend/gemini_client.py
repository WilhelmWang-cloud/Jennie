"""Backward-compatible re-exports from backend.ai_client."""

from .ai_client import (
    AIAPIError,
    GeminiAPIError,
    _build_endpoint,
    _build_gemini_endpoint,
    generate_json,
    list_available_models,
    parse_json_payload,
    test_connection,
)

__all__ = [
    "AIAPIError",
    "GeminiAPIError",
    "_build_endpoint",
    "_build_gemini_endpoint",
    "generate_json",
    "list_available_models",
    "parse_json_payload",
    "test_connection",
]
