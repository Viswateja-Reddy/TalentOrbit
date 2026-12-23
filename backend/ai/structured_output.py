"""Helpers for Groq-compatible strict JSON Schema generation."""

from typing import Any

from pydantic import BaseModel


def _enforce_strict_schema(node: Any) -> Any:
    """Recursively ensure every object schema has ``additionalProperties: false``
    and lists all properties in ``required`` for Groq strict JSON mode.
    """
    if isinstance(node, dict):
        result: dict[str, Any] = {}
        for key, value in node.items():
            if key == "default":
                continue
            result[key] = _enforce_strict_schema(value)

        if result.get("type") == "object" and "properties" in result:
            result["additionalProperties"] = False
            result["required"] = list(result["properties"].keys())
        return result
    if isinstance(node, list):
        return [_enforce_strict_schema(item) for item in node]
    return node


def build_strict_json_schema(model_cls: type[BaseModel], schema_name: str) -> dict[str, Any]:
    """Return an OpenAI/Groq-compatible strict ``response_format`` dict."""
    raw_schema = model_cls.model_json_schema()
    strict_schema = _enforce_strict_schema(raw_schema)
    return {
        "type": "json_schema",
        "json_schema": {
            "name": schema_name,
            "strict": True,
            "schema": strict_schema,
        },
    }
