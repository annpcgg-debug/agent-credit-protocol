from __future__ import annotations

import json
from typing import Any, Dict

from .core_types import VerificationResult


def _type_matches(value: Any, expected_type: str) -> bool:
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "null":
        return value is None
    return False


def verify_json_schema(output: str, schema: Dict[str, Any]) -> VerificationResult:
    """
    Minimal deterministic JSON schema verifier.

    This intentionally supports only the subset needed for the PoC:
    - top-level type
    - required keys
    - properties
    - primitive property types
    - enum

    It avoids external dependencies so the protocol demo can run anywhere.
    """
    try:
        data = json.loads(output)
    except json.JSONDecodeError as error:
        return VerificationResult(
            valid=False,
            reason="Output is not valid JSON",
            details={"error": str(error)},
        )

    expected_top_type = schema.get("type")
    if expected_top_type and not _type_matches(data, expected_top_type):
        return VerificationResult(
            valid=False,
            reason=f"Top-level JSON type mismatch: expected {expected_top_type}",
            details={"actual_type": type(data).__name__},
        )

    if isinstance(data, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in data:
                return VerificationResult(
                    valid=False,
                    reason=f"Missing required key: {key}",
                    details={"missing_key": key},
                )

        properties = schema.get("properties", {})
        for key, rules in properties.items():
            if key not in data:
                continue

            expected_type = rules.get("type")
            if expected_type and not _type_matches(data[key], expected_type):
                return VerificationResult(
                    valid=False,
                    reason=f"Type mismatch for key: {key}",
                    details={
                        "key": key,
                        "expected_type": expected_type,
                        "actual_type": type(data[key]).__name__,
                    },
                )

            allowed_values = rules.get("enum")
            if allowed_values is not None and data[key] not in allowed_values:
                return VerificationResult(
                    valid=False,
                    reason=f"Enum mismatch for key: {key}",
                    details={
                        "key": key,
                        "allowed": allowed_values,
                        "actual": data[key],
                    },
                )

    return VerificationResult(
        valid=True,
        reason="Output satisfies JSON schema",
        details={"parsed": data},
    )
