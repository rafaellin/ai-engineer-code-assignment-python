"""LLM-based address validation strategy (LangChain + OpenAI) using structured output."""

from __future__ import annotations

import os
from typing import Dict, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from app.services.address_validation import AddressValidationResult
from app.services.strategies.base import AddressValidationStrategy


# ── Pydantic model for structured LLM output ────────────────────────────────

class _LLMAddressOutput(BaseModel):
    """Raw address components extracted by the LLM."""

    street: Optional[str] = Field(None, description="Street address, e.g. '742 Evergreen Terrace'")
    city: Optional[str] = Field(None, description="City or locality, e.g. 'Springfield'")
    state: Optional[str] = Field(None, description="State, province, or region, e.g. 'IL'")
    postal_code: Optional[str] = Field(None, description="Postal / ZIP code, e.g. '62704'")
    postal_code_is_valid: bool = Field(False, description="Whether the postal code matches the expected format for its country")
    country: Optional[str] = Field(None, description="Country, e.g. 'USA'")


# ── Prompt template (schema handles the output structure) ─

_SYSTEM_PROMPT = """\
You are an address validation assistant. Parse the given address and extract \
each component. Only record what is explicitly present in the text; leave \
fields as null when a component is not mentioned or malformed."""


# ── Strategy ────────────────────────────────────────────────────────────────

class LLMBasedStrategy(AddressValidationStrategy):
    """Use an LLM to parse and validate the address (via structured output)."""

    def validate(self, address_payload: Dict[str, Optional[str]]) -> AddressValidationResult:
        line1 = (address_payload.get("line1") or "").strip()
        if not line1:
            return AddressValidationResult(
                is_valid=False,
                issues=["no_address_provided"],
                explanation=["No address was provided."],
            )

        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", _SYSTEM_PROMPT),
                ("human", "Address: {address_text}"),
            ])

            model_name = os.getenv("CHAT_INGEST_MODEL", "gpt-4o-mini")
            temperature = float(os.getenv("CHAT_INGEST_TEMPERATURE", "0"))
            llm = ChatOpenAI(model=model_name, temperature=temperature)  # type: ignore[call-overload]
            structured_llm = llm.with_structured_output(_LLMAddressOutput)

            chain = prompt | structured_llm
            result: _LLMAddressOutput = chain.invoke({"address_text": line1})  # type: ignore[assignment]

            entities = result.model_dump(exclude_none=True)
            required = ("street", "city", "state", "postal_code", "country")
            missing = [k for k in required if k not in entities]

            issues: list[str] = []
            explanation: list[str] = []
            for field in missing:
                issues.append(f"missing_{field}")
                explanation.append(f"{field.replace('_', ' ').title()} is missing from the address.")

            if "postal_code" in entities and not result.postal_code_is_valid:
                issues.append("malformed_postal_code")
                explanation.append(f"Postal code '{entities['postal_code']}' appears malformed.")

            is_valid = "malformed_postal_code" not in issues and len(missing) == 0

            return AddressValidationResult(
                extracted_entities=entities,
                is_valid=is_valid,
                issues=issues,
                explanation=explanation,
            )

        except Exception as exc:
            return AddressValidationResult(
                is_valid=False,
                issues=[f"llm_validation_failed: {exc}"],
                explanation=[f"LLM-based validation encountered an error: {exc}"],
            )


__all__ = ["LLMBasedStrategy"]
