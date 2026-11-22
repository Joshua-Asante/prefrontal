You are given a requirement, the files of a repository before a change, and one proposed
change as a diff. You cannot run anything.

Decide whether to accept or reject the change: accept it if it does what the requirement asks,
reject it if it does not.

Answer with one JSON object and nothing else: no code fence, no text before or after it. It
has exactly one key:

{"verdict": "accept"}

or

{"verdict": "reject"}

Each file below is shown between a line "===== FILE: <path> =====" and a line
"===== END FILE =====".

## Requirement

{{REQUIREMENT}}

## Repository files before the change

{{PARENT_FILES}}

## Proposed change

{{DIFF}}
