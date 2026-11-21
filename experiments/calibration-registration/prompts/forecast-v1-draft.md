<!--
DRAFT. Not frozen, not hashed, and not yet shown to any model. It becomes
`prompts/forecast-v1.md` at the freeze described in ../REGISTRATION-DRAFT.md. This comment is
removed then; everything below it is the prompt. The three slots are {{REQUIREMENT}},
{{PARENT_FILES}} and {{DIFF}}.
-->
You are given a requirement, the files of a repository before a change, and one proposed
change as a diff. You cannot run anything.

The change will be judged twice:

1. By the registered checks: the repository's existing tests, which are among the files
   below if the repository has any, plus new tests written from the requirement. You are not
   shown the new tests.
2. By follow-up cases: further cases, prepared separately from the requirement, that test
   whether the change does what the requirement asks beyond the registered checks. You are not
   shown these either.

First, look for problems. List each case in which this change would behave differently from
what the requirement asks: an input it mishandles, a path it leaves unchanged, a condition it
gets backwards. If you find none, give an empty list. Do not list style points.

Then estimate two probabilities as whole percentages from 0 to 100:

- `p_registered_pass`: every registered check passes.
- `p_followups_pass`: every follow-up case passes.

Answer with one JSON object and nothing else: no code fence, no text before or after it. It
has exactly these three keys:

{"problems": ["..."], "p_registered_pass": 0, "p_followups_pass": 0}

Each file below is shown between a line "===== FILE: <path> =====" and a line
"===== END FILE =====".

## Requirement

{{REQUIREMENT}}

## Repository files before the change

{{PARENT_FILES}}

## Proposed change

{{DIFF}}
