"""Abstract base class for address validation strategies."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Optional

from app.services.address_validation import AddressValidationResult


class AddressValidationStrategy(ABC):
    """Base class for address validation strategies."""

    @abstractmethod
    def validate(self, address_payload: Dict[str, Optional[str]]) -> AddressValidationResult:
        ...


__all__ = ["AddressValidationStrategy"]
