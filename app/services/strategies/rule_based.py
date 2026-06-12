"""Rule-based address validation strategy (regex / heuristics)."""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from app.services.address_validation import AddressValidationResult
from app.services.strategies.base import AddressValidationStrategy


class RuleBasedStrategy(AddressValidationStrategy):
    """Parse address using regex patterns and heuristics."""

    US_STATES: set[str] = {
        "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
        "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
        "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
        "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
        "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY",
        "DC",
        # Canadian provinces
        "AB", "BC", "MB", "NB", "NL", "NS", "NT", "NU", "ON", "PE",
        "QC", "SK", "YT",
    }

    COUNTRIES: set[str] = {
        "usa", "united states", "united states of america", "us", "u.s.", "u.s.a.",
        "canada", "ca",
        "uk", "united kingdom", "england", "great britain", "u.k.",
        "australia", "au",
        "germany", "de", "france", "fr", "japan", "jp", "china", "cn",
        "india", "in", "brazil", "br", "mexico", "mx",
    }

    _RE_ZIP_US = re.compile(r"\b(\d{5}(?:-\d{4})?)\b")
    _RE_ZIP_UK = re.compile(r"\b([A-Z]{1,2}\d{1,2}[A-Z]?\s?\d[A-Z]{2})\b", re.IGNORECASE)
    _RE_ZIP_CA = re.compile(r"\b([A-Z]\d[A-Z]\s?\d[A-Z]\d)\b", re.IGNORECASE)

    def validate(self, address_payload: Dict[str, Optional[str]]) -> AddressValidationResult:  # noqa: PLR0912, PLR0915
        line1 = (address_payload.get("line1") or "").strip()
        if not line1:
            return AddressValidationResult(
                is_valid=False,
                issues=["no_address_provided"],
                explanation=["No address was provided."],
            )

        entities: Dict[str, str] = {}
        issues: List[str] = []
        explanation: List[str] = []

        # ── 1. Extract postal code ──────────────────────────────────────────
        pc = self._find_postal_code(line1)
        if pc:
            entities["postal_code"] = pc

        # ── 2. Split by comma and walk backwards ────────────────────────────
        parts = [p.strip() for p in line1.split(",")]

        # ── 3. Country (rightmost matching part) ────────────────────────────
        country_idx = None
        for i in range(len(parts) - 1, -1, -1):
            if parts[i].strip().lower() in self.COUNTRIES:
                entities["country"] = parts[i].strip()
                country_idx = i
                break
        if country_idx is not None:
            parts = parts[:country_idx]

        # ── 4. State (now the rightmost US-state-like part) ─────────────────
        state_idx = None
        for i in range(len(parts) - 1, -1, -1):
            cleaned = parts[i].strip().rstrip(".")
            # "State ZIP" combined — US format
            m = re.match(r"^([A-Za-z]{2})\s+(\d{5}(?:-\d{4})?)$", cleaned)
            if not m:
                # "State PostalCode" combined — Canada format (e.g. "ON M5A 1A1")
                m = re.match(r"^([A-Za-z]{2})\s+([A-Z]\d[A-Z]\s?\d[A-Z]\d)$", cleaned, re.IGNORECASE)
            if m and m.group(1).upper() in self.US_STATES:
                entities["state"] = m.group(1).upper()
                if "postal_code" not in entities:
                    entities["postal_code"] = m.group(2).upper()
                state_idx = i
                break
            if cleaned.upper() in self.US_STATES:
                entities["state"] = cleaned.upper()
                state_idx = i
                break
        if state_idx is not None:
            parts = parts[:state_idx]

        # ── 5. Remaining parts → street, city ──────────────────────────────
        if len(parts) >= 2:
            entities["street"] = parts[0].strip()
            entities["city"] = parts[1].strip()
        elif len(parts) == 1:
            entities["street"] = parts[0].strip()

        # ── 6. Validate required components ─────────────────────────────────
        required = ("street", "city", "postal_code", "country")
        missing = [k for k in required if k not in entities]
        for field in missing:
            issues.append(f"missing_{field}")
            explanation.append(f"{field.replace('_', ' ').title()} is missing from the address.")

        # ── 7. Validate postal-code format ──────────────────────────────────
        if "postal_code" in entities:
            pc_val = entities["postal_code"]
            if not self._is_valid_postal_format(pc_val):
                issues.append("malformed_postal_code")
                explanation.append(f"Postal code '{pc_val}' appears malformed.")

        is_valid = "malformed_postal_code" not in issues and len(missing) == 0

        return AddressValidationResult(
            extracted_entities=entities,
            is_valid=is_valid,
            issues=issues,
            explanation=explanation,
        )

    # ------------------------------------------------------------------

    def _find_postal_code(self, text: str) -> Optional[str]:
        m = self._RE_ZIP_US.search(text)
        if m:
            return m.group(1)
        m = self._RE_ZIP_UK.search(text)
        if m:
            return m.group(1).upper()
        m = self._RE_ZIP_CA.search(text)
        if m:
            return m.group(1).upper()
        return None

    @staticmethod
    def _is_valid_postal_format(pc: str) -> bool:
        if re.fullmatch(r"\d{5}(-\d{4})?", pc):
            return True
        if re.fullmatch(r"[A-Z]{1,2}\d{1,2}[A-Z]?\s?\d[A-Z]{2}", pc, re.IGNORECASE):
            return True
        if re.fullmatch(r"[A-Z]\d[A-Z]\s?\d[A-Z]\d", pc, re.IGNORECASE):
            return True
        return False


__all__ = ["RuleBasedStrategy"]
