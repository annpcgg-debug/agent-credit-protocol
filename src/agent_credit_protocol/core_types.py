from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class VerificationResult:
    valid: bool
    reason: str
    details: Dict[str, Any] = field(default_factory=dict)
