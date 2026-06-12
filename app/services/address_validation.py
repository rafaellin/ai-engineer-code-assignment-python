"""Facade — exposes validate_address_format() and the result type.

Strategy implementations live in ``app.services.strategies.*``.
Switch strategies by changing the ``ADDRESS_VALIDATION_STRATEGY`` constant.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


# ═══════════════════════════════════════════════════════════════════════════════
#  Shared model
# ═══════════════════════════════════════════════════════════════════════════════

@dataclass
class AddressValidationResult:
    """NER-inspired summary of an address validation attempt.

    Attributes:
        extracted_entities: Canonical address components detected by the validator.
        is_valid: Flag indicating whether the address meets the minimum formatting rules.
        issues: Machine-readable list of validation issue codes/descriptions.
        explanation: Human-friendly sentences that describe the findings.
    """

    extracted_entities: Dict[str, str] = field(default_factory=dict)
    is_valid: bool = False
    issues: List[str] = field(default_factory=list)
    explanation: List[str] = field(default_factory=list)


# ═══════════════════════════════════════════════════════════════════════════════
#  Strategy selection — switch between "rule", "ner", or "llm"
# ═══════════════════════════════════════════════════════════════════════════════

ADDRESS_VALIDATION_STRATEGY: str = "rule"


# ═══════════════════════════════════════════════════════════════════════════════
#  Public API
# ═══════════════════════════════════════════════════════════════════════════════

def validate_address_format(address_payload: Dict[str, Optional[str]]) -> AddressValidationResult:
    """Analyze the normalized address payload and extract structured signals.

    Delegates to the strategy selected via the ``ADDRESS_VALIDATION_STRATEGY``
    module-level constant.

    Args:
        address_payload: Address dictionary emitted by the normalization step.

    Returns:
        AddressValidationResult describing detected entities and format problems.
    """
    # Lazy import to avoid circular dependency:
    # address_validation → strategies → base → address_validation
    from app.services.strategies import get_strategy  # noqa: PLC0415

    return get_strategy(ADDRESS_VALIDATION_STRATEGY).validate(address_payload)


__all__ = [
    "AddressValidationResult",
    "validate_address_format",
    "ADDRESS_VALIDATION_STRATEGY",
]
