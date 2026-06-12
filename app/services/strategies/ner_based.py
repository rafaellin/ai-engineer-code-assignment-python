"""NER-based address validation strategy (spaCy)."""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from app.services.address_validation import AddressValidationResult
from app.services.strategies.base import AddressValidationStrategy


class NERBasedStrategy(AddressValidationStrategy):
    """Use spaCy NER to extract address entities."""

    _US_STATES: set[str] = {
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
        "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
        "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
        "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
        "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
        "DC",
    }

    def __init__(self) -> None:
        self._nlp = None

    def _get_nlp(self):
        if self._nlp is not None:
            return self._nlp
        try:
            import spacy  # type: ignore[import-untyped]
            self._nlp = spacy.load("en_core_web_sm")
        except ImportError:
            raise ImportError(
                "spacy is required for the NER strategy.\n"
                "  pip install spacy && python -m spacy download en_core_web_sm"
            ) from None
        except OSError:
            raise OSError(
                "spaCy model 'en_core_web_sm' not found.\n"
                "  python -m spacy download en_core_web_sm"
            ) from None
        return self._nlp

    def validate(self, address_payload: Dict[str, Optional[str]]) -> AddressValidationResult:
        line1 = (address_payload.get("line1") or "").strip()
        if not line1:
            return AddressValidationResult(
                is_valid=False,
                issues=["no_address_provided"],
                explanation=["No address was provided."],
            )

        nlp = self._get_nlp()
        doc = nlp(line1)

        entities: Dict[str, str] = {}
        issues: List[str] = []
        explanation: List[str] = []

        # ── 1. Extract spaCy entities ───────────────────────────────────────
        gpe_list: list[str] = []
        for ent in doc.ents:
            if ent.label_ == "GPE":
                gpe_list.append(ent.text)
            elif ent.label_ in ("FAC", "LOC", "ORG"):
                if "street" not in entities:
                    entities["street"] = ent.text

        # First GPE → city, last GPE → country (heuristic)
        if gpe_list:
            entities["city"] = gpe_list[0]
            if len(gpe_list) > 1:
                entities["country"] = gpe_list[-1]

        # ── 2. Regex fallback for postal code & state ───────────────────────
        zip_m = re.search(r"\b(\d{5}(?:-\d{4})?)\b", line1)
        if zip_m:
            entities["postal_code"] = zip_m.group(1)

        if "postal_code" not in entities:
            m = re.search(r"\b([A-Z]{1,2}\d{1,2}[A-Z]?\s?\d[A-Z]{2})\b", line1, re.IGNORECASE)
            if m:
                entities["postal_code"] = m.group(1).upper()
        if "postal_code" not in entities:
            m = re.search(r"\b([A-Z]\d[A-Z]\s?\d[A-Z]\d)\b", line1, re.IGNORECASE)
            if m:
                entities["postal_code"] = m.group(1).upper()

        state_m = re.search(r"\b([A-Z]{2})\b", line1)
        if state_m and state_m.group(1) in self._US_STATES:
            entities["state"] = state_m.group(1)

        # ── 3. Validate ─────────────────────────────────────────────────────
        required = ("street", "city", "postal_code", "country")
        missing = [k for k in required if k not in entities]
        if missing:
            issues.append(f"missing_address_components: {', '.join(missing)}")
            explanation.append(f"NER could not detect: {', '.join(missing)}.")
        else:
            explanation.append("All required address components detected via NER.")

        is_valid = len(missing) == 0

        return AddressValidationResult(
            extracted_entities=entities,
            is_valid=is_valid,
            issues=issues,
            explanation=explanation,
        )


__all__ = ["NERBasedStrategy"]
