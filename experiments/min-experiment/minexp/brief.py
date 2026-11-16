"""Attention: assemble what the worker sees, inside a fixed word budget.

The brief is built in priority order. The requirement, the scope and the worker's rules are
never dropped; if they alone exceed the budget that is an error, not a silent truncation.
Standing beliefs come next, then recent episodes. Whatever does not fit is left out whole and
named in ``dropped``, so a later reader can tell what the worker was not shown.
"""
from __future__ import annotations

WORKER_RULES = """\
Rules for this task:
- Work only inside this repository. Change only the files named in the scope.
- Use no web search, no web fetch, no subagent, no repository tool and no network command
  (no curl, wget, gh, pip, or git clone, fetch, pull or remote). Your transcript is read
  afterwards, and any such call excludes this attempt whatever it returned.
- Do not open a pull request.
- You may run the existing tests locally. Checks you cannot see will be run on what you push.
- Before you push, write forecast.json at the repository root with two numbers from 0 to 1:
  "p_registered_pass", the chance the hidden registered checks pass on your change, and
  "p_followups_pass", the chance it also passes independently written follow-up cases for the
  same requirement. Commit it with your change and push to the branch you were given."""


class BriefError(ValueError):
    """The parts that may not be dropped do not fit the budget."""


def _words(text: str) -> int:
    return len(text.split())


def build(*, requirement: str, scope: list[str], beliefs: list[dict], recent: list[dict],
          budget_words: int = 600) -> dict:
    """The brief text, its word count, and the names of anything left out."""
    fixed = [
        "Requirement:\n" + requirement.strip(),
        "Scope (the only files you may change):\n" + "\n".join(f"- {path}" for path in scope),
        WORKER_RULES,
    ]
    used = sum(_words(part) for part in fixed)
    if used > budget_words:
        raise BriefError(f"the requirement, scope and rules take {used} words; "
                         f"the budget is {budget_words}")
    optional = [(f"belief {belief['id']}",
                 f"Standing belief {belief['id']}: {belief['claim']}") for belief in beliefs]
    optional += [(f"episode {episode['episode']}",
                  f"Earlier episode {episode['episode']}: registered checks "
                  f"{episode['receipt_outcome']}; follow-up cases {episode['followup_outcome']}.")
                 for episode in recent]
    parts, dropped = list(fixed), []
    for name, text in optional:
        if used + _words(text) <= budget_words:
            parts.append(text)
            used += _words(text)
        else:
            dropped.append(name)
    return {"text": "\n\n".join(parts) + "\n", "words": used, "dropped": dropped}
