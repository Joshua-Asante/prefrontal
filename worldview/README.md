# Worldview: a Graphiti-style data model for the belief store

**Status: design and prototype, not in use.** Joshua asked for this on 2026-11-19: "We can copy
elements Graphiti's data model into Worldview and tune it in a separate session". The minimum
experiment is still running (T2 dispatched at run ledger seq 29 and not closed; the T3 pack is in
PR #15). Its belief code, `experiments/min-experiment/minexp/beliefs.py`, is unchanged. This
package neither imports the harness nor is imported by it. Wiring it in waits for Joshua's ruling
(question 1 below).

Code: [`model.py`](model.py). Tests: [`tests/worldview/test_model.py`](../tests/worldview/test_model.py).

## What was copied, checked against the source

Read from `getzep/graphiti` `main` at `4ef979c` (graphiti-core 0.31.2), files
`graphiti_core/edges.py`, `nodes.py` and `utils/maintenance/edge_operations.py`. Only the data
model was copied. Nothing from Graphiti is run or installed.

| Graphiti (`EntityEdge`) | What it means there | Here (`Belief`) |
| --- | --- | --- |
| `fact` | the fact's text | `claim`, returned word for word |
| `name` | relation type | none yet: the belief `id` carries its pattern (question 4) |
| `group_id` | partition of the graph | `scope`, exact match as today |
| `episodes` | ids of the episodes that produced the edge | `evidence` (episode ids), resolved to ledger seqs by `provenance()` |
| `created_at` | when the graph recorded it | `recorded_seq`: seq of `belief_proposed` |
| `expired_at` | when the graph marked it invalidated | `expired_seq`: seq of `belief_superseded` or `belief_retired` |
| `valid_at` | when the fact became true | `valid_from`, stated by a person, never inferred |
| `invalid_at` | when it stopped being true | `valid_until`, stated by the operator when ending it |
| `reference_time` | the source episode's timestamp | not copied: an episode is already a ledger seq |
| `attributes` + Pydantic edge types | typed fields per edge type | strict per-entry-kind schemas (question 3) |

The 2026-11-19 research note listed three time fields. The source has four: valid time
(`valid_at`, `invalid_at`) and transaction time (`created_at`, `expired_at`). Both axes are
kept. Transaction time uses the ledger `seq`, not a wall clock: the ledger is hash-chained and
append-only, so its seq is a clock nobody can backdate. A belief also gets `standing_seq`, the
seq at which it became standing, because promotion is a separate act here.

Graphiti invalidates automatically: `resolve_edge_contradictions` sets the old edge's
`invalid_at` to the new edge's `valid_at` and its `expired_at` to now, after an LLM has judged
the two edges to contradict each other. Here that judgment may only write
`supersession_proposed`, which changes no status.

## Ledger entry kinds

Every transition is one entry in the run ledger, so replaying the ledger is the only way to get
state. Bodies are strict: a missing required field, an unknown field or a wrong type stops
replay with `WorldviewError`. Nothing is skipped.

| Kind | Body (optional fields in brackets) | Who | Exists today? |
| --- | --- | --- | --- |
| `belief_proposed` | `id, scope, claim, evidence, reopening [by, valid_from]` | anyone (consolidation today) | yes, same body |
| `belief_promoted` | `id, by, simulated [valid_from]` | operator | yes, same body |
| `belief_superseded` | `id, successor, by, simulated [valid_until, proposal_seq]` | operator | new |
| `belief_retired` | `id, by, simulated [valid_until, reason]` | operator | read by `beliefs.state`, written by nothing |
| `supersession_proposed` | `id, successor, by, reason` | anyone, e.g. a contradiction check | new |
| `supersession_rejected` | `proposal_seq, by, simulated [reason]` | operator | new |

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
  so no seq has both standing or neither standing. The successor must be in the same scope.
- A supersession proposal is `pending` until the operator rules on it. It becomes `accepted`
  when a `belief_superseded` cites its seq, `rejected` on `supersession_rejected`, or `moot` if
  either belief ends some other way.
- Repeat proposals keep their present behaviour: a second `belief_proposed` with the same id
  is refused, as `beliefs.propose` refuses it.

## Retrieval API (all pure; this module writes nothing)

| Call | Answers |
| --- | --- |
| `replay(entries, as_of_seq=n)` | every belief as the store held it after entry `n` |
| `standing(entries, scope, as_of_seq=n)` | what was standing in `scope` after entry `n`, in order of standing. With no `n` it matches `beliefs.retrieve` |
| `seq_at_commit(entries, repo, commit, ledger_path)` | the `n` for a commit: the last seq of the ledger as committed there. It checks that this ledger is a prefix of the current one, by hash, and raises if not |
| `true_on(entries, scope, day, as_of_seq=n)` | valid time: what the store (as of `n`) holds was true on `day`. Beliefs with no stated `valid_from` are left out |
| `proposals(entries, as_of_seq=n)` | supersession proposals and their rulings |
| `history(entries, id)` | every entry naming the belief, word for word |
| `provenance(entries, id)` | evidence episode id → seq of its `episode` entry (`None` if absent) |
| `check_next(entries, kind, body)` | raises unless appending this entry would replay cleanly. Call it before `ledger.append` |

The case this is aimed at: `task/t2` was built from a superseded table (seq 25). With the
table and its replacement held as beliefs, `standing(entries, scope)` returns only the
replacement, and `standing(entries, scope, as_of_seq=seq_at_commit(..., <commit the session
started from>, ...))` shows what that session could have known. It cannot show what the session
actually read: that needs the brief's `beliefs_shown`, which the harness already records.

## Proposed, not done: matching fields in `docs/rulings.md`

Rulings are operator-stated beliefs: each is promoted when recorded, and "Superseded by seq 31"
is a supersession. To make the log answer "what was in force as of seq N", the table could gain
three columns: **Recorded** (seq or commit), **Valid from** (date) and **Superseded by** (row or
seq; empty while it is in force). The "superseded" marking already in the row text would then
live in a column instead. This changes a file that `tests/test_rulings_log.py` checks: the test
reads exactly three cells per row. It is left for Joshua to decide (question 5).

## Open questions for Joshua

1. **Wiring.** Should this replace `minexp/beliefs.py`'s `state`/`retrieve` once the experiment
   closes, or should it wait for the pilot (goal 4)? Until he rules, nothing calls it.
2. **Valid time.** Keep `valid_from`/`valid_until` (dates, stated by a person), or keep only
   transaction time (seq/commit)? The seq-25 failure is a transaction-time question. Valid time
   is there because Graphiti has it.
3. **Pydantic.** Graphiti's typed schemas are Pydantic models. CI installs only pytest, so this
   uses stdlib dataclasses and hand-written strict schemas. Is adding Pydantic as a dependency
   wanted?
4. **Belief types.** Should beliefs have Graphiti-style named types (e.g. `operator-ruling`,
   `passes-checks-fails-followups`) with typed attributes per type? Today the type is only a
   prefix of the id.
5. **Rulings log fields.** Add the three columns above to `docs/rulings.md` and its test?
6. **Cross-scope supersession.** It is refused here (the successor must share the old belief's
   scope). Should a ruling be able to replace one in another scope?
7. **Who may propose a supersession.** Anyone may, with a stated `reason`. Should an LLM
   contradiction check be allowed to write these, or only a person or consolidation?
