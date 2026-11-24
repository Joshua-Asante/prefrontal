# Worldview: a Graphiti-style data model for the belief store

**Status: design and prototype, not in use yet.** Joshua asked for
this on 2026-11-19: "We can copy elements Graphiti's data model into Worldview and tune it in a
separate session". On the same day he ruled on its open questions ([below](#joshuas-rulings-2026-11-19)).
His first ruling made wiring wait for the pilot. On 2026-11-22 he lifted that wait
([docs/goals.md](../docs/goals.md), goal 4): Worldview enters through Attention's stale-context
slice, which counts as goal 4's build, so it still waits on goal 1's report and on goal 7,
including P4. Until then `experiments/min-experiment/minexp/beliefs.py` is unchanged. This package does not
import the harness, and the harness does not import it.

Code: [`model.py`](model.py). Tests: [`tests/worldview/test_model.py`](../tests/worldview/test_model.py).

## What was copied, checked against the source

Read from `getzep/graphiti` `main` at `4ef979c` (graphiti-core 0.31.2), files
`graphiti_core/edges.py`, `nodes.py` and `utils/maintenance/edge_operations.py`. Only the data
model was copied. Nothing from Graphiti is run or installed.

| Graphiti (`EntityEdge`) | What it means there | Here (`Belief`) |
| --- | --- | --- |
| `fact` | the fact's text | `claim`, returned word for word |
| `name` | relation type | none: named types wait until a belief needs its own field |
| `group_id` | partition of the graph | `scope`, exact match as today |
| `episodes` | ids of the episodes that produced the edge | `evidence` (episode ids), resolved to ledger seqs by `provenance()` |
| `created_at` | when the graph recorded it | `recorded_seq`: seq of `belief_proposed` |
| `expired_at` | when the graph marked it invalidated | `expired_seq`: seq of `belief_superseded` or `belief_retired` |
| `valid_at`, `invalid_at` | when the fact held in the world | **dropped** (ruling 2) |
| `reference_time` | the source episode's timestamp | not copied: an episode is already a ledger seq |
| `attributes` + Pydantic edge types | typed fields per edge type | strict per-entry-kind schemas, stdlib only (ruling 3) |

The source has four time fields: valid time (`valid_at`, `invalid_at`) and transaction time
(`created_at`, `expired_at`). The research note listed only three. Only transaction time is kept,
and it uses the ledger `seq` rather than a wall clock. The ledger is hash-chained and append-only,
so its seq is a clock nobody can backdate; a date a person states is checked by nothing. A belief
also gets `standing_seq`, because promotion is a separate act here.

Graphiti invalidates automatically: `resolve_edge_contradictions` sets the old edge's
`invalid_at` to the new edge's `valid_at` and its `expired_at` to now, once an LLM has judged
that the two contradict. Here such a judgment could only write `supersession_proposed`, which
changes no status. No contradiction check is built (ruling 7).

## Ledger entry kinds

Every transition is one entry in the run ledger, and state comes only from replaying the
ledger. Bodies are strict: a missing required field, an unknown field or a wrong type stops
replay with `WorldviewError`. Nothing is skipped.

| Kind | Body (optional fields in brackets) | Who | Exists today? |
| --- | --- | --- | --- |
| `belief_proposed` | `id, scope, claim, evidence, reopening [by]` | anyone (consolidation today) | yes, same body |
| `belief_promoted` | `id, by, simulated` | operator | yes, same body |
| `belief_superseded` | `id, successor, by, simulated [proposal_seq]` | operator | new |
| `belief_retired` | `id, by, simulated [reason]` | operator | read by `beliefs.state`, written by nothing |
| `supersession_proposed` | `id, successor, by, reason` | anyone | new |
| `supersession_rejected` | `proposal_seq, by, simulated [reason]` | operator | new |

`by` on `belief_proposed` (`proposed_by`) already separates the operator's rulings from
consolidated beliefs, so there are no named belief types yet (ruling 4).

## States and transitions

| From | Entry | To |
| --- | --- | --- |
| (none) | `belief_proposed` | `candidate` |
| `candidate` | `belief_promoted` (operator) | `standing` |
| `candidate` | named as `successor` in `belief_superseded` (operator) | `standing` |
| `standing` | `belief_superseded` (operator) | `superseded` |
| `candidate` or `standing` | `belief_retired` (operator) | `retired` |

- `candidate`, `standing` and `retired` are today's three states, with the same meaning.
  `superseded` is new, and it is terminal like `retired`. A belief that should come back gets a
  new id, so the old one's history stays as it was.
- `belief_superseded` ends the old belief and makes the successor standing **in one entry**,
  so no seq has both standing or neither standing.
