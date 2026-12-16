"""Count spending at list prices (TRIAL.md, section 6) and refuse a session past the stop line."""
from __future__ import annotations

# US dollars per million tokens, read from the providers' pricing pages on 2026-12-16.
# Cache writes use the dearest listed rate. sessions.py refuses a context window that could reach
# the dearer prices for requests above 272,000 input tokens.
PRICES = {
    "gpt-6.3-astra": {"input": 8.0, "cached": 0.40, "write": 20.0, "output": 40.0},
    "claude-opus-5-5": {"input": 4.0, "cached": 0.20, "write": 8.0, "output": 20.0},
    "claude-fable-5-2": {"input": 8.0, "cached": 0.20, "write": 16.0, "output": 40.0},
}
STOP_AT = 90.0


def codex_cost(model: str, usage: dict) -> float:
    """Codex's `total_token_usage`: input_tokens includes the cached and cache-write tokens."""
    cached, write = usage["cached_input_tokens"], usage["cache_write_input_tokens"]
    fresh = usage["input_tokens"] - cached - write
    if min(fresh, cached, write, usage["output_tokens"]) < 0:
        raise ValueError(f"impossible token counts: {usage}")
    return _price(model, fresh, cached, write, usage["output_tokens"])


def claude_cost(model: str, usage: dict) -> float:
    """Claude's `usage`: input_tokens excludes cached and cache-write tokens."""
    return _price(model, usage["input_tokens"], usage["cache_read_input_tokens"],
                  usage["cache_creation_input_tokens"], usage["output_tokens"])


def _price(model: str, fresh: int, cached: int, write: int, output: int) -> float:
    price = PRICES[model]
    return (fresh * price["input"] + cached * price["cached"]
            + write * price["write"] + output * price["output"]) / 1_000_000


def may_start(spent: list[float]) -> bool:
    return sum(spent) < STOP_AT


def projection(attempt_costs: list[float], evaluated_costs: list[float]) -> float:
    """Section 5's formula. Each entry is one attempt's, or one evaluated fix's, total."""
    if not attempt_costs or not evaluated_costs:
        raise ValueError("a projection needs at least one attempt and one evaluated fix")
    return (150 * sum(attempt_costs) / len(attempt_costs)
            + 100 * sum(evaluated_costs) / len(evaluated_costs))
