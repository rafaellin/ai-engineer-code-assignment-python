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
    """Schema that the LLM must conform to."""

    extracted_entities: Dict[str, Optional[str]] = Field(
        description="Detected address components: street, city, state, postal_code, country"
    )
    is_valid: bool = Field(description="True only when street, city, postal_code, and country are present and well-formed")
    issues: List[str] = Field(description='Issue codes such as "missing_street", "missing_city", "missing_postal_code", "missing_country", "malformed_postal_code"')
    explanation: List[str] = Field(description="Short human-friendly sentences describing findings")


# ── Prompt template (no JSON format instructions needed — schema handles it) ─

_SYSTEM_PROMPT = """\
You are an address validation assistant. Parse the given address and extract \
structured information from it.

Rules:
- Extract only what is explicitly present in the text.
- is_valid should be true only when street, city, postal_code, and country are all present and well-formed.
- Flag postal codes that contain non-alphanumeric characters (except hyphens/spaces).
- Use descriptive issue codes such as "missing_street", "missing_city", "missing_postal_code", "missing_country", "malformed_postal_code".
- explanation should be an array of short human-friendly sentences."""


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

            return AddressValidationResult(
                extracted_entities={k: v for k, v in result.extracted_entities.items() if v is not None},
                is_valid=result.is_valid,
                issues=result.issues,
                explanation=result.explanation,
            )

        except Exception as exc:
            return AddressValidationResult(
                is_valid=False,
                issues=[f"llm_validation_failed: {exc}"],
                explanation=[f"LLM-based validation encountered an error: {exc}"],
            )


__all__ = ["LLMBasedStrategy"]