- The successor must be in the same scope (ruling 6). Retrieval matches scope exactly, so a
  cross-scope replacement would leave the old scope with nothing standing. A ruling that does
  span scopes retires the old belief, with a `reason` naming the new one, and promotes the new
  one in its own scope.
- A supersession proposal stays `pending` until the operator rules. It becomes `accepted` when a
  `belief_superseded` cites its seq, `rejected` on `supersession_rejected`, or `moot` if either
  belief ends some other way.
- A second `belief_proposed` with the same id is refused, as `beliefs.propose` refuses it.

## Retrieval API (all pure; this module writes nothing)

| Call | Answers |
| --- | --- |
| `replay(entries, as_of_seq=n)` | every belief as the store held it after entry `n` |
| `standing(entries, scope, as_of_seq=n)` | what was standing in `scope` after entry `n`, in the order they became standing. With no `n` it matches `beliefs.retrieve` |
| `seq_at_commit(entries, repo, commit, ledger_path)` | the `n` for a commit: the last seq of the ledger as committed there. Every committed entry must equal the current checked entry at the same seq, and the committed `.head` anchor must name the last one; otherwise it raises |
| `proposals(entries, as_of_seq=n)` | supersession proposals and their rulings |
| `history(entries, id)` | every entry naming the belief, word for word |
| `provenance(entries, id)` | evidence episode id → seq of its latest `episode` entry before the proposal, the run consolidation read (`None` if absent) |
| `check_next(entries, kind, body)` | raises unless appending this entry would replay cleanly. Call it before `ledger.append` |

The case this is aimed at: `task/t2` was built from a superseded table (seq 25). With the
table and its replacement held as beliefs, `standing(entries, scope)` returns only the
replacement. `standing(entries, scope, as_of_seq=seq_at_commit(..., <commit the session started
from>, ...))` shows what that session could have known. What it actually read needs the brief's
`beliefs_shown`, which the harness already records.

## The rulings log

`docs/rulings.md` has a fourth column, **Superseded by**. It holds the successor row's
"Recorded in" cell exactly, or `—`. `tests/test_rulings_log.py` checks three things: the
reference names exactly one other row; that row is newer (above it, since the log is newest
first); and no ruling marks a supersession in free text instead (ruling 5). "Recorded in" already
existed, and "Valid from" fell away with ruling 2.

Limit: a successor recorded in a file that several rows cite (such as `docs/goals.md`) cannot
be named uniquely by that cell. The test then fails rather than guess. No such supersession
exists yet.

## Joshua's rulings, 2026-11-19

His answer to this design's seven open questions, verbatim:

1. Wiring: wait for the pilot.
   * Goal 4 already decides which experiment parts graduate, after goal 1’s report.
   * The real ledger has no belief entries, so Worldview has no evidence of its own yet.
   * Swapping code inside a closed experiment’s harness gains nothing and muddies its record.
   * If the goal 2 calibration test reuses the harness, the swap could happen before that registration is written.
2. Valid time: drop it and keep only seq and commit.
   * The dates are stated by a person with nothing checking them, while the seq is hash-chained.
   * It is cheap to add back: the fields are optional, so old entries would still replay.
   * The one real use I can see is auditing work done between a ruling being said and being recorded, which is the gap behind the seq-25 failure. If that audit is ever wanted, restore the fields then.
3. Pydantic: no.
   * The hand-written schema check is about 25 lines and already refuses unknown fields and wrong types.
   * A new dependency also widens the environment the trusted controller must pin (plan 2, question 4).
   * Revisit only if plan 1 picks a schema library for acceptance packages; then use the same one here.
4. Named belief types: not yet.
   * Only two consolidation patterns exist, and `proposed_by` already separates the operator’s rulings from consolidated beliefs.
   * Add types when a belief first needs a field the others don’t have.
5. Rulings columns: yes, but only “Superseded by”.
   * The table already has “Recorded in”, and “Valid from” falls away with question 2.
   * One new column lets the test check that every superseded row names a successor that exists. Today that marking is free text in the row.
6. Cross-scope supersession: keep refusing.
   * Retrieval matches scope exactly, so a cross-scope replacement would leave the old scope with nothing standing.
   * The one real supersession so far (seq 31 replacing part of seq 30) is same-scope.
   * A ruling that does span scopes can retire the old belief, with a reason naming the new one, and promote the new one in its own scope.
7. AI contradiction check: don’t build it yet.
   * The design is safe, because a proposal changes no status.

Ruling 1 was lifted on 2026-11-22 (goal 4 in [docs/goals.md](../docs/goals.md)); the others
stand. No question is left open. Valid time comes back only if the audit in ruling 2 is wanted. A
schema library comes in only if plan 1 picks one (ruling 3).
