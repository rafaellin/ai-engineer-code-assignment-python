"""Strategy implementations for address validation."""

from app.services.strategies.base import AddressValidationStrategy
from app.services.strategies.rule_based import RuleBasedStrategy
from app.services.strategies.ner_based import NERBasedStrategy
from app.services.strategies.llm_based import LLMBasedStrategy

_STRATEGIES: dict[str, AddressValidationStrategy] = {
    "rule": RuleBasedStrategy(),
    "ner": NERBasedStrategy(),
    "llm": LLMBasedStrategy(),
}


def get_strategy(name: str) -> AddressValidationStrategy:
    """Return the strategy instance identified by *name*."""
    if name not in _STRATEGIES:
        raise ValueError(
            f"Unknown strategy '{name}'. Available: {', '.join(_STRATEGIES)}"
        )
    return _STRATEGIES[name]


__all__ = [
    "AddressValidationStrategy",
    "RuleBasedStrategy",
    "NERBasedStrategy",
    "LLMBasedStrategy",
    "get_strategy",
]
