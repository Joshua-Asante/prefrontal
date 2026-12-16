# Decision experiment engine, with DataDecide as its first application

**Status: on hold.** On 2026-12-16 Joshua added goal 8, a ten-bug advance-checks trial, and put
this plan on hold: "Approve the 10-bug trial and put DataDecide on hold" (`docs/rulings.md:25` and
`docs/goals.md`, goal 8, on `origin/main` at `a764771`). While the hold stands nothing here is put
to him for a ruling, built or started. The goal this plan proposes is therefore drafted as goal 9,
the next free number on that date; it takes whatever number is free if he lifts the hold.

Plan for Joshua's ruling, 2026-12-14. Plan only: it authorises, builds, spends, downloads and
starts nothing. Repository claims were read from `origin/main` at
`6c88017b792ae5181c5e6cb711e1d63b9e3f148c`. Where a claim comes only from a reader report in the
planning scratchpad (`understand.json`) and was not re-read, the text says so. All simulation
numbers are **synthetic**: invented parameters, no DataDecide data (appendix A). This document
states no DataDecide 1B outcome, ranking, winner or aggregate decision-accuracy figure. None was
read to write it, and none may be added before the reveal. This revision answers four adversarial
reviews; appendix B gives the disposition of every finding.

---

## 1. Summary

**Action needed from Joshua: none while the hold stands.** If he lifts it, the first ask is
decisions 1-6 (batch G0, section 13); nothing is built, spent, downloaded or started before that.

**Proposed.** A small stdlib-only engine, `decengine/` (about 1,300 lines of code and 1,300 of
tests), plus a DataDecide application (about 950 and 800). It runs one registered experiment from
four inputs: objective, decision-time evidence, permissible actions, independently measured
outcome. It freezes the registration, seeds the design from a value no builder controls, sends
agent arms through one tool-free transport, records each recommendation before Joshua sees it,
times his minutes in a console, keeps 1B values out of existence until his last decision, and
applies registered tests.

**DataDecide run.** 60 decisions in 30 matched pairs; the two members of a pair share no recipe.
Each decision picks 1 of 4 recipes under opaque labels from evidence up to 150M; the
single-scale rule's pick is the marked default. Arms 1, 2 and 4 decide all 60. Joshua decides
each pair once per arm: one member reviewing the ordinary-AI recommendation (arm 3), the other the
Prefrontal one (arm 5).

**What it can show (synthetic).** The registered attention rule detects a 30% cut in his minutes
with power 0.44-0.83, depending on timing noise; a 20% cut, 0.24-0.49. Quality differences between
arms 5 and 3 show only when large; the harm guard catches a clearly harmful arm 5 in 0.35-0.39 of
worlds. His review's value is reported as counts; when it helps needs a later, larger experiment.

**What it cannot test.** Executed or precommitted decisiveness in his sense, or consequence:
nothing is carried out and nothing is at stake.

**Cost (estimates).** 42-63 Claude and 19-30 Codex hours; $27-60 of model calls; 430-1,050
of his minutes, 240-720 on the decisions.

**The repository is public.** What of his timing and reasons reaches `main` is decision 18.

---

## 2. Scope and authority

**Mission and principle.** The mission is "to improve the quality of consequential decisions over
time while reducing the human attention required to make and execute them" (`docs/goals.md:39-41`).
The governing principle: "Prefrontal should be judged by whether it helps its operator make better
decisions, execute them more consistently, and require progressively less supervision to do so."
and "Every proposed capability should eventually demonstrate which of these outcomes it improves
and at what cost." (`docs/goals.md:70-73`). This run maps to the first and third: regret measures
better decisions; review minutes and value of review measure supervision. It cannot test "execute
more consistently" (section 5). `AGENTS.md:3` on `main` still carries the older mission; the update
is on an unmerged branch, so `docs/goals.md` is the source cited here.

**What this plan authorises: nothing.** The latest ruling says "Documentation only." and "No
additional implementation, spending or experiment starts are authorized by this ruling."
(`docs/goals.md:96-99`; `docs/rulings.md:29`). Joshua "alone sets scope, approves acceptance
packages, rules and holds spend" (`AGENTS.md:18-19`). Changing goals "needs an operator ruling,
recorded in rulings.md in the same pull request" (`docs/goals.md:31-33`). At `6c88017`, `git grep -i datadecide
origin/main` returned nothing, and no goal in the table at `docs/goals.md:113-121` covers an
experiment engine.

**The repository is public** (`gh repo view --json visibility` returned `"PUBLIC"` for
`Joshua-Asante/prefrontal`, 2026-12-14). Anything merged to `main`, and any PR diff or comment, is
readable by anyone. Section 3.12 and decision 18 cover what that means for his data.

**The new goal (draft for his edit, decision 1).**

> **Goal 9. Decision experiment engine; first application DataDecide.**
> - *Decides:* on one class of choose-one research decisions that are not carried out and carry no
>   stakes, whether the Prefrontal protocol reviewed by Joshua (arm 5) is not detectably worse than
>   the existing workflow (arm 3) on regret and cuts his review minutes; and, by the registered
>   action table (section 6), which follows: register a selective-supervision experiment, offer one
>   bounded extension, or stop the arm-5 path. It does not test executed or precommitted
>   decisiveness, or consequence.
> - *Done check:* the counted run is frozen with his words; all 60 decisions per agent arm and all
>   60 human decisions are recorded or closed by the registered deadline; outcomes are derived only
>   after the final ledger head is posted; the report gives each registered measure's verdict, with
>   its n, under the frozen rule; and Codex re-derives every registered number from the raw files
>   by its own script.
> - *Fail rule:* if the integration rehearsal does not pass after 3 repair rounds, or the freeze
>   pull request has not merged 8 weeks after the G0 ruling's date in `docs/rulings.md`, stop and
>   report what broke. A counted run that ends "instrument unfit" or with a stop rule fired is
>   reported as it stands. Nothing is re-run with changed evidence, prompts or thresholds; a new
>   test is a new registration.
> - *Order:* runs alongside goals 2 and 7. It does not use goal 4's build slot.

**Rulings and approvals, each in his words and each recorded as a `docs/rulings.md` row in the PR
that acts on it** (`docs/rulings.md:9-13`): G0 scope (decisions 1-6); G0b design, before any code
that depends on it (decisions 7-18); G1 model, key arrangement, arm 2's author and schema reads (decisions 19-21); G2a
registration approval, the scoped key and instrument spend; G2b the named download; G2c the counted start and cap;
G3 the action on the result. Section 8 places each.

**What this plan preserves.**

| Item | How it is preserved | Basis |
| --- | --- | --- |
| Goal 2 and its draft registration | No file under `experiments/calibration-registration/` changes. Patterns are copied, not edited. `minexp/ledger.py` is imported unchanged, so goal 2's hash pin holds. The recommended arm 4 has no probability forecast (decision 3), so goal 9 neither absorbs nor presumes Prediction. | `docs/goals.md:75-76, 141, 149-150`; `score.py:423` (`DEPENDENCIES` pins `minexp/ledger.py`); `score.py:50` (`REQUIRED_FROZEN`) |
| Goal 4 and its slice | Not used, not extended. Arm 4 is a separately ruled artifact (decision 3). No Worldview wiring, no Attention faculty. The plan lives outside `docs/plans/`, which holds goal 4's numbered build order. | `docs/goals.md:97-98, 222-223`; `worldview/README.md:7-10`; `docs/plans/README.md:1-3` |
| Goal 7 and boundary-eval | Plan, scratch repos and the unmerged results branch untouched. Its minutes rule is copied as a method. | `experiments/boundary-eval/PLAN.md:106-114` |
| min-experiment | Code, pack and `run/ledger.jsonl` unchanged. The engine keeps its own ledgers. | `experiments/min-experiment/minexp/ledger.py:12-16` |
| Goals 5 and 6 | Not touched. | `docs/goals.md:270-274` |
| First Passage hold | DataDecide is an independent codebase, which the hold prefers. | `docs/goals.md:84-87` |
| Three measures | Reported separately, no composite, thresholds registered before the counted run. | `docs/goals.md:77-83, 104-106` |

---

## 3. Architecture and interfaces

### 3.1 Components

```
decengine/                        generic engine; stdlib only; imports nothing from Prefrontal
  spec.py        load and validate the spec; refuse "<...>" placeholders
  freeze.py      frozen-file manifest, SHA-256, registration entry, drift refusal,
                 protected-file hash check for the post-evidence amendment (3.6)
  ledger_io.py   thin wrapper over minexp.ledger (imported unchanged); adds utc/mono to
                 bodies; exclusive lock file (accident guard for the one-writer rule)
  interface.py   Packet, Recommendation, ArmSpec (published types only)
  assign.py      seed, arm coin, session schedule, label draw
  runner.py      rule and model arms over packets; send/final discipline; one code path;
                 arms 2 and 4 interleaved in a seeded order
  transport.py   one streamed tool-free request, pinned model (copied from elicit.py)
  console.py     Joshua's console: open, show, pause, resume, submit; timing; pre-render screen
  attn.py        start/stop for minutes spent outside the console; NOT TIMED rule
  evaluate.py    joins finals to the outcome table (a lookup; input carries no arm field)
  stats.py       primary pair-flip test, S1/S2/S5 sign-flip tests, Holm, t intervals;
                 draw order fixed by registration (3.11)
  report.py      three tables, n beside every number, verdicts from the frozen rule
experiments/datadecide/           first application
  PLAN.md  spec.json  REGISTRATION-DRAFT.md
  mapping.py                      task and metric-key mapping, MMLU aggregation; shared by
                                  extract.py and target.py (one definition, no drift)
  evidence.py  construct.py  heuristic.py  render.py  screen_words.json  synthetic.py
  probe/  prompt.md  render.md  score_probe.py      identification probe (3.7)
  target.py                       outcome function (Codex session C2)
  target_v.py                     second outcome implementation (Claude session V, 3.4)
  custodian/schema_report.py      structure-only read; no metric value kept (H3c)
  custodian/extract.py            parquet to aggregated CSV; --reveal mode; pyarrow imported
                                  inside the reading function only
  descriptive.py                  post-run descriptive tables; not frozen engine code
  sizing/                         the synthetic sizing scripts and outputs (appendix A)
  arms/ordinary-v1/  prompt.md render.md      (data files only; Codex session C1)
  arms/prefrontal-v1/ protocol.md render.md   (data files only; Claude session P)
  run/instrument/  run/counted/   ledger.jsonl, .head, responses/<sha256>   (kept off GitHub
                                  until the final head, 3.12)
tests/decengine/  tests/datadecide/            (no conftest.py)
```

The custom `Adapter` protocol of the earlier draft is dropped. The spec names the application's
functions by module path (builder, construct, rule, render, evaluator); `runner.py` loads them
through `importlib`. A second experiment would justify a protocol class; one does not.

Placement fires no path rule A1-A6 (`.github/security-review.toml:31-92`), so the owning Claude
session may merge its own PRs after clean Codex reviews (`AGENTS.md:128-134`). `transport.py`,
`custodian/*.py` and any reveal fetch fire B8, and the key-name variable fires B7
(`.github/security-review.toml:94-145`), so those PRs need Codex's security review.

Not built: a dispatcher for tool-using agents, subprocess arms, a database, a web UI, a plug-in
registry, sealed storage, a transcript audit gate. Section 7 says why.

### 3.2 The four experiment inputs (schema)

`experiments/datadecide/spec.json`, hashed into the registration. Values in angle brackets stay
placeholders until the freeze, which refuses while any remain (pattern:
`experiments/calibration-registration/score.py:448-466`). Values marked `H3c` come from the
structure-only schema report (section 8), never from a guess.

```json
{
  "experiment_id": "datadecide-v1",
  "objective": {
    "statement": "In each choice set, choose the recipe with the highest 1B target score.",
    "primary_outcome": "regret", "direction": "minimise", "unit": "target-metric points",
    "decision_owner": "Joshua"
  },
  "evidence": {
    "source": {"hf_dataset": "allenai/DataDecide-eval-results", "revision": "<40-hex, looked up in H3b>",
               "files": ["data/train-0000{0..3}-of-00004.parquet"], "licence": "ODC-BY, attribution required"},
    "visible": {"params_allowlist": "<the 10 exact strings for 4M..150M, H3c>",
                "seed_allowlist": "<the 3 exact strings: default, small aux 2, small aux 3, H3c>",
                "expected_rows": "<per (params, seed), H3c>",
                "checkpoints": "final; mean of final 10%; 10 evenly spaced earlier steps; step grid from H3c"},
    "forbidden": {"files": ["data/macro_avg-*", "data/scaling_law_fit-*"],
                  "sources": ["allenai/DataDecide-eval-instances incl. summary-metrics.jsonl",
                              "allenai/signal-and-noise", "github allenai/DataDecide results/",
                              "perplexity_metrics_by_group.csv"],
                  "fields": ["recipe display name", "recipe description"]},
    "mapping": "experiments/datadecide/mapping.py",
    "labels": "4 random hex per recipe per decision", "max_packet_words": 900
  },
  "actions": {
    "kind": "choose_one", "k": 4, "default": "rule:heuristic-v1",
    "stop": "choosing the default label is the stop ('no change')",
    "required_fields": ["decision_id", "arm", "choice", "usable", "reason", "rationale"],
    "optional_fields": "declared per ArmSpec",
    "missing": "worst regret in the set; counts as not executed"
  },
  "outcomes": {
    "evaluator": "experiments/datadecide/target.py", "second_route": "experiments/datadecide/target_v.py",
    "target": "mean over the three 1B seeds of the OLMES 10-task macro average, cloze, per-task length normalisation; keys in mapping.py",
    "available_after": "final head_posted",
    "tau": "2 * sqrt(2/3) * pooled within-recipe SD of the 1B per-seed target (25 recipes, 50 df)",
    "justified_proxy": "regret <= tau (a departure from his wording, section 5)",
    "fitness_line": "share of sets whose 1B top-two gap < tau; wording rule above 0.30"
  },
  "design": {"decisions": 60, "pairs": 30, "pair_rule": "members share no recipe",
             "construction": "section 5 algorithm, 200 seeded candidates",
             "seed": "sha256(commit_A + ':' + freeze_merge_commit + ':assign')",
             "sessions": "<6 x 10 decisions, pair members adjacent>"},
  "model": {"id": "<pinned>", "effort": "<named>", "max_tokens": "<named>", "server_fallbacks": "off"},
  "analysis": {"ref": "REGISTRATION.md#analysis"},
  "limits": {"spend_usd_prefreeze": "<1>", "spend_usd_instrument": "<15>",
             "spend_usd_counted": "2 x instrument-projected counted cost, ceiling <120>",
             "run_deadline_utc": "<decision 15 rule>", "pace_pause": "section 9, stop rule 6",
             "unusable_max_per_arm": 6, "not_timed_max_pairs": 6, "removed_pairs_max": 6}
}
```

Generic: the shape, `objective`, `actions.kind` and required fields, `outcomes.evaluator` and
`available_after`, `design` counts, `limits` and the hashes. DataDecide-specific: the contents of
`evidence`, `target`, `tau`, `justified_proxy` and `fitness_line`.

### 3.3 Arm interface

Arms are data, not code. The engine has one code path for every model arm and never imports an arm.

```python
# decengine/interface.py
@dataclass(frozen=True)
class Packet:
    decision_id: str
    labels: tuple[str, ...]        # 4 opaque labels, fresh per decision
    default_label: str             # heuristic-v1's pick, shown as "default"
    text: str                      # exactly what every arm and Joshua see
    sha256: str                    # sha256(text), recorded in the ledger

@dataclass(frozen=True)
class Recommendation:              # the engine requires only these fields
    decision_id: str
    arm: str                       # "a1".."a5"
    choice: str | None             # one of labels; None if unusable
    rationale: str                 # <= 150 words
    usable: bool
    reason: str | None             # why unusable
    extra: dict                    # optional fields the ArmSpec declares, stored raw

@dataclass(frozen=True)
class ArmSpec:
    arm_id: str
    kind: Literal["rule", "model", "human"]
    rule: str | None                    # "heuristic-v1" for a1
    model: ModelPin | None              # id, effort, max_tokens: frozen, equal for a2 and a4
    prompt_files: tuple[str, ...]       # bytes hashed into the registration
    optional_fields: tuple[str, ...]    # e.g. a4: ("escalate", "gate", "hypothesis", "if_then")
    shows_recommendation_of: str | None # a3 -> "a2", a5 -> "a4"
    render: str | None                  # template that renders the shown recommendation
```

`escalate` and `confidence` are not engine fields. An arm returns them only if its ArmSpec declares
them, so the ordinary arm is not asked for Prefrontal-shaped outputs. `target.py` and `target_v.py`
are not loaded before the final `head_posted` entry exists.

### 3.4 Independence boundary, and how it is tested

The engine must work with any arms, and the Prefrontal arm must not shape the infrastructure. All
tests run in CI on both jobs.

| Test | What it checks |
| --- | --- |
| I1 import scan | An AST scan of `decengine/` fails on any import of `experiments.datadecide`, `worldview`, `judgment`, `reflection`, `attention`, or any `minexp` module other than `minexp.ledger`. |
| I2 arms are data | `arms/*/` contain only `.md` files; a test fails on any `.py`. |
| I3 stub run | The rehearsal passes with arm 4 replaced by a stub that echoes arm 1. |
| I4 arm swap | Swapping arm 2's and arm 4's prompt files in a synthetic run swaps their records exactly. `run_model` has no branch on `arm_id`. |
| I5 parity | On the real ledger, arms 2 and 4 carry the same `packet_sha256`, model id, effort and `max_tokens` for every decision. They differ only in prompt hash and declared optional fields. |
| I6 evaluator input | `evaluate.py`'s input schema has no `arm` field (one test). Regret is a table lookup, so no further arm-blinding test is needed. |
| I8 minimal schema | The engine's required Recommendation fields are exactly `{decision_id, arm, choice, usable, reason, rationale}`. |

Separate builders back the tests:

- **Claude session E** writes the engine and the DataDecide application.
- **Claude session P** writes the arm-4 protocol.
- **Claude session V** writes `target_v.py` from the registration text and the H3c schema report
  only.
- **Codex session C1** writes arm 2's prompt, and finishes before C2 starts.
- **Codex session C2** writes `mapping.py`, `target.py` and the custodian scripts, and acts as
  custodian.

No session that has seen any outcome writes or amends a prompt. All agents run as one Windows user,
so these are accident guards, not a security boundary (`AGENTS.md:62`).

**Freshness checklist for P, V and C1**, recorded in each one's PR body:

- `grep -i datadecide` over the auto-memory folder returns nothing.
- It did not read `understand.json`, the drafts, the planning scratchpad, the DataDecide paper or
  pages, or the Signal-and-Noise paper.
- It used no web tool.
- C1 also never opened the paper.

No goal-9 session writes DataDecide content to auto-memory, because every Claude session in this
project loads the memory index. The planning scratchpad is never committed. The reader reports
contain outcome-derived remarks, so they must not reach P, V or C1.

### 3.5 Data flow and ordering

This follows the calibration precedent's order (`REGISTRATION-DRAFT.md:748-784`): approval,
transport check before the freeze, two-commit freeze, instrument run in its own ledger, at most one
defect-only amendment, counted run. It adds a structure-only schema read before the freeze and real
evidence after it.

```
G1 -> H2c arm 2 prompt (Codex C1) -> H3c schema report (Codex C2): datasets-server reads limited to visible params; keys, step grid,
        row counts, seed strings, missing cells; no metric value kept -> fixtures and spec values
G2a approval and scoped key -> transport check (pasted into the freeze PR, no ledger)
freeze: commit A (spec, prompts, renders, probe, code, mapping, target.py, target_v.py, thresholds,
        REGISTRATION.sha256); commit B (run/instrument ledger "registration": A and file hashes
        only); merge commit M -> "seed_bound" (M, seed) appended after the merge, before any
        seeded draw; seed = sha256(A + ":" + M + ":assign")
instrument run (synthetic packets, real calls; his 4 practice decisions) -> run/instrument ledger
G2b named download -> custodian extraction (C2) -> evidence.csv, shard SHA-256 -> "evidence_manifest"
        in run/counted ledger (after its own "registration")
(at most one amendment, any time before the first counted send; restricted after evidence exists, 3.6)
construct (seed) -> 60 sets, D, 30 pairs, coins, schedule, labels, packets -> "decision_set", "assignment"
probe on probe-only sets -> counts and p-values only -> "probe_result"
G2c start (cap from the instrument run) -> machine run, arms 1, 2, 4 interleaved -> agent head (T_A)
human run: 6 console sessions; head after each; final head (T_B)
reveal: C2 runs target.py; Codex runs target_v.py on its own read of the shards; byte-identical
        outcomes.json required -> "outcomes_derived"
score: evaluate -> stats -> report; Codex re-derives every registered number; descriptive.py after
```

Every head is posted as a comment on one dedicated GitHub issue that no review app watches. That
gives a GitHub time anchor without opening a PR. The agent head is posted before Joshua's first
`shown` entry, which proves every recommendation existed before he acted.

### 3.6 Ledgers and record kinds

One hash-chained JSONL ledger per run, following F13's "one ledger per run" (`docs/rulings.md:81`):
`run/instrument/` and `run/counted/`. Both use `minexp/ledger.py` unchanged. It holds `seq`,
`prev`, `kind` and `body`, has no timestamp field, and assumes one writer
(`experiments/min-experiment/minexp/ledger.py:1-16`). `ledger_io.py` writes `utc`, `mono` and
`engine_commit` into each body and takes an exclusive lock file. `append` re-reads and re-hashes the
whole ledger on every call (`minexp/ledger.py:80-83`). That is fine for about 700 entries per run,
and section 9 keeps it out of the 200-world CI checks.

| Kind | Key fields | Guard |
| --- | --- | --- |
| `operator_act` | his words, relayed_by, simulated, what it authorises | words required |
| `registration` | freeze commit A, file hashes, dependency hashes (incl. `minexp/ledger.py`); written in commit B, so it cannot hold M, whose hash depends on B | every later command recomputes and refuses on drift |
| `seed_bound` | merge commit M, the derived seed, A as recorded in `registration` | appended once to each ledger after the freeze PR merges, before any seeded draw; every seeded command refuses without it and recomputes the seed from A and M |
| `amendment` | defect, change, new hashes, his words, `post_evidence` (computed) | at most one, before the first counted send; if `post_evidence`, refused unless the protected-file hashes are unchanged |
| `evidence_manifest` | evidence.csv sha256, HF revision, shard sha256, row counts per (params, seed) | before `decision_set` |
| `decision_set` | 60 sets, D, strata, pairs, candidate index chosen | once |
| `assignment` | coin per pair, session schedule, order, label-map sha256 | once, before any `packet` |
| `packet` | decision_id, packet sha256 | once per decision |
| `probe_result` | exact and family hit counts, permutation p-values, pass or stop | before the first counted send |
| `call_send` / `recommendation` | arm, decision, request sha, raw sha, model, usage, parsed or unusable + reason | raw stored before entry; one final per (decision, arm); at most 3 sends, only after a recorded no-response |
| `head_posted` | which head, seq, entry sha, issue comment URL | after `seed_bound`, after the agent run, after each session |
| `session_open` / `session_close` | session id, `private_sha` of the attestation answers | before the session's first `shown` |
| `shown` | decision, arm, packet sha, source recommendation seq, render sha, screen hit (bool) | refused unless the source recommendation and the agent head exist |
| `attn` | open, submit, pause, resume, start, stop; category; arm; decision | see 3.10 |
| `human_final` | decision, arm, choice, accepted or override, `private_sha` of the reason and any self-correction | once; refused before `shown` |
| `deviation` | what happened, registered handling, `private_sha` of his words if any | append-only |
| `deadline_closed` | open decisions, scored as missing | after the run deadline |
| `outcomes_derived` | revision, shard hashes, target.py and target_v.py sha, outcomes sha, match | refused before the final `head_posted` |
| `evaluation` / `analysis` / `report` | input and code hashes, numbers, verdicts | in that order |

**Public ledger, private payloads (registered before the freeze).** The ledger hashes each whole
body, so a field cannot be removed after the run without breaking the chain and the posted heads.
His free-text and self-report payloads therefore never enter a ledger body: the attestation
answers, override reasons, self-corrections and his words in a `deviation`. Each is written first to
a private sidecar, `run/<run>/private.jsonl`, as `{record_id, salt, payload}` with a fresh 32-byte
random salt, and the ledger body carries only `private_sha = sha256(salt + canonical JSON of
payload)`. The salt stops anyone confirming a short answer such as "no" by hashing guesses. The
sidecar stays off-repo under decision 18; Codex re-derives from it locally and checks every
`private_sha`. Choice, accepted or override, and minutes stay public, because the analysis needs
them. A test checks that no ledger body holds a field from the private list (fault 26).

**Protected files after real evidence exists:** prompts, renders, `protocol.md`, the probe files,
`construct.py`, `heuristic.py`, `mapping.py`, `target.py`, `target_v.py`, `stats.py` and the
thresholds in `spec.json`. An amendment after `evidence_manifest` may change only parser or format
code outside that set. `freeze.py` enforces this by hash. Codex reviews it against the H3c schema
only. Anything else is a new registration. If frozen code fails on real data in a way such an
amendment cannot fix, the run stops, a `deviation` is recorded, and a new registration is needed.

Send guards are copied from calibration (`elicit.py:238-351`, per the calibration reader;
`MAX_SENDS = 3` at `elicit.py:55`). Nothing is sent after the agent head. A human decision recorded
after the final head counts as missing.

### 3.7 Custodian, sealed outcomes, blinding and contamination

**Seal by absence.** Joshua takes part in arms 3 and 5, and every agent runs as his Windows user
(`AGENTS.md:62`), so no file permission can hide a 1B value. The design keeps no 1B value anywhere
he or an arm could reach before the final head.

- **The outcome is fixed in advance.** The registration pins the HF revision and the hashes of
  `mapping.py`, `target.py` and `target_v.py`. The custodian records each shard's SHA-256 at
  extraction. After the final head, any copy of the shards with matching hashes yields the same
  outcome, so nobody computes it earlier. This replaces encryption, key holders and a salted
  commitment.
- **Structure before the freeze (H3c).** Codex C2 reads the datasets-server `/statistics` category
  counts and runs `/filter` queries whose `where` clause names a visible params string. It keeps
  column names, metric key names, the step grid per visible size, row counts per (params, seed) and
  missing (recipe, size, seed) cells. It discards every metric value before writing, and never
  requests a 1B row. The same step measures whether a filtered read of the whole visible evidence
  is practical: about 2,000 paged requests by this plan's arithmetic, untested.
- **Extraction (H5a).** `extract.py` keeps only rows whose params and seed are in the registered
  allowlists, and asserts the H3c row counts. It writes only the registered aggregates: 10 OLMES
  task scores, with MMLU's 57 subtasks combined as `mapping.py` defines, plus the target, at the
  kept checkpoints. It prints only row counts by params and seed, plus hashes. On error it aborts
  without echoing a row. The task instruction forbids inspecting rows, and Joshua does not open
  custodian or reveal task logs before T_B.
- **Where the custodian runs (decision 5).** Codex in a cloud environment, if Codex confirms in
  writing before G0, with no download, that one exists with access to huggingface.co and pyarrow
  (step P0). The repository's last record says none existed
  (`experiments/min-experiment/run/duration-rehearsal-plan.md:36-37`).
  - Otherwise, the filtered datasets-server route, if H3c shows it practical. No 1B byte moves.
  - Otherwise, local quarantine, which puts 1B bytes on the shared Windows user during extraction.
    The plan says so plainly (T4). The fallback sets `HF_HUB_CACHE` and `local_dir` to the
    quarantine directory. It records a before-and-after check that no
    `datasets--allenai--DataDecide*` folder exists in `~/.cache/huggingface/hub`. On 2026-12-14
    that cache held model and dataset folders for other projects and no DataDecide entry.
- **Tests report counts, never rows.** Tests on `evidence.csv` reject any params or seed outside the
  allowlists, with a blacklist of 1B, 750M, `large aux` and quarantined names as a second check.
  They report counts and row indices only, so no row reaches a CI log.

**Pre-render screen.** The console scans every shown recommendation for:

- the 25 public recipe names and their family words;
- "DataDecide", "allenai", "Ai2", "OLMo" and "arXiv".

On a hit it shows a fixed notice in place of the rationale, still shows the choice, records a
`deviation`, and the decision is analysed both ways (descriptive). The bare string "1B" is not
screened, because the objective line names the 1B target and the screen would fire on nearly every
response. Hit counts are reported per arm.

| Leak path | Control | Residual |
| --- | --- | --- |
| Agent arm reads 1B rows | Single tool-free requests: no filesystem, no web. The HF viewer shows 1B rows publicly (datadecide reader). | none from disk or web |
| Model recalls public results | Opaque labels; no names or descriptions; probe with exact and family scoring | recall below the probe's power (below) |
| Model rationale carries recall to Joshua | Pre-render screen | recall phrased without names or screened words |
| Joshua sees 1B rows or summaries | No 1B byte reachable before T_B (except the local fallback); exposure declaration and attestation | honest-participant assumption |
| Joshua recovers names | Not claimed as blinded toward him (decision 17): the visible rows are public on HF, so values can be looked up | accepted; the attestation covers 1B results, not names |
| Run files or PR threads during the run | Ledger, responses and evidence stay off GitHub until T_B; heads go to one issue; no goal-9 PR is open between T_A and T_B | a bot comment touching `run/` is a deviation |
| Joshua's own AI chat | Arm 3's AI is the engine's frozen call, not a chat | his compliance |
| Builder tunes to outcomes or real packets | Outcomes never computed before T_B; freeze before real evidence; protected files after it | the post-evidence amendment's author may see real packets |
| Planning contexts exposed | Freshness checklist; no goal-9 session uses web search on DataDecide | procedural |
| Any reveal burns the study | All 60 decisions share one table of 25 outcome values, so there is no development set with outcomes | none if the rule holds |

**Identification probe (pre-start gate, not counted).**

- **Sets.** Six recipe-disjoint probe sets of 4 covering 24 of the 25 recipes (one left out at
  random). They are built from the same frozen evidence and labelled with probe-only labels. None
  is among the 60 counted sets; a test asserts that no probe decision_id or label appears in the
  counted set.
- **Task.** The pinned model gets each probe packet plus the 25 public names and maps each label to
  a name: one guess per recipe.
- **Scoring.** Exact-name hits and family hits, each tested against a permutation null that
  shuffles true recipes across the 24 guesses (9,999 seeded permutations). The permutation null
  conditions on the model's own guessing habits, so a model that always guesses one family cannot
  pass as recognising it.
- **Rule.** The run does not start with that model and packet design if either p is 0.005 or less
  (union at most 0.01).
- **Synthetic power** (`revise/probe_rev.py`, seed 20261222, 2,000 worlds): stops in 0.003 of null
  worlds and 0.001 with a biased guesser. If the model knows the family on 20 / 30 / 40% of labels,
  it stops in 0.28 / 0.58 / 0.83. Exact recall at 2x / 3x / 5x chance: 0.04 / 0.14 / 0.50. Partial
  recall below about 3x chance passes. That is a stated limit (T3).
- **Storage.** Probe responses are stored outside the repository until T_B. The ledger records only
  counts and p-values.

### 3.8 Randomisation

All draws come from `random.Random(seed)`, with `seed = sha256(commit A + ":" + M + ":assign")`
and M the merge commit GitHub creates when the freeze PR merges. M is recorded in a `seed_bound`
entry appended after the merge, not in commit B's `registration` entry, because M's hash depends on
commit B (3.6). A builder controls commit A and
could re-roll it, and the visible evidence is public, so a seed from A alone could be ground. M is
created after A, and re-creating it needs a visible revert on `main`. Codex reproduces every draw
from the recorded seed. Draws, in order: the construction candidates (section 5), the coin per
pair, the session schedule, the interleaved machine-run order, labels and candidate order per
decision, the probe sets and labels.

### 3.9 What the engine automates and what stays with Joshua

Automated: construction, assignment, packets, all agent calls, head posting (by the owning Claude
session), timing, the pre-render screen, evaluation, statistics, the report draft, and Codex's
second-route re-derivation. With Joshua: rulings, the scoped key, approvals, merging Codex's PRs,
the exposure declaration, the practice decisions and the 60 decisions. The freeze, the download,
the start, the reveal and the action on the result each need his words.

### 3.10 Attention capture

Joshua runs `python -m decengine.console --session N` in his own terminal. No Claude session sits in
between.

| Category | What counts | How captured | Attributed to |
| --- | --- | --- | --- |
| Review | decision shown to decision submitted, minus pauses (`p` key) | console `attn` events, `mono` intervals | that decision's arm |
| Preparation | session start to first `shown`; practice | console | split equally over the session's decisions |
| Correction | re-entry after an invalid key; handling a deviation | console; `attn start/stop --category correction` | that decision's arm |
| Upkeep | reading arm 2's prompt or arm 4's protocol and render; arm-specific care | `attn start/stop --arm` | arm 2's to arms 2 and 3; arm 4's to arms 4 and 5 |
| Governance | rulings, approvals, merges, reading the report | `attn start/stop --category governance` | reported apart, never per decision |

Rules to register:

- Primary review minutes are wall-clock from `shown` to `submit`, minus paused intervals, uncapped.
  The test in section 6 is on review minutes. Total minutes (all categories but governance) get a
  pair-bootstrap interval beside it, so upkeep charged to arm 5 is never left untested.
- An interval over 20 minutes is flagged and counted. A sensitivity table caps each at 20.
- A missing open, submit or stop makes the interval NOT TIMED. It is never reconstructed, its
  whole pair leaves every attention figure (section 6, timed-pair subset), and the count is
  reported (`experiments/boundary-eval/PLAN.md:102, 110-111`).
- His after-the-fact corrections are recorded word for word in their own field and never change
  the primary figure. Goal 7 logged 23.28 minutes where he later said 7 (unmerged branch
  `origin/claude/goal-7-results-2`, `experiments/boundary-eval/RESULTS.md:773`).
- Agent time and tokens are reported apart and never count as operator minutes
  (`experiments/boundary-eval/PLAN.md:113-114`).

### 3.11 Evaluation, statistics, reporting

- **Evaluation.** `mapping.py`, `target.py`, `target_v.py` and `evaluate.py` are pure functions
  tested on synthetic rows and H3c-shaped fixtures. At the reveal, `target.py` and `target_v.py`
  must produce byte-identical `outcomes.json` (canonical JSON, values rounded to 6 decimals). A
  mismatch makes every verdict "not determinable" pending his ruling. Every entry point exits
  non-zero on failure; a runner once exited 0 on failed jobs
  (`experiments/packaging-perf/RESULTS.md:557-574`, per the evals reader).
- **Draw order, so a second route can match exactly.** Each registered Monte Carlo p-value uses
  `random.Random(sha256(seed + ":" + test_name))`. It makes one `getrandbits(n)` call per flip, n
  being the number of pairs or decisions, and bit i flips unit i in registered order. Codex
  implements this from the registration text. Bootstraps are descriptive and outside the
  exact-match set.
- **Statistics.** Stdlib only (`statistics`, `random`, `math`), with t critical values hard-coded and
  tested. Adding numpy or scipy would change CI and fire A3 (`.github/workflows/tests.yml:22, 42`
  install only `pytest==9.0.3`).
- **Reporting.** Three tables (quality, decisiveness, attention), n beside every number, a verdict
  per registered test in pre-written wording, a cost table, no composite (`docs/goals.md:77-83`).
  The default view fits 350 words (`AGENTS.md:36`). Descriptive tables come from `descriptive.py`
  after the run and are labelled descriptive.

### 3.12 Secrets and publication

- **Secrets.** The model key is Joshua's scoped key, handled by reference only, stored outside every
  agent worktree, never in a `.env` where an agent runs, and rotated if seen (`AGENTS.md:55-61`;
  `REGISTRATION-DRAFT.md:264-265`). The transport records request and response bodies, never
  headers. A rehearsal test plants a fake key string and asserts it appears in no ledger or
  response file. If Hugging Face asks the custodian for a credential, it stops; it never borrows
  one.
- **Publication.** No run file reaches GitHub before T_B. After T_B, what reaches `main` follows
  decision 18. The ledger can be published whole because its private payloads are salted digests
  (3.6); `private.jsonl` is never published under option (a). `evidence.csv`, if published, carries the ODC-BY attribution.

---

## 4. Existing capability and gap analysis

| Function | Verdict | Source on `origin/main` | What changes |
| --- | --- | --- | --- |
| Hash-chained ledger + head anchor | reuse (import unchanged) | `experiments/min-experiment/minexp/ledger.py:1-101` | timestamps go in bodies; one ledger per run |
| Record-before-read ordering | adapt | `minexp/prediction.py:41-51`; `elicit.py:270-273` (reader reports) | key becomes (decision, arm, stage) |
| Frozen-file manifest, drift refusal | adapt (copy) | `calibration-registration/score.py:391-440` | per-experiment manifest; protected-file check |
| Freeze order: approval, transport check, two commits, instrument ledger, one amendment | reuse (process) | `REGISTRATION-DRAFT.md:748-784` | adds H3c before and evidence after the freeze |
| Placeholder refusal | reuse (copy) | `score.py:448-466` | none |
| Tool-free streamed transport, pinned model, no retries | adapt (copy) | `elicit.py:55-161` | per-arm kinds |
| Strict parser, stream replay, wrong model = unusable | adapt (copy) | `score.py:78-131, 219-357` | Recommendation key set |
| Send/final discipline | adapt (copy) | `elicit.py:238-351` | per (decision, arm) |
| Re-derive from raw responses | reuse (copy) | `score.py:517-547` | none |
| Head anchor posted on GitHub | reuse (pattern) | `score.py:478` `prefix_to_head`; `boundary-eval/PLAN.md:148-153` | issue comments, not PR comments |
| Deadline close | reuse (copy) | `elicit.py:528-537` (reader report) | human run deadline |
| Allowlist export | adapt (pattern) | `harness/fixture/duration/export.py` (evals reader) | params and seed allowlists |
| Minutes rule (start/stop, NOT TIMED) | adapt | `boundary-eval/PLAN.md:106-114` | console events plus the same rule outside it |
| Token meter | adapt | `packaging-perf/harness/wf_tokens.py` (evals reader) | report malformed lines |
| Comparative-pilot controls; 20% threshold; one bounded extension | reuse (design) | `docs/spec/Pilot acceptance layer.md:322, 325, 351-353` | action table (section 6) |
| Rulings log and test | reuse | `docs/rulings.md:9-13`; `tests/test_rulings_log.py` | none |
| Pinned methods for arm 4 | reuse (text) | `docs/methods/README.md:5-14` | hashes go into arm 4's version |
| Randomisation, construction, schedule | **build** | none (min-experiment ran T1-T4 in fixed order) | `assign.py`, `construct.py` |
| Human console, attention timing, pre-render screen | **build** | none (`minexp/experiment.py:228` passes `operator_minutes=None`, minexp reader) | `console.py`, `attn.py` |
| Regret, tests, thresholds | **build** | none (`score.py:41` is a 7-of-8 pass mark) | `stats.py`, `report.py` |
| Prefrontal decision protocol (arm 4) | **build** (needs decision 3) | none; methods exist only as text | `arms/prefrontal-v1/` |
| Schema report, custodian, target, second target, probe | **build** | none on main | `experiments/datadecide/` |
| Tool-using dispatcher, subprocess arms | **not built** | `REPORT.md` H5 | arms are tool-free single calls |
| Transcript audit as a gate | **not used** | `minexp/audit.py`; its text rules caused all three goal 1 exclusions (minexp reader) | isolation by construction replaces it |
| Worldview beliefs | **not used** | `worldview/model.py` | needs a ruling |
| Salted commitment | **not used** | `build_bundle.py:89` | seal by absence makes it unnecessary while names are not blinded toward Joshua (decision 17) |

---

## 5. DataDecide application design

**One decision.** A choice set of 4 recipes under fresh opaque labels, one evidence budget, one
registered target. The packet marks one label as the default: heuristic-v1's pick. The decider
returns one label and a rationale, plus any fields its ArmSpec declares. Choosing the default label
is the stop: "the evidence does not justify departing from the standard rule". Regret is scored at
1B.

**His measures, and where this application departs from them.** Quality is "independently
justified decisions, consequential errors and subsequent outcomes"; decisiveness is "executed,
precommitted decisions per operator hour. A timely, warranted stop counts."; attention is "total
operator minutes per independently justified decision carried out, including preparation, review,
correction and upkeep." (`docs/goals.md:77-81`). This application departs from his words in three
places. Decision 11 puts them to him.

1. *Subsequent outcome* is the 1B regret. *Independently justified* is proxied by "regret <= tau",
   and *consequential error* by "regret > tau". That merges two of his three quality parts into one
   outcome threshold. A decision-time judgment of justification, by a blind reviewer against the
   evidence, is the alternative; it adds a judge arm and cost.
2. *Executed* and *precommitted* are true by construction: every final is recorded on a frozen
   packet and nothing is carried out. Decisiveness therefore reduces to the reciprocal of minutes
   per decision, and is reported descriptively.
3. *Consequential:* these decisions carry no stakes for him. The run speaks to the attention and
   quality machinery, not to consequence.

**Why k = 4 (decision 7).** Two drafts' simulations favour it: synthetic power 0.66 / 0.82 / 0.87
for k = 2 / 3 / 4 in one world model (`mvp_power_sim`), and 0.43 against 0.67 for k = 2 against 4
in another (`validity_sim`). Regret says more than sign agreement when k > 2.

**Difficulty proxy D, from visible evidence only.** At the largest visible size, take the top-two
gap in the target, using the mean of the final 10% of default-seed checkpoints. Divide it by the
spread of the three seeds' values at the latest step present for all three seeds at that size
(step-matched, from the H3c step grid). If any set member lacks aux seeds at that size, the pooled
spread across recipes is used. This follows the signal-to-noise idea (Heineman et al. 2025, per the
datadecide reader).

**Constructing 60 decisions and 30 pairs without outcome access (decision 10).** `construct.py` uses
only `evidence.csv` and the seed, after the freeze. The algorithm is registered as follows.

1. *Quotas.* 15 recipes are drawn by seed to appear 10 times; the other 10 appear 9 times
   (240 = 30 x 8 slots).
2. *Blocks.* 30 blocks of 8 distinct recipes. Each block takes the 8 recipes with the most remaining
   quota, ties broken by seeded draw. This holds the 9-10 balance by construction.
3. *Pairs.* Each block splits into the two 4-sets with the smallest |D_a - D_b| (ties to the
   lexicographically first). So the members of a pair share no recipe and are matched on D.
4. *Candidates.* A candidate with any repeated set is rejected. Among 200 seeded candidates, keep
   the one with the most pairs whose mean D lies below the median D over all C(25,4) sets (the first
   wins ties).
5. *Strata.* The 20 lowest-D pairs form the hard stratum, the other 10 the easy stratum. The report
   states how many pairs lie below the all-sets median.
6. *Split.* A coin per pair sends one member to arm 3 and the other to arm 5.

Relaxation order if anything fails: the hard-weighting gives way first. Balance, recipe-disjoint
pairs and no repeated set never relax; if they cannot be met, the run stops before the start.

Synthetic check (`revise/construct_rev.py`, seed 20261223, 40 worlds per row, 200 candidates each,
with and without tied D values and 3 recipes missing aux seeds):

- balance 9-10 and recipe-disjoint pairs held in 160 of 160 worlds;
- 18% of candidates were rejected for a repeated set;
- pairs below the all-sets median: median 21, range 16-28;
- 20 or more such pairs in 122 of 160 worlds.

CI tests this on synthetic D distributions, including ties and missing aux seeds.

**Recipe carryover (registered assumption).** Recipes recur about 9.6 times across the 60
decisions, with byte-identical evidence each time. Fresh labels do not hide a recipe from Joshua
across decisions. A 10-decision session has 40 recipe slots over 25 recipes, so at least 15 slots
repeat in every session, whatever the construction. Pair members now share no recipe. The analysis
assumes no interference: his reasoning about a recipe in one arm does not change his final in the
other. A descriptive check compares arm-3 regret and override rate on decisions that share a recipe
with an earlier arm-5 decision against those that do not, and the reverse (T9).

**Who runs what.**

| Arm | Decisions | Sees | Recorded before it acts |
| --- | --- | --- | --- |
| 1 Heuristic | all 60 | packet | registration |
| 2 Ordinary AI | all 60 | packet + neutral instruction | registration |
| 4 Prefrontal alone | all 60 | packet + frozen protocol | registration |
| 3 Joshua + ordinary AI | 30 (one per pair) | packet + arm 2's recorded recommendation, plain render | arm 2's final; agent head |
| 5 Joshua + Prefrontal | 30 (the other member) | packet + arm 4's recorded recommendation, protocol render | arm 4's final; agent head |

Joshua cannot decide the same question twice, so his two arms compare across matched decisions.
Machine arms have no memory between requests, so they run all 60 and give exact same-decision
comparisons. Reusing the recorded arm 2 and arm 4 outputs makes "did his involvement help?" a
same-decision measurement: `regret(final) - regret(recommendation)`.

**Permissible actions and scoring.**

| Action | Regret | Counts as |
| --- | --- | --- |
| Choose a non-default label X | `y_best - y_X` | executed |
| Choose the default label (the stop) | `y_best - y_default` | executed; a warranted stop if that regret <= tau |
| Missing, malformed, refused, wrong model, after the deadline | worst regret in the set | not executed |

Worst-in-set follows calibration's rule that missing counts against (`REGISTRATION-DRAFT.md:142`,
Decision 4), so silence never beats a choice. No other action exists in this version.

**Unusable source recommendation (registered).** If arm 2's or arm 4's final is unusable on a
decision Joshua reviews, his screen shows "No recommendation available" in the same way in both
arms. The decision is flagged. It stays in the primary analysis, with the agent arm at worst-in-set
and his final scored as usual. It is excluded from value-of-review counts and the policy frontier,
where worst-in-set would count every such decision as a help. Unusable counts are reported per arm
in the human half. Arm 4's longer outputs make it more exposed to `max_tokens` cuts, so that count
matters.

**Evidence packet (identical bytes for every arm and for Joshua; at most 900 words).**

- the objective line, the 4 labels and the default marker;
- for each candidate and each visible size from 4M to 150M (10 sizes): the target at the final
  default-seed checkpoint, the mean of the final 10% of checkpoints, and the aux-seed values where
  they exist;
- for each candidate at 150M: 10 earlier checkpoints of the target and the 10 per-task scores;
- tokens and %C for each size.

Excluded: anything above 150M, the `large aux` seeds, the quarantined files and sources, recipe
names and descriptions, scaling-law fits and extrapolations. 150M is about 2.25% of 1B compute
(datadecide reader's arithmetic), which keeps the evidence well below the target scale
(decision 9). Packet size is estimated at 2,000-4,000 tokens and measured in the instrument run.

**Target, regret, noise floor and ties (decision 11).**

- `y_r` = mean over the three 1B seeds of the registered target for recipe r: the OLMES 10-task
  macro average, cloze, per-task length normalisation (datadecide reader). `mapping.py` fixes the
  per-task metric keys and how the 57 MMLU subtasks form one task. It is built from the H3c key list
  and the OLMES definition, without reading any metric value, and tested against the H3c sample.
- `regret(d) = max_{r in S_d} y_r - y_chosen`, in target points, never negative.
- `s_pooled` = pooled within-recipe SD of the three 1B per-seed values over 25 recipes (50 df).
  `tau = 2 * sqrt(2/3) * s_pooled`, about two standard errors of a difference of two three-seed
  means.
- Exact ties at the best: regret 0 for each. Raw regret is primary and never floored.
- **Fitness line at the reveal.** The report states the share of the 60 sets whose 1B top-two gap is
  below tau. Above 0.30, every quality verdict carries the registered wording "regret on X% of sets
  is within target noise". The verdict rule does not change. One synthetic world had 0.237
  (`synth/synth_sim.out.txt`).

**Secondary measures (descriptive unless in the Holm family, section 6).**

- regret divided by `R_rand` and by arm 1's regret;
- consequential-error proxy counts;
- pairwise sign agreement over the 6 pairs within each set;
- stops and warranted stops;
- override counts (agree, helped, harmed);
- Brier score only for arms that declare a confidence;
- pre-render screen hits;
- tokens and dollars per arm;
- results by stratum.

**Decisiveness and attention for arms with no operator.** For arms 3 and 5, decisiveness is
executed decisions (warranted stops included) divided by the arm's operator hours (review,
preparation share, correction, attributed upkeep). Arms 1, 2 and 4 use zero in-run minutes, so the
in-run rate is "not defined: zero in-run minutes". An amortised rate divides executed decisions by
the arm's attributed upkeep hours. Attention is the arm's minutes over its decisions with
regret <= tau, with upkeep shown as its own row.

**Heuristic arm 1 (heuristic-v1), frozen before any data.** At the largest visible size, take the
mean of the final 10% of default-seed checkpoints on the registered target and choose the highest.
Ties at 4 decimals go to the lowest label in byte order. This is the paper's single-scale ranking
method with its seed and metric fixed in advance (datadecide reader). Its pick is also the default
every arm sees. If the AI arms only ever copy it, the evidence ranking alone carries the decisions.

**Arms 2 and 4, and parity.** Same pinned model, effort, `max_tokens`, transport, packet bytes and
tools (none). Fresh context per decision. One registered request per decision, at most 3 sends and
only after a recorded no-response. Server-side fallbacks are off, and a different reported model id
is unusable. Token use is recorded and reported, not equalised. The machine run interleaves arms 2
and 4 in a seeded order, so a cap stop cannot fall on one arm.

- *Arm 2 (ordinary-v1):* a neutral prompt with the objective, the rules and an output of choice and
  rationale. C1 adds a confidence only if it judges stating one part of ordinary practice, and
  declares it in the ArmSpec (decision 20).
- *Arm 4 (prefrontal-v1), recommended form (a'), decision 3:* one frozen call built from the pinned
  methods (`docs/methods/README.md:5-14`). It has:
  - an INQHIORI evidence gate (delete / simplify / accelerate lines over the packet);
  - one falsifiable hypothesis, with the evidence pattern that would refute it;
  - an action for each evidence outcome, in The Order's form;
  - a commit, stop or escalate judgment.
  It has no probability forecast, no Worldview beliefs and no second call. Its version hash covers
  `protocol.md`, `render.md` and the two method hashes.
- *Construct note:* "Prefrontal alone" here means a structured protocol on the same model. The
  experiment tests that artifact, and the report says so.

**What Joshua sees, in order.**

1. Once, at G2a: an exposure declaration in his words, naming any DataDecide sources he has ever
   read (titles only, no content).
2. A practice session on 4 synthetic decisions, 2 per arm (instrument ledger, not counted).
3. Each counted session: one screen of frozen instructions, then the attestation, phrased as
   questions about exposure so that "no" is the compliant answer. Session 1 asks "Have you ever
   seen DataDecide 1B results, rankings or summaries, beyond your declaration?". Later sessions ask
   the same since the last session, and add "Since the last session, have you opened any goal-9
   run file, PR thread or issue comment?". A "yes" to any question is a `deviation`; X2 requires
   every answer "no".
4. Ten decisions in scheduled order. Each screen shows the objective, the packet table with the
   default marked, and the screened recommendation block. Arm 3's block is labelled "AI assistant":
   choice and rationale. Arm 5's block is the Prefrontal brief, action first, at most 350 words.
5. He types a label and, only if he departs from the recommendation, a one-line reason. `p` pauses.
6. He never sees arm 1's output, the other arm's recommendation for that decision, or any outcome
   before the report. There is no follow-up chat with any AI (decision 4).

---

## 6. Statistical analysis plan

**Units.** Regret is reported raw, in target points, and also divided by `R_rand` (the regret of a
uniform random pick in the same set) and by arm 1's mean regret on the same 60 decisions. Neither
divisor depends on any arm under test.

**Primary quality estimator (arm 5 against arm 3): decomposition.** For pair j, with decision a in
arm 3 and decision b in arm 5:

```
e_j = [(r4(a) - r2(a)) + (r4(b) - r2(b))] / 2  +  (R5(b) - r4(b))  -  (R3(a) - r2(a))
```

`r2` and `r4` are the recorded recommendations' regrets; `R3` and `R5` are Joshua's finals. Under the
no-interference assumption (section 5), the coin makes `mean(e_j)` unbiased for the 60-decision mean
of `R5 - R3`. It replaces a noisy cross-decision difference with same-decision differences. The
direct difference `R5(b) - R3(a)` is reported beside it.

Its gain depends on how often Joshua keeps the recommendation (`synth/override_check.py`). With rare
overrides (2-14%) it beat the direct estimator: power 0.46 against 0.31, 0.60 against 0.37, 0.19
against 0.16. At 27-35% arm-3 overrides it tied or lost slightly: 0.21 against 0.22, 0.10 against
0.12.

**Test.** An exact pair-flip randomisation test under the sharp null that his final regret on a
decision would be the same in either arm. It uses 100,000 Monte Carlo flips in the registered draw
order (3.11). It is chosen for exactness under the sharp null and robustness to zero-heavy regret.
Under heterogeneous effects it is approximate. In synthetic runs the t test and the flip test both
stayed within Monte Carlo error of nominal size:

- null t sizes across six blocks: 0.047, 0.066, 0.040, 0.044, 0.050, 0.046;
- the 0.066 comes from a 500-world block, Monte Carlo SE about 0.0097;
- `review_sim` block G: flip 0.055 / 0.125 against t 0.055 / 0.140 at the Better and Worse bars.

A t interval (df 29) is reported for scale.

**Missing, failed and affected decisions (one rule, stated once).**

- **Fixed denominators:** 60 per agent arm, 30 per human arm. Missing or unusable gets the worst
  regret in its set. These fixed denominators apply to quality only.
- **Timed-pair subset for attention.** A pair enters the attention test, the minutes ratio and the
  total-minutes interval only if both its members' review intervals are timed. Both arms' minutes
  (numerators) and justified decisions (denominators) come from that same subset, so a missing
  timing can never shorten one arm's minutes while its decisions still count. Untimed pairs are
  counted and reported; their minutes never enter any ratio.
- **Leak-affected decisions** (stop rule 1) remove their whole pair from the primary quality test
  and the attention test. Both tests need both members of a pair. They are kept as recorded in a
  secondary analysis.
- **Limits.** More than 6 removed pairs, more than 6 of 60 unusable finals in an agent arm, or more
  than 6 of 30 pairs with a NOT TIMED interval make the affected verdict "not determinable". The
  report then shows counts only.

**Primary verdicts, separate per measure, no composite.**

| Measure | Statistic | Verdicts (decisions 12-13) |
| --- | --- | --- |
| Quality, arm 5 vs arm 3 | decomposition estimator, pair-flip test | **Better** if one-sided p < 0.05 in arm 5's favour. **Worse** if one-sided p < 0.10 against arm 5. Otherwise **"No difference detected; non-inferiority not shown"**. |
| Attention, arm 5 vs arm 3 | on the timed-pair subset only (at least 24 of 30 pairs): paired t on log review minutes; point ratio of minutes per justified decision, numerator and denominator from the same pairs; pair-bootstrap interval of the total-minutes ratio beside it | **Less** if the t gives one-sided p < 0.05 **and** the point ratio is 0.80 or less, the 20% threshold (`docs/spec/Pilot acceptance layer.md:322, 351`). **More** if the t gives one-sided p < 0.05 the other way. Otherwise **not determinable**. |
| Decisiveness | executed (incl. warranted stops) per operator hour, per arm | Descriptive: with full execution it is the reciprocal of per-decision minutes (section 5). |

**Asymmetric bars, declared as intended.** The harm side is easier to trigger than the gain side:
Worse sits at one-sided 0.10, and More needs no ratio condition while Less does. Under a complete
null (equal quality, equal minutes), a stop verdict (Worse or More) occurred in 0.15-0.18 of
synthetic worlds: `review_sim` C0 gave Worse 0.098 and More 0.055; `revise/rev_sim.py` gave 0.177
for either. That is the price of a guard that errs toward stopping. Decision 13 lets him make the
bars symmetric instead.

**Harm-guard power at the registered bar (one-sided 0.10), synthetic.** For a mildly worse arm 5
(+0.03 `R_rand`, about 20% of the heuristic's regret), the guard fires in 0.15-0.17 of worlds. For a
much worse arm 5 (+0.09 to +0.10 `R_rand`), it fires in 0.35-0.39 (`review_sim` C1/C2; `rev_sim`).
Quality is read first, and every attention line shows the quality interval beside it. But at
n = 30 the guard misses most harm, so "Never allow higher throughput to conceal deteriorating
decision quality" (`docs/goals.md:81-82`) is met only in part. The action table carries that limit.

**Why not a non-inferiority margin.** In the synthesis world, arms' regrets were about 0.14 `R_rand`.

- A margin of 0.25 `R_rand` is wider than the heuristic's whole regret. A truly harmful arm 5
  passed it in 47-52% of worlds.
- A margin of half the heuristic's regret passed 39-45% of equal-arm worlds
  (`synth/synth_sim.out.txt`; `review-stats/ni_quarter.py` 0.392; `ni_sim` 0.35).
- A margin of a quarter of it passed 0.190 of equal-arm worlds, 0.064 when mildly worse and 0.011
  when much worse (`review-stats/ni_quarter.py`, seed 20261221, 1,000 worlds).

So at 30 pairs a meaningful margin is rarely shown even when arms are equal. The plan does not
register one as a pass. He can choose otherwise (decision 12).

**Secondary family (Holm, family alpha 0.05, two-sided sign-flip tests on same-decision
differences).**

- S1 machine protocol effect on these decisions: arm 4 vs arm 2, 60 paired.
- S2 arm 4 alone vs arm 3's finals, 30 paired.
- S5a, S5b: arm 2 vs arm 1 and arm 4 vs arm 1, 60 paired each.

No randomisation is involved in S1, S2 and S5, because both arms run on every decision. Their
p-values are conditional on these 25 recipes and these 60 decisions. They are not statements about
the protocol or the decision class. With recipe-level idiosyncrasies of SD 0.3 and 0.6, S1's
nominal 0.05 test rejected 0.100 and 0.245 of exchangeable superpopulation worlds (`review_sim`
block F). The report gives a descriptive leave-one-recipe-out range: the estimate recomputed 25
times, each time dropping the decisions that contain one recipe.

**Value of his review: counts, not tests.** Arm 5 finals vs arm 4, and arm 3 finals vs arm 2, are
nonzero only where he overrides. An exact sign-flip test on m nonzero differences has minimum
two-sided p = 2/2^m. Even at the largest Holm level it needs m >= 6 nonzero differences all of one
sign, and m >= 8 at the smallest. Synthetic runs gave about 2.6-2.7 overrides per human arm
(`review_sim` block A). So these are reported as help / harm / neutral counts with exact binomial
(Clopper-Pearson) intervals. This n cannot show that his review has no value, and nothing in this
run reads non-significance as an autonomy signal.

**Power (all synthetic; the world models differ, so ranges are shown).**

| Contrast | Result | Source |
| --- | --- | --- |
| Attention, registered "Less" rule, ratio 0.7, log SD 0.4-0.8, pair-shared share of decision variance 0-0.5 | 0.44-0.83 (0.79 under the synthesis assumption) | `rev_sim`; `review_sim` D |
| Same, ratio 0.8 | 0.24-0.49 | `rev_sim`; `review_sim` D5 |
| Attention, log-minutes t alone, ratio 0.7 | 0.48-0.998 over the same grid | `rev_sim` |
| Arm 5 vs 3 quality, effects in the synthesis world (-0.03 to -0.09 `R_rand`) | 0.12-0.27 | `synth`, `review_sim` E |
| Arm 5 vs 3 quality, large recommendation gap, Joshua keeps rec >= 93% | 0.46-0.75 | `override_check` |
| Arm 5 vs 3 quality, the drafts' world models | 0.18-0.95, rising with effect size and with how often he keeps the recommendation | mvp, validity, autonomy |
| Harm caught at the registered bar (one-sided 0.10): mildly / much worse arm 5 | 0.15-0.17 / 0.35-0.39 | `review_sim` C; `rev_sim` |
| Machine contrast S1, 60 paired | 0.12-0.40 at 11-42% regret cuts; 0.67-0.96 at 47-71%; 0.77-0.99 in the mvp world | validity, autonomy, mvp |
| Null size: decomposition with pair-flip / with t / direct t | 0.043 / 0.040-0.066 / 0.038-0.060 | `synth` |

Reading. The attention rule's power depends on timing noise, which 4 practice decisions cannot
estimate. The report states the observed SD of paired log differences and the power the rule had
at that SD, from the frozen sizing script. If the observed SD is above 0.6, a "not determinable"
attention verdict is worded "underpowered at the observed spread". The verdict rule does not
change. Quality differences between his two arms show only when large and he mostly keeps the
recommendation.

**What results mean (registered action table, decision 14).**

| Quality \ Attention | Less | Not determinable | More |
| --- | --- | --- | --- |
| Better | register the selective-supervision experiment, with a live quality stop in it | register it; re-measure attention there | his ruling, trade-off shown |
| No difference detected | register the selective-supervision experiment with a live quality stop in it, stating that non-inferiority was not shown and that this guard misses most harm at n = 30 | point ratio above 0.80 (reduction below 20%): no further work on the arm-5 presentation for this class (`Pilot acceptance layer.md:322, 352`). Point ratio 0.80 or less but test not significant (inconclusive): one justified, bounded extension, capped before registration, or stop, by his ruling (`:325, 353`) | stop the arm-5 path |
| Worse | stop the arm-5 path; no attention claim | stop | stop |

Synthetic check of the "No difference / Less" cell (`rev_sim`, attention ratio 0.7, 400 worlds):

| World | Register as written | With the point-estimate guard |
| --- | --- | --- |
| Mildly worse arm 5 | 0.67 (0.60 in `review_sim`) | 0.30 |
| Much worse arm 5 | 0.37 (0.40) | 0.12 |
| Better arm 5 | 0.87 | 0.33 |
| Equal arms | 0.73 | 0.33 |

The point-estimate guard registers only if the decomposition estimate is not above zero and his
arm-5 override harms do not exceed helps. It costs about as much good registration as it blocks
bad. Registering an experiment is not adopting arm 5, so the recommended wording puts the quality
stop inside the next experiment. Decision 14 offers the guard instead.

**What n cannot show.**

- Quality differences between his two arms smaller than large, reliably.
- Rare consequential errors: zero in 30 still allows about 10% (rule of three).
- When his involvement helps, conditional on features: about 1-2 helps and 1-2 harms per human arm
  are expected.
- Anything beyond these 25 recipes, this target, this budget and one token ratio (5xC), all stated
  as limits by the paper's authors (datadecide reader). Claims cover these decisions only.
- His learning curve, long-run upkeep, or anyone but Joshua.

---

## 7. Minimum viable implementation

The smallest build that answers "is the Prefrontal protocol not detectably worse than the existing
workflow on quality while cutting attention, for one decision class":

1. `decengine/` as in 3.1: about 1,300 lines of code and 1,300 of tests.
2. `experiments/datadecide/`: evidence, construct, heuristic, render, synthetic, mapping, target,
   probe scorer, about 650 lines plus 550 of tests. Custodian schema and extract scripts, about
   200 lines, with pyarrow imported only inside the reading function; a test imports them without
   pyarrow. `target_v.py`, about 100 lines plus 100 of tests.
3. Two prompt-and-render pairs (arms 2 and 4) and the probe prompt. No arm code.
4. CI tests. The 200-world coverage checks call the pure evaluate and stats functions in memory,
   and exactly one world runs end to end through ledger and console. Measured rehearsal time on both
   jobs is reported in the integration PR, against limits of 10 and 20 minutes
   (`.github/workflows/tests.yml:14, 34`). On this machine 700 `append` calls took 8-22 s, so 200
   worlds through the ledger would exceed the Windows limit.
5. `descriptive.py`, run after the analysis, outside the frozen exact-match set.

Basis: calibration-registration is about 1,950 lines of code and 1,800 of tests for a narrower
scope (calibration reader; feasibility reviewer's count on `origin/main`). The regions this plan
copies come to about 530 lines, leaving about 770 for eight new engine modules. The line counts are
judgement and may be low.

**Deliberately not generalised or built yet.** Each waits until a second experiment needs it.

- An adapter protocol class and a generic-registration test (I7).
- Tool-using or multi-turn agents, subprocess arms, and their dispatcher.
- Actions other than `choose_one`; extra evidence; new evaluation runs.
- More than one transport or provider.
- Sealed storage, encryption, salted commitments.
- A transcript audit gate (tool-free arms make it unnecessary).
- Worldview beliefs, Attention, consolidation; probability forecasts in arm 4 (goal 2 first).
- Several experiments per ledger, concurrent writers.
- A web UI or dashboard.
- A second deterministic baseline (scaling-law fits), per-item bootstrap from eval-instances (about
  123 GB), a length-matched neutral control arm, a decision-time justification judge.
- A live selective-supervision router.

---

## 8. Phased roadmap

Each handoff has one owner, one branch and a done check the next owner can run. A Claude session
merges its own PR only under the agent-merge conditions (`AGENTS.md:102-134`):

- both CI jobs green on the reviewed head;
- Codex's clean code review;
- Codex's clean security review where a B rule fires;
- threads resolved;
- merge pinned to the head SHA.

Codex's PRs are Joshua's to merge. Each handoff records its actual session hours in its PR body, so
that "at what cost" is answered for the engine itself.

| # | Handoff | Owner | Inputs | Outputs | Done check and test | Review | Rules | Merges |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0 | Custodian check | Codex | none | written answer: cloud environment with huggingface.co access and pyarrow, yes or no; no download | answer quoted in the G0 packet | | | |
| **G0** | **Ruling: decisions 1-6** | Joshua | packet: <= 350 words visible, goal 9 text in `<details>` | his words | recorded in H0 | | | |
| H0 | Record | Claude | G0 words | goal 9 in `docs/goals.md`; rulings rows; plan as `experiments/datadecide/PLAN.md`; sizing scripts and outputs in `experiments/datadecide/sizing/` | `tests/test_rulings_log.py` passes; sizing scripts re-run with `python -I` reproduce their outputs | Codex code | none | Claude |
| **G0b** | **Ruling: decisions 7-18** | Joshua | packet: one visible line per decision, options in `<details>` | his words | recorded in H0b | | | |
| H0b | Record G0b | Claude | G0b words | rulings rows; spec values filled where ruled | rulings test passes | Codex code | none | Claude |
| H1 | Engine core + toy rehearsal | Claude E | H0b | `decengine/` minus transport; a domain-free toy adapter and a minimal fake stream | engine faults 4-7, 11-13, 15-17, 19-21, 26 refused; I1-I4, I6, I8 pass; every refusal test shows the ledger did not grow | Codex code; Codex re-derives `stats.py` outputs on toy data | none expected | Claude |
| H2a | Transport | Claude E | H1 | `transport.py`, fake-transport tests, planted-key test | faults 8-10 and 22; no test calls a model | Codex code + security | B7, B8 | Claude |
| H3a | DataDecide application | Claude E | H1 | evidence, construct (section 5 algorithm), heuristic, render, screen words, synthetic generator, probe prompt and scorer | faults 1, 3, 23-25; construct deterministic by seed; construction tests incl. ties and missing aux | Codex code | none | Claude |
| H2b | Arm 4 protocol | Claude P (fresh, checklist) | decision 3; synthetic packets from H3a | `arms/prefrontal-v1/` | output parses on synthetic packets via the fake transport; I2 | Codex code | none | Claude |
| **G1** | **Ruling: decisions 19-21** | Joshua | short packet | his words | recorded | | | |
| H2c | Arm 2 prompt | Codex C1 (checklist; never opens the paper) | decision 20; synthetic packets from H3a | `arms/ordinary-v1/` | parses on synthetic packets; I2 | Claude | none | Joshua |
| H3c | Schema report | Codex C2 (after H2c merges) | G1 schema-read approval | structure-only report; request URLs; allowlists; expected row counts; step grid; feasibility of the filtered route | report holds no metric value (test); fixtures built from it | Claude | B8 | Joshua |
| H3b | Mapping, target, custodian code | Codex C2 | H3c | `mapping.py`, `target.py`, `extract.py` (incl. `--reveal`), revision lookup through the HF API (no data) into `spec.json` | fault 2; allowlist tests; lazy-import test; keys exist in the H3c sample | Claude | B8 | Joshua |
| H3d | Second target | Claude V (fresh, checklist) | registration text, H3c report | `target_v.py` | identical outputs to `target.py` on all fixtures | Codex code | none | Claude |
| R | Integration rehearsal | Claude E | H1-H3d | full section 9 world; measured CI time | E1-E6 | Codex code; Codex reproduces the rehearsal report | none | Claude |
| **G2a** | **Approve the registration; instrument spend <= $15; exposure declaration; scoped key** | Joshua | registration summary <= 350 words | his words; scoped key provisioned by him, as ruled in decision 19 | recorded in the freeze PR | | | |
| H4 | Transport check, freeze, instrument run | Claude E | R, G2a, key | transport-check output pasted; commit A, commit B, merge commit M, then `seed_bound`; instrument ledger; his 4 practice decisions | usable >= 95%; render <= 350 words; console intervals recorded; tokens measured; freeze test recomputes hashes | Codex code | none | Claude |
| (amend) | At most one amendment | Claude E | a recorded defect | his words; new hashes | defect only; after evidence exists, protected hashes unchanged | Codex code | | Claude |
| **G2b** | **Named download** | Joshua | source, revision, the four shard names, 693,325,464 bytes, both fetches (extraction and reveal), pyarrow install, custodian route | his words | recorded | | | |
| H5a | Custodian extraction | Codex C2 | G2b | `evidence.csv` and manifest, delivered off GitHub (to an unmerged branch with no PR) | allowlist and count checks pass, counts-only output | Claude (local) | B8 if script changes | after T_B: Joshua |
| H5b | Construct, probe | Claude E | H5a | `decision_set`, `assignment`, packets, `probe_result` (local ledger) | probe pass; construction checks | Codex after T_B | none | after T_B |
| **G2c** | **Start, with the counted cap** | Joshua | instrument tokens, projected cost, cap by formula, probe result | his words | ledger `operator_act` | | | |
| H5c | Machine run | Claude E | G2c | 180 recommendations; agent head on the issue (T_A) | 60 finals per arm incl. unusable; spend <= cap; I5 run locally and recorded | Codex after T_B | none | after T_B |
| H6 | Human run | Joshua (console); Claude posts heads | H5c | 60 human finals; a head per session; final head (T_B) | ledger reads clean; deadline rule applied | Codex after T_B | none | after T_B |
| H7 | Reveal, score, report | Codex (outcomes, `target_v.py` run, re-derivation), Claude (score, report) | final head | run files PR per decision 18; `outcomes.json`; `REPORT.md` | outcomes byte-identical; Codex's script matches every registered number exactly | cross | B8 (fetch) | Codex PR: Joshua; report: Claude |
| **G3** | **Ruling: action per the registered table** | Joshua | report <= 350 words | his words | recorded | | | |

Dependencies:

- H3a comes before H2b and H2c.
- G1 (decision 20, who writes arm 2's prompt) comes before H2c.
- H2c merges before C2 starts H3c.
- The scoped key is provisioned at G2a, not G1: nothing before H4's transport check calls a model.
- H1, H2a and H3a touch disjoint files, but H2a and H3a need H1's types.
- H2b must be a different session from E.
- No goal-9 PR is open between T_A and T_B.

The test starts at the first counted `call_send` in H5c. After that any change to a frozen file is a
new registration (`REGISTRATION-DRAFT.md:772-776`).

---

## 9. Acceptance criteria, failure conditions and synthetic rehearsal

**Engine acceptance (before any real data).**

- E1. The integration rehearsal passes on both CI jobs, with measured times reported.
- E2. Every planted fault below gives its registered result, and a refusal leaves the ledger
  unchanged except for a recorded refusal.
- E3. Planted effects are recovered as stated below, in memory over 200 worlds; one world runs end
  to end.
- E4. Independence tests I1-I6 and I8 pass.
- E5. Codex re-derives one synthetic run's evaluation and verdicts with its own script, exactly,
  under the registered draw order.
- E6. In the practice session every interval carries `utc` and `mono`, pause works, and a planted
  missed stop gives NOT TIMED.

**Experiment acceptance (the counted run is valid).**

- X1. Every agent arm has 60 finals and every human decision a final, missing ones scored as
  registered; at most 6 unusable per agent arm.
- X2. No leak deviation beyond the removed-pairs limit; every attestation question (section 5,
  "What Joshua sees", item 3) answered "no".
- X3. The agent head and the final head were posted before `outcomes_derived`.
- X4. Outcomes come from shards whose SHA-256 match the manifest, and `target.py` and `target_v.py`
  agree byte for byte.
- X5. Codex's re-derivation matches every registered primary and Holm-family number exactly.
  Descriptive tables are outside X5.
- X6. At most 6 of 30 pairs have a NOT TIMED interval in either arm.
- X7. Spend stayed at or under the cap.

**Stop rules (registered).**

1. A 1B value or an outcome-bearing file reaches an arm or Joshua before the final head. Record a
   `deviation` and stop the affected arm. The affected pairs leave the primary and attention tests
   (section 6). Above 6 removed pairs, the verdicts are "not determinable". Nothing restarts on the
   same decisions. A label-to-name map reaching Joshua is recorded but is not a stop, because name
   blinding toward him is not claimed (decision 17).
2. The identification probe is positive: do not start with that model and packet design.
3. More than 6 of 60 unusable finals in an agent arm, or more than 6 of 30 pairs with a NOT TIMED
   interval: that arm's comparisons, or the attention measure, are "not determinable".
4. Spend reaches the cap: no further sends; unrun decisions count as missing. Interleaving spreads
   them over both arms.
5. The run deadline passes: `deadline_closed`; score as it stands.
6. After session 3, if his cumulative counted minutes exceed 1.5 x (30 x the practice median
   minutes per decision + 3 x 3 minutes), pause and ask him. The practice median is read from the
   instrument ledger by a registered formula.
7. Any frozen-file drift after the first counted send: every command refuses; a change is a new
   registration. Gate Canary's mid-run amendment was withdrawn (`docs/rulings.md:159`).
8. Frozen code fails on real evidence and the restricted amendment cannot fix it: stop, record a
   `deviation`, new registration.
9. `target.py` and `target_v.py` disagree at the reveal: every verdict "not determinable" pending
   his ruling.

**Rehearsals (CI, stdlib, no network, no DataDecide bytes).** H1 runs a toy rehearsal with a
domain-free adapter and covers only the engine's own refusals. R is the integration rehearsal.

*World.* 25 synthetic recipes with known true values, from the section 6 model. Rows follow the
H3c-reported DataDecide schema and include synthetic 1B, 750M and `large aux` rows, so the
allowlist is exercised. Synthetic names. Curves carry planted crossovers. A fake custodian holds
the synthetic outcome table.

*Scripted arms.*

- an oracle, an anti-oracle, a random arm and the real heuristic;
- arms 2 and 4 through a fake transport returning canned streams, including malformed JSON, a wrong
  model id, a cut stream, a rationale naming a recipe family, and an unusable final;
- a simulated Joshua driving the console with scripted keys and clock steps, keeping the
  recommendation with a set probability.

*Planted effects and what must be recovered.*

| Planted | Must show |
| --- | --- |
| Oracle, anti-oracle | regret exactly 0 on every decision; the maximum exactly |
| Random arm | mean within 3 SE of its analytic expectation |
| Arm 4 better than arm 2 by a known amount | S1 interval covers the truth in at least 90% of 200 worlds (in memory) |
| Null world | pair-flip size in [0.03, 0.07] over 2,000 worlds (local run, recorded in the freeze PR) |
| Minutes ratio 0.6 | attention "Less" in at least 90% of 200 worlds (in memory) |
| Simulated Joshua always keeps the recommendation | all overrides "agree"; `R5 = r4`, `R3 = r2` |

*Planted faults (each must be refused or flagged, each with a test).*

| # | Fault | Result | Built in |
| --- | --- | --- | --- |
| 1 | A 1B, 750M or `large aux` row, or a params or seed string outside the allowlist, in the evidence input | builder refuses | H3a |
| 2 | A `macro_avg`-named file in the custodian input | refused | H3b |
| 3 | A recipe name inside a packet | refused | H3a |
| 4 | Different packet hashes for arms 2 and 4 on one decision | run refuses | H1 |
| 5 | A frozen file changed after the first counted send | every command refuses | H1 |
| 6 | A `shown` before its source recommendation or the agent head | refused | H1 |
| 7 | A second final for one (decision, arm) | refused | H1 |
| 8 | Malformed JSON, a choice not among the labels, or a stream cut after the answer | unusable, worst regret | H2a |
| 9 | A stream cut before the answer | re-send allowed, at most 3 sends | H2a |
| 10 | A different reported model id | unusable | H2a |
| 11 | `outcomes_derived` before the final head | refused | H1 |
| 12 | A decision after `deadline_closed` or after the final head | counted missing | H1 |
| 13 | An edited, reordered or truncated ledger | `read` refuses | H1 |
| 14 | A tampered seed | Codex's re-derived assignment mismatches | R |
| 15 | `decengine` imports `judgment`, or an arm folder holds a `.py` | I1 or I2 fails | H1 |
| 16 | An `arm` field in the evaluator input | refused | H1 |
| 17 | A clock running backwards, or an open interval at submit | NOT TIMED; the pair leaves the attention ratio for both arms | H1 |
| 18 | An off-by-one planted in a copy of the evaluator | the second-route comparison flags it | R |
| 19 | The console showing an arm other than the assigned one | refused | H1 |
| 20 | An entry point that fails while exiting 0 | a test asserts a non-zero exit | H1 |
| 21 | A recommendation containing a screened word | the rationale never reaches the screen; deviation recorded | H1 (toy words) |
| 22 | A planted fake key | it appears in no ledger or response file | H2a |
| 23 | A probe decision_id or label in the counted set | refused | H3a |
| 24 | An amendment after `evidence_manifest` that touches a protected file | refused | H3a, R |
| 25 | An unusable source recommendation | "No recommendation available" shown in both arms; excluded from VoR counts | H3a, R |
| 26 | An override reason, attestation answer or self-correction written into a ledger body | refused; only its salted `private_sha` is accepted | H1 |

*Pass.* Every row behaves as stated, and Codex reproduces the rehearsal report. A failure blocks
G2a.

*Instrument run (after the freeze, own ledger).*

- 10 synthetic packets through the real transport to arms 2 and 4 (20 calls), plus Joshua's 4
  practice decisions.
- Pass: usable >= 95%, render <= 350 words, console intervals recorded.
- The measured tokens feed the counted cap formula, and the practice median feeds stop rule 6. A
  failed pass condition allows the one amendment.
- High tokens are not a failure: G2c shows him the projected cost, and he may decline to start,
  which makes any later attempt a new registration.
- Never scored against any outcome.

---

## 10. Estimates

**Engineering effort.** Judgement, with no recorded-hours precedent in the repository (git holds
commit times only). Anchors: the line counts in section 7; calibration's 16 commits since
2026-11-21 with goal 2 still unfrozen (calibration reader); the three drafts' estimates (30-40,
28-49 and 42-66 Claude hours).

| Phase | Claude hours | Codex hours | Sessions |
| --- | --- | --- | --- |
| P0, H0, H0b record | 2-3 | 0.5-1 | 2 |
| H1 engine core + toy rehearsal | 14-20 | 3-5 | 3-5 |
| H2a/b transport, arm 4 | 5-8 | 2-3 | 2 |
| H2c arm 2 prompt | review 1 | 1-2 | 1 |
| H3a application, construction, probe, screen | 8-12 | 2-3 (review) | 2 |
| H3b/H3c mapping, target, custodian, schema | review 2 | 4-6 | 2 |
| H3d second target | 3-5 | 1 (review) | 1 |
| R integration rehearsal | 3-5 | 1-2 | 1 |
| H4 freeze + instrument | 3-4 | 1 | 1 |
| H5 custodian, construct, probe, machine run | 1-2 | 2-3 | 1-2 |
| H6 human run (heads) | 1 | 0 | 1 |
| H7 reveal, score, report | 3-4 | 3-5 | 1-2 |
| **Total** | **42-63** | **19-30** | **17-22** |

Calendar: 4-7 weeks, bounded by review rounds, his rulings and 6 sessions at most one a day. No
completed precedent in the repository supports this; goal 2 has been in draft since 2026-11-21, and
goal 7 was frozen 2026-11-22 with no probe run on `main`. The goal 9 fail rule's 8-week freeze
limit makes the estimate checkable.

**Operating cost.** Prices: `claude-opus-5-5` at $4 per million input and $20 per million output
tokens. The feasibility reviewer read these from Anthropic's official pricing page on 2026-12-14;
this revision did not re-fetch it. Thinking cannot be turned off on this model, and `high` effort
is proposed, so output tokens are the main uncertainty and are measured in the instrument run.

| Item | Calls | At 6k / 10k output (arm 2 / arm 4) | At 20k output each |
| --- | --- | --- | --- |
| Arm 2 (4k in) | 60 | $8.2 | $25.0 |
| Arm 4 (7k in) | 60 | $13.7 | $25.7 |
| Instrument run | 20 | about $3.6 | about $8.4 |
| Identification probe (4k in, 4k out) | 6 | about $0.6 | about $0.6 |
| Transport check | 2-3 | under $0.5 | under $0.5 |
| Arm 1; human arms | — | $0 | $0 |
| **Total** | | **about $27** | **about $60** |

**Caps (decision 19).** Under $1 before the freeze (transport check only). $15 for the instrument
run. Counted cap = 2 x the counted cost projected from the instrument run's measured tokens, with a
ceiling of $120 he approves at G2c. Re-sends (at most 3, only after no-response) could triple
counted calls in the worst case; the cap stops sends and counts the rest missing. Counting follows
his rule: fresh input plus cache writes plus output, cache reads reported apart
(`docs/rulings.md:142`). Agent build sessions run on existing Claude Code and Codex use; their
tokens are reported, not billed to these caps.

**Compute and storage.** The custodian downloads 693,325,464 bytes twice (extraction and reveal),
unless the filtered datasets-server route serves extraction. The default seed alone has
470,250 / (14 x 25 x 66) = 20.4 checkpoints per run (datadecide reader's row counts). So
`evidence.csv` holds about 25 x 10 x 3 x 20 = 15,000 rows of about 11 values, about 1.5-3 MB.
Unaggregated rows at or below 150M would come to about 1.3 GB, which is why `extract.py` aggregates.
Ledgers of about 50 and 700 entries and about 200 raw responses come to under 10 MB. No GPU.

**Operator attention (Joshua), minutes.**

- *Decision minutes.* Goal 7's logged P1 review minutes were 6.59, 3.48 and 23.28 per arm. The
  23.28 was logged while he says he was distracted and that the real figure was 7; the primary rule
  counts it. These come from the unmerged branch `origin/claude/goal-7-results-2`,
  `experiments/boundary-eval/RESULTS.md:773, 780-782`; `main` records no operator minutes. That
  task was a code-PR review.
- *Reading floor.* Here a decision means reading a numeric packet of up to 900 words plus a
  recommendation of up to 350. At an assumed 200-250 words per minute (an assumption, not a repo
  figure), that takes 5.0-6.3 minutes before any thinking.
- So 4-12 minutes per decision is used.
- Non-decision rows have no repository precedent.
- G2a re-estimates from the measured practice minutes.

| Item | Minutes |
| --- | --- |
| G0 rulings (6 decisions) | 30-45 |
| G0b rulings (12 decisions) | 30-60 |
| G1 rulings | 10-20 |
| Exposure declaration | 5 |
| Reading arm 2's prompt and arm 4's protocol (upkeep, charged to those arms) | 15-25 |
| Practice (4 synthetic decisions at 4-12 + console check) | 26-58 |
| G2a (with the scoped key), G2b, G2c approvals | 20-40 |
| Merging Codex's PRs (about 5) | 15-25 |
| 60 counted decisions at 4-12 minutes | 240-720 |
| Session overhead (6 sessions x 3 min) | 18 |
| Report and G3 ruling | 20-30 |
| **Total** | **429-1,046 (7.2-17.4 hours)** |

The experiment costs far more of his attention than 60 DataDecide choices are worth. That is the
price of the evidence, and it is the figure the selective-supervision experiment should cut.

---

## 11. Progressive autonomy and the future selective-supervision experiment

**The autonomy ladder.** L0: Joshua decides alone (not run). L1: he reviews every agent
recommendation (arms 3 and 5). L2: he reviews only selected ones (next experiment). L3: the agent
alone (arms 2 and 4). This run measures L1 and L3 on the same decisions and gives L2 policies
counterfactual counts.

**What this run can say about his involvement.** For each of his 60 decisions the ledger holds the
recommendation he saw (recorded and time-anchored first), his final, his minutes and both regrets.

- Value of review per decision, `VoR = regret(rec) - regret(final)`, is exactly identified. The
  report gives unconditional counts per arm: helped (VoR > 0), harmed (VoR < 0) and neutral, with
  exact binomial intervals. Decisions with an unusable source recommendation are excluded.
- Synthetic expectation: about 2.6-2.7 overrides per human arm and about 1.3 helps and 1.4 harms per
  30 under the null (`review_sim` block A); a draft's world gave 2-3 helps and 1-2 harms
  (`autonomy_decomp_sim`). These are too few to estimate when his review helps, conditional on
  stratum, D, the escalate flag or departure from the default. Those breakdowns are shown as raw
  counts, labelled descriptive, and are not estimates.
- "Unnecessary" is not judged after the fact ("he kept it"), because review has option value even
  when it changes nothing. It is defined only through the policy frontier below.

**Shadow review policies.** A small family registered in advance, each giving regret = his final
where reviewed and the recommendation elsewhere, and minutes = his review minutes where reviewed,
zero elsewhere:

- review if the recommendation departs from the default (both arms);
- review hard-stratum decisions only (both arms);
- review if arm 4's `escalate` is set (arm 4 only; arm 2 declares no such field).

Confidence-gated policies exist only if decision 3 picks a forecasting arm 4. They then depend on
goal 2, which decides whether Prediction stays in the product (`docs/goals.md:141, 149-150`). The
frontier is reported as counts per policy, with no ranking. The stated assumption is that his
behaviour on a reviewed decision does not depend on the policy; the next experiment tests that
live. Fitting a gate on this run's outcomes and judging it on the same data would be circular, so
any gate is a hypothesis for the next registration.

**Sizing the next experiment.** To estimate the share of helpful overrides a flag captures to within
about ±0.2, about 20 help events are needed: about `20 / help-rate` decisions, so about 200 at a
help rate of 0.10 and about 400 at 0.05. His minutes then scale with the flag rate, not with n. An
autonomy reading (that his review adds nothing on a class) needs a registered equivalence-style
criterion with its power shown first; this run registers none.

- If helps and harms are both rare and about equal, the next experiment tests L3 with spot checks,
  under a registered equivalence criterion.
- If helps outnumber harms and fall in flagged decisions, the next registration freezes one routing
  policy and tests it prospectively: "Prefrontal, with Joshua only when escalated", against
  "Prefrontal alone" and "Joshua on every decision", with a live quality stop.
- Machine arms are cheap. A later run can add machine-only decisions to sharpen S1 and S5 at no
  operator cost, under a new registration.

**Reusing DataDecide.** After the reveal, Joshua knows which recipes did well at 1B, so a later
DataDecide run could not blind him. The next human experiment needs a new domain or a new held-out
target. A second domain is when the adapter protocol earns its place. T1-T4 stay reserved for goal 2.

---

## 12. Risks and threats to validity

| # | Threat | Control in this plan | Status |
| --- | --- | --- | --- |
| T1 | Outcome leak to agent arms via disk or web | tool-free single requests; no 1B byte reachable before the final head | closed |
| T2 | Leak to Joshua via the web, the HF viewer or prior reading | exposure declaration; attestation ("ever", then "since"); names not claimed blinded toward him, and visible rows can be looked up on HF; aggregate priors he may hold are recorded and accepted, so the report does not claim the default's base rate was unknown to him | open: honest-participant assumption |
| T3 | Model contamination (memorised results or aggregates) | opaque labels; probe with exact and family scoring; pre-render screen | partly open: recall below about 3x chance and family recognition on under 20-30% of labels usually pass; aggregate priors in the models accepted |
| T4 | One Windows user | seal by absence; cloud or filtered route | open in the local fallback: 1B bytes reach the shared user during extraction |
| T5 | Builders tune to outcomes or packets | freeze before real evidence; protected-file hashes after it; outcomes not computed before the final head | partly open: the amendment's author may see real packets |
| T6 | Evaluator not independent | `target_v.py` by Claude V must match byte for byte; Codex re-derives statistics | partly open: Codex C1 writes arm 2, and Codex C2 holds custody, mapping, target and re-derivation |
| T7 | Intervention leaks into infrastructure | I1-I6, I8; separate builders; minimal Recommendation schema | closed by tests |
| T8 | Learning and order effects on Joshua | pair members adjacent; arm order balanced 15/15; random pair order; trend reported | partly open |
| T9 | Diffusion: method or recipe-level reasoning carried from arm 5 to arm 3 | pair members share no recipe; no-interference registered as an assumption; descriptive checks by order and by shared recipe | open; biases toward no difference; low power |
| T10 | Fatigue | 10 decisions per session; at most one a day; pace pause | partly open |
| T11 | Arm parity 2 vs 4 | same model, packet, tools; Codex writes arm 2; no Prefrontal fields required of arm 2 | open: arm 4 may be "a longer prompt" (construct) |
| T12 | Human-arm parity 3 vs 5 | same packet; same screen; same unusable-source display | open: render length differs by design and counts in attention |
| T13 | He knows which arm he is in | unavoidable; outcomes are mechanical | accepted |
| T14 | Noise at the target | k = 4; raw regret primary; pooled tau; fitness line with registered wording | partly open |
| T15 | Low power at 30 pairs | harm-guard verdicts; action table states the guard's limits; "not determinable" registered | open by nature |
| T16 | Registration drift | two-commit freeze; drift refusal; one amendment, restricted after evidence | closed |
| T17 | 60 decisions share 25 outcome values; recipes recur about 9.6 times | S-family p-values conditional on these decisions; leave-one-recipe-out range | accepted limit |
| T18 | Attention mismeasured | console timing minus pauses; NOT TIMED; corrections only in sensitivity; 20-minute capped table; observed SD and power reported | partly open |
| T19 | Silent model re-serve over days | machine run in one sitting; reported model id checked | partly open |
| T20 | Wrong outcome mapping | H3c keys; shared `mapping.py`; second implementation; mismatch = not determinable | partly open: a shared misreading of the registration would pass both |
| T21 | He breaks protocol | deviation record with registered handling; attestation covers run files and threads | open |
| T22 | Pinned HF revision unavailable at reveal | any copy with matching shard SHA-256; else "not determinable" and his ruling | low likelihood, accepted |
| T23 | Ceremony cost exceeds the experiment | gates batched; 8-week freeze limit in the fail rule; goal 2 in draft since 2026-11-21 | watched |
| T24 | Review apps or PR threads show run content during the run | run files off GitHub until T_B; heads on an issue; no goal-9 PR open between T_A and T_B | partly open |
| T25 | Publishing his behavioural data in a public repo | decision 18 | open until ruled |
| T26 | Frozen code meets unseen real data | H3c schema before the freeze; restricted amendment; stop rule 8 | partly open |
| T27 | Goal 2 cuts Prediction | recommended arm 4 has no forecast; confidence policies marked dependent on goal 2 | closed under decision 3 (a') |

---

## 13. Open decisions requiring his ruling

Each packet shows one visible line per decision with its recommendation and reason; options sit in
`<details>` (`AGENTS.md:32-48`).

**Batch G0 (before any build).**

1. **Goal 9.** Options: add as drafted in section 2; add with edits; defer. *Recommend add as
   drafted,* because no goal covers this work and goals change only by ruling.
2. **Build authorisation.** Options: H0-R now with no spend, no download and no key, each later step
   ruled separately; or everything at once. *Recommend the first,* because everything up to the
   freeze runs on synthetic data and structure-only reads.
3. **What arm 4 is.** Options:
   - (a') one frozen call: INQHIORI gate, one hypothesis, an action per evidence outcome (The Order),
     a commit/stop/escalate judgment, no forecast, no Worldview;
   - (a) (a') plus a probability forecast;
   - (b) (a') plus beliefs he promotes before the run;
   - (c) a multi-step agent.

   *Recommend (a'),* because a forecast would presume Prediction stays in the product before goal 2
   rules; if goal 2 later cut Prediction, (a)'s results would describe a retired artifact.
4. **Comparator and human-arm form.** Arm 3 is "the existing workflow" (`docs/goals.md:82`). Both
   human arms review a recorded recommendation, with no follow-up chat and no own pick first.
   *Recommend yes,* because an agent proposing and him ruling is how the repository works today, and
   chat would open a web path to 1B rows.
5. **Custodian route.** Options: Codex cloud (if P0 says yes); filtered datasets-server reads (if H3c
   shows them practical); local quarantine; Joshua runs the download. *Recommend Codex cloud if P0
   confirms it, else the filtered route,* because only these keep 1B bytes off the shared user; the
   local fallback is stated as such.
6. **Placement.** New top-level `decengine/`; the application and this plan in
   `experiments/datadecide/` (`PLAN.md`), not `docs/plans/`, which is goal 4's build order; sizing
   scripts in `experiments/datadecide/sizing/`; tests in `tests/decengine/` and `tests/datadecide/`;
   stdlib only; `minexp/ledger.py` imported unchanged. *Recommend yes,* because it fires no A rule,
   needs no CI change and keeps goal 2's hash pin.

**Batch G0b (before H1 and H3, because code depends on them).**

7. **Decision unit and probe.** k = 4; opaque labels; probe on 6 recipe-disjoint probe-only sets with
   exact and family permutation scoring, stop at p <= 0.005 on either. *Recommend as proposed,*
   because k = 4 had more power in two synthetic worlds and the family score catches what exact
   names miss.
8. **The stop.** Options: (a) the heuristic's pick is the marked default and choosing it is the
   stop, warranted if its regret <= tau; (b) a random incumbent with a KEEP action; (c) no stop.
   *Recommend (a),* because his decisiveness measure counts warranted stops and the stop scores the
   default's regret.
9. **Evidence budget.** Options: up to 150M; up to 530M; two strata. *Recommend 150M,* which keeps
   the evidence far below the target scale and the packet readable.
10. **Construction and difficulty mix.** The section 5 algorithm: recipe-disjoint pairs, balanced use,
    hard-weighted among 200 candidates, 20 lowest-D pairs as the hard stratum. Options: as proposed;
    unweighted; all hard. *Recommend as proposed,* because it held balance and disjointness in every
    synthetic world and still weights toward hard decisions.
11. **Target, tau, quality reading and missing.** The OLMES macro seed mean at 1B; pooled tau;
    "independently justified" proxied by regret <= tau and "consequential error" by regret > tau,
    which merges two of his three quality parts (section 5); missing = worst in set. Options: as
    proposed; add a blind decision-time justification judge. *Recommend as proposed, with the
    departure stated in the report,* because a judge adds an arm, cost and its own validity question.
12. **Quality verdict rule.** Options: (a) three-valued harm guard with the pair-flip test (Better
    p < 0.05; Worse p < 0.10); (b) non-inferiority at 0.25 `R_rand`; (c) non-inferiority at 0.25 x
    arm 1's regret. *Recommend (a).* In synthetic runs (b) passed a truly harmful arm 5 about half
    the time, and (c) passed only about 19% of equal-arm worlds, so its usual result is the same
    "not shown" that (a) reports.
13. **Attention rule and bars.** Console timing minus pauses, uncapped, 20-minute flag; test on review
    minutes with a total-minutes interval beside it; Less needs t at one-sided 0.05 and a point ratio
    of 0.80 or less; More needs only t; Worse at 0.10. Under a complete null that gives a stop
    verdict in 0.15-0.18 of synthetic worlds. Options: these asymmetric bars; symmetric bars.
    *Recommend asymmetric,* because the guard should err toward stopping.
14. **Action table (section 6), copied into goal 9's "Decides" line.** Options for the "No
    difference / Less" cell: register the next experiment with a live quality stop inside it; or
    register only if the point estimate is not above zero and harms do not exceed helps. *Recommend
    the first,* because the point-estimate guard blocked about as much good registration as bad in
    synthetic runs (0.87 to 0.33 when arm 5 was better).
15. **Session schedule and run deadline.** 6 sessions of 10 decisions, at most one a day, pair
    members adjacent, arm 3 first in 15 pairs; deadline 28 days after the first counted send.
    *Recommend yes,* because it caps fatigue and leaves room for missed days.
16. **Ledgers and freeze order.** One ledger per run (instrument, counted) and the calibration
    precedent's order. *Recommend yes,* because F13 chose one ledger per run (`docs/rulings.md:81`)
    and an amendment should amend an approved registration.
17. **Name blinding toward Joshua.** Options: (a) not claimed: labels blind the models, and his
    attestation covers 1B results; (b) the custodian draws a recipe-to-ID permutation in the cloud,
    commits only a salted hash, and reveals the map after T_B. *Recommend (a),* because the visible
    rows are public on HF and can be matched to names by value, so (b) adds a salted commitment and
    still rests on his compliance.
18. **What reaches `main` (public repository).** Options: (a) after T_B, aggregate minutes and
    counts, the ledger with his per-decision minutes, and a SHA-256 of the raw console log; his
    override reasons, attestations and the raw log stay off-repo in the salted private sidecar
    (3.6), which the ledger references only by digest, and Codex re-derives from them locally; (b) everything; (c) arm-level results only. *Recommend (a),* because it keeps the
    re-derivation possible without publishing his words.

**Batch G1 (before H2c, H3c and the instrument run).**

19. **Model, effort, key and spend.** *Recommend the same pinned model for arms 2 and 4
    (`claude-opus-5-5` if he agrees), effort `high`, server-side fallbacks off, his scoped key by
    reference, caps of $1 before the freeze, $15 for the instrument run, and a counted cap by formula
    with a $120 ceiling; the run stops without the key.* Parity needs one model; the cap follows
    measured tokens.
20. **Who writes arm 2's prompt.** Options: Codex session C1, which never opens the paper; a Claude
    session other than P. *Recommend Codex C1,* to guard against a weak baseline written by the
    protocol's side.
21. **Schema reads (H3c).** Datasets-server `/statistics` and `/filter` requests limited to visible
    params strings, metric values discarded, request URLs recorded. *Recommend yes,* because it lets
    the frozen code meet the real schema with no 1B byte read.

---

## 14. How this plan was made

- **Readers.** Six readers mapped the repository and DataDecide into structured reports
  (`understand.json`: minexp, calibration, evals, intervention, rules, datadecide). The datadecide
  reader read the paper and Hugging Face cards through a fetch-and-summarise tool, deliberately read
  no metric values, and recorded that one web-search summary carried a 1B-derived aggregate. The
  reports contain outcome-derived remarks and stay out of the repository.
- **Three drafts and a synthesis.** Independent drafts under three lenses (smallest build, validity,
  attention and autonomy), each with its own synthetic simulations, were merged by a judge into
  `synth.md`.
- **Four adversarial reviews.** Statistics and design, blinding and leakage, governance and scope,
  and feasibility and cost reported 58 findings with their own synthetic scripts. This revision
  checked each finding's evidence before acting. It re-read `origin/main` at `6c88017` for:
  - `docs/goals.md:25-160`;
  - `docs/spec/Pilot acceptance layer.md:318-356`;
  - `REGISTRATION-DRAFT.md:260-267, 748-786`;
  - `docs/rulings.md` rows at lines 81, 92 and 142;
  - `.github/workflows/tests.yml`;
  - `minexp/ledger.py:60-101`;
  - `docs/plans/README.md:1-8`;
  - `AGENTS.md:1-8`;
  - `duration-rehearsal-plan.md:34-38`;
  - `docs/security-review.md:134-142`;
  - the goal 7 branch `RESULTS.md` lines 389, 625, 773 and 780-782.

  It also checked the repository's visibility, the local HF cache listing and the auto-memory folder.
  It re-ran `ni_quarter.py`, `flip_cost.py`, `construct_check.py` and `ledger_cost.py` and got the
  reviewers' figures (`ledger_cost` gave 21.8 s against the reviewer's 7.95 s, same conclusion). It
  ran three new synthetic scripts (appendix A).
- **Not read, or only through reader reports:** any DataDecide data, page or paper text; the official
  price page (the feasibility reviewer's fetch is cited); `FREEZE-PACKAGE.md` (PR #60, not on main);
  test bodies; `minexp/audit.py` bodies.
- **Review of this revision.** None yet. Codex's review of this plan, re-deriving its repository
  claims and simulation numbers by its own route, is the next check.

---

## Appendix A. Synthetic simulations used

All are in `C:\Temp\claude\s\059407841542\scratchpad\engine\`, stdlib Python, run with `python -I`.
H0 commits them with their outputs to `experiments/datadecide/sizing/`, so the numbers are backed in
the repository. All parameters are invented; none of these numbers says anything about DataDecide.

| Script | Seed | Worlds | Key results |
| --- | --- | --- | --- |
| `mvp/mvp_power_sim.py` (`mvp/mvp_power_sim.k{2,3,4}.out.txt`) | 20261214 | 1,000 (k=3); 500 (k=2, 4) | Null size 0.05 direct, 0.06 control-variate. Attention 0.45 / 0.74 / 0.96 at ratios 0.8 / 0.7 / 0.6 (log t). k = 2 / 3 / 4 power 0.66 / 0.82 / 0.87. |
| `validity_sim.py` (`validity_sim_output.txt`) | 20261214 | 2,000-4,000 | Noise-floor sets 23% at k = 2, 1% at k = 4. Matched 0.63 vs unmatched 0.61. |
| `ni_sim.py` (`ni_sim_output.txt`) | 20261215 | — | NI at half the heuristic's regret: passes 35% under the null, 25% when arm 5 is worse. |
| `decomp_sim.py` (`decomp_sim_output.txt`) | 20261216 | 3,000 | Decomposition vs direct power 0.29 vs 0.19, 0.48 vs 0.33, 0.72 vs 0.52. |
| `autonomy_power_sim.py`, `autonomy_decomp_sim.py`, `autonomy_hard_sim.py`, `autonomy_decomp_hard_run.py` (`.out.txt`) | 20261214-20261217 | 300-1,000 | Within n = 60 S1 power 0.40 / 0.69 / 0.81 at 42 / 59 / 71% cuts; helped 1.7, harmed 1.2 per 30; hard-half decomposed null size 0.077. |
| `synth/synth_sim.py` (`synth/synth_sim.out.txt`) | 20261218 | 1,000; null attention blocks 500 | Null t sizes 0.047, 0.066, 0.040, 0.044, 0.050, 0.046; pair-flip (400 flips) 0.043. Plausible effects: power 0.16-0.27. Attention log t 0.70 / 0.95 at 0.8 / 0.7; full rule 0.45 / 0.77. Noise-floor share 0.237. Pair-shared log-minute effect SD 0.35 assumed. |
| `synth/override_check.py` (`.out.txt`) | 20261219 | 1,000 | Decomposition vs direct by override rate (section 6). |
| `review-stats/review_sim.py` (`review_sim.out.txt`), statistics reviewer | 20261220 | 400; 200 for F, G | Pair recipe overlap 0.62 under D-neighbour pairing; overrides 2.6-2.7 per human arm; S3/S4 rejection arithmetically possible in at most 0.022 of worlds; harm at 0.10: 0.168 / 0.352; register under harm 0.600 / 0.400; complete-null Worse 0.098, More 0.055; attention rule by SD 0.47-0.79; S1 superpopulation size 0.065 / 0.100 / 0.245. |
| `review-stats/ni_quarter.py` (`ni_quarter.out.txt`) | 20261221 | 1,000 | NI at 0.25x arm 1 regret: 0.190 / 0.064 / 0.011; at 0.5x: 0.392 / 0.152 / 0.045. Re-run by the reviser: identical. |
| `review_blinding/probe_power.py` (`probe_power.out.txt`), blinding reviewer | 20261214 | 20,000 per row | 40-guess exact-only probe stops 0.005 / 0.067 / 0.232 / 0.464 at family recognition 0 / 0.1 / 0.2 / 0.3. |
| `review/flip_cost.py`, `review/construct_check.py`, `review/ledger_cost.py`, feasibility reviewer | 20261220, 20261221, none | — | Two correct flip implementations differ (0.16874 vs 0.17165); old construction balance held in 0 of 2,000; 700 appends 8-22 s. Re-run by the reviser. |
| `revise/probe_rev.py` (`probe_rev.out.txt`), this revision | 20261222 | 2,000, 999 permutations | Per-recipe 24-guess permutation probe: null 0.003, biased guesser 0.001; family 0.2 / 0.3 / 0.4: 0.28 / 0.58 / 0.83; exact 2x / 3x / 5x chance: 0.04 / 0.14 / 0.50. Family chance 113/625 = 0.18. |
| `revise/construct_rev.py` (`construct_rev.out.txt`), this revision | 20261223 | 40 per row, 4 rows, 200 candidates | Balance and disjoint pairs 160/160; 20 or more below-median pairs in 122/160; rejected candidates 18%. |
| `revise/rev_sim.py` (`rev_sim.out.txt`), this revision, imports `review_sim.py` unchanged | 20261224 | 400 | Register under harm 0.67 / 0.37, guarded 0.30 / 0.12; better arm 5 0.87 / guarded 0.33; complete-null stop 0.177; attention "Less" grid 0.44-0.83 at ratio 0.7, 0.24-0.49 at 0.8. |

World model of the synthesis and review runs:

- 25 recipes with true 1B score T ~ N(0, 1); 1B per-seed SD 0.15;
- a recipe-level extrapolation error U ~ N(0, 0.6), shared by every arm;
- arm a picks argmax(T + U - w_a U + N(0, s_a));
- the simulated Joshua overrides to his own reading when its lead over the recommendation exceeds a
  threshold;
- log minutes with a decision effect, part of which the pair may share, plus timing noise.

---

## Appendix B. Review disposition

One line per finding. "Accepted" means the plan changed as stated.

| ID | Disposition |
| --- | --- |
| ST1 | Accepted in part. Pairs are now recipe-disjoint by construction; no-interference is a registered assumption; descriptive shared-recipe check added; T9 covers recipe carryover. Spacing cross-arm shared recipes is not added: by pigeonhole every session repeats at least 15 recipe slots. |
| ST2 | Accepted. Harm power reported at the registered 0.10 bar; P(register given a harmful arm 5) printed (0.60-0.67 and 0.37-0.40); cell relabelled to put a live quality stop in the next experiment; the point-estimate guard offered as decision 14, with its simulated cost. |
| ST3 | Accepted. The "No difference / Not determinable" cell now splits below-threshold (no further work) from inconclusive (one bounded extension or stop, his ruling), citing `Pilot acceptance layer.md:322, 325, 352-353`. |
| ST4 | Accepted. S3 and S4 removed from Holm; VoR reported as counts with exact binomial intervals; non-significance no longer read as an autonomy signal; an equivalence criterion is deferred to the next registration. |
| ST5 | Accepted. Summary and section 6 quote the registered rule's power over log SD 0.4-0.8 and pair-shared share 0-0.5 (0.44-0.83 at ratio 0.7); "reliably" dropped; observed SD and its power reported, with registered wording above SD 0.6. |
| ST6 | Accepted. Registered "No recommendation available" display in both arms; flagged; kept in the primary at worst-in-set; excluded from VoR and frontier; unusable counts per arm reported. |
| ST7 | Accepted. S-family p-values labelled conditional on these 25 recipes and 60 decisions; class-level wording removed; the undefined recipe-clustered bootstrap replaced by a leave-one-recipe-out range. |
| ST8 | Accepted. Sections 1 and 11 state that only unconditional VoR counts are estimated; "when" needs about 200-400 decisions; "unnecessary" defined only through the frontier; frontier reported as counts with no ranking. |
| ST9 | Accepted. Decision 12 now cites 0.190 at 0.25x (re-run of `ni_quarter.py` reproduced it); the recommendation of (a) is kept on that basis. |
| ST10 | Accepted. The test rationale is restated (exact under the sharp null, robust to zero-heavy regret, approximate under heterogeneity); the SE is corrected to about 0.0097 for the 500-world block; the six null t sizes are listed. |
| ST11 | Accepted. P(stop given a complete null) is stated as 0.15-0.18; the asymmetric bars are declared as intended; decision 13 offers symmetric bars. |
| ST12 | Accepted. The probe is now scored per recipe on recipe-disjoint sets with a permutation null, and its power at 2x-5x chance is reported (0.04-0.50). |
| ST13 | Accepted. A leak-affected decision removes its whole pair from the primary and attention tests, and removed pairs count toward the limit of 6. |
| ST14 | Accepted. D is computed at a step-matched checkpoint common to all three seeds; a registered fitness line with a 0.30 wording rule is added at the reveal. |
| ST15 | Accepted. A pair-bootstrap interval of the total-minutes ratio sits beside the review-minutes test, and the text states that the test is on review minutes. |
| B1 | Accepted. The probe runs on probe-only sets with probe-only labels; responses are held outside the repository until T_B; the ledger records counts only; fault 23 added. |
| B2 | Accepted. Family hits are scored with a permutation null; family recognition at 20-40% of labels stops 0.28-0.83 (`probe_rev.py`); residual stated in T3. |
| B3 | Accepted in part. A pre-render screen with neutral-notice replacement, a deviation record, both-ways analysis and fault 21 is added. The bare string "1B" is not screened, because the objective line names the 1B target and the screen would fire on nearly every response. |
| B4 | Accepted. Option (a), name blinding not claimed toward Joshua, is recommended in decision 17; option (b) is offered; HF small-scale lookup is added to T2; run files are added to the attestation. |
| B5 | Accepted. The ledger, responses and evidence stay off GitHub until T_B; heads go on a dedicated issue; no goal-9 PR is open between T_A and T_B; a bot comment touching run/ is a deviation; attestation extended. |
| B6 | Accepted. Claude session V writes `target_v.py` from the registration text, and byte-identical outcomes are required; T6 restated as partly open, naming the Codex roles that overlap. |
| B7 | Accepted. One amendment; after `evidence_manifest` it is limited by a protected-file hash check; H3c meets the real schema before the freeze; T5 restated as partly open. |
| B8 | Accepted. `extract.py` prints only counts and hashes; Joshua does not open custodian logs before T_B; the fallback sets `HF_HUB_CACHE` with a before-and-after check. Minor correction: the hub cache also holds other projects' folders, still with no DataDecide entry. |
| B9 | Accepted. Explicit params and seed allowlists from H3c, expected row counts, and counts-only test output. |
| B10 | Accepted. H3c fetches structure through datasets-server `/filter` on visible params only, discarding values; a test checks that the target keys exist in that sample. |
| B11 | Accepted. A freshness checklist for P, V and C1; no DataDecide content in auto-memory (grep on 2026-12-14 found none); reader reports stay uncommitted; signal-and-noise and summary-metrics.jsonl quarantined. |
| B12 | Accepted. A one-time exposure declaration at G2a; session 1's attestation asks "never"; aggregate priors added to T2 and T3. |
| B13 | Accepted. The engine requires a minimal field set (I8); confidence and escalate are optional per ArmSpec; arm 2 returns choice and rationale only. |
| B14 | Accepted. The seed is derived from commit A plus the freeze PR's merge commit, which no builder can re-roll without a visible revert. |
| G1 | Accepted. Design decisions 7-18 move to G0b, before H1 and H3; G2 is split into G2a, G2b and G2c. |
| G2 | Accepted. The repository's public visibility is stated in sections 1 and 2; decision 18 covers what reaches main; ODC-BY attribution added. |
| G3 | Accepted. His quality definition is quoted; three departures stated and put to him in decision 11; goal 9's "Decides" line narrowed. |
| G4 | Accepted, with B13's resolution. Option (a'), with no forecast, is recommended; confidence-gated routing marked as depending on goal 2. G4's alternative of engine-level shadow fields for every arm is not taken, because B13 shows that shapes arm 2. |
| G5 | Accepted. H0 commits the sizing scripts and outputs to `experiments/datadecide/sizing/`, and appendix A names that path. |
| G6 | Accepted. Per-packet visible budgets with options in `<details>`; G2 split into separately named approvals. |
| G7 | Accepted. Run deadline (decision 15), action table approval (decision 14) and plan location (decision 6) added. |
| G8 | Accepted. The mission and governing principle are quoted from `docs/goals.md:39-41, 70-73` and mapped to the measures. |
| G9 | Accepted. The precedent's order is followed (approval, transport check, freeze, instrument run in its own ledger, amendment, counted); one ledger per run (decision 16); instrument-dependent limits registered as formulas. |
| G10 | Accepted. A secrets paragraph (3.12) with a planted-key test (fault 22) and a no-credential stop. |
| G11 | Accepted. Separate Codex sessions C1 and C2, with C1 finished first and never opening the paper. |
| G12 | Accepted. The plan moves to `experiments/datadecide/PLAN.md`, outside `docs/plans/`. |
| G13 | Accepted. pyarrow is imported lazily, with a test that imports the module without it; G2b names the source, revision, files, bytes, both fetches and the pyarrow install. |
| G14 | Accepted. One rule, stated once in section 6: fixed denominators and worst-in-set for missing; whole-pair removal for leaks. |
| F1 | Accepted. H3c is a structure-only schema step before the freeze, through datasets-server rather than a shard download; the pre-freeze amendment row is removed; stop rule 8 added. |
| F2 | Accepted. A registered constructive algorithm with a relaxation order; tested on synthetic D (`construct_rev.py`: balance and disjointness in 160/160 worlds). |
| F3 | Accepted. H1 uses a toy adapter; faults are reassigned to the handoffs that build them; the integration rehearsal R is a gate; H3a precedes H2b and H2c. |
| F4 | Accepted. The 200-world checks run in memory and one world runs end to end; measured CI time is reported (re-run: 700 appends took 21.8 s on this machine). |
| F5 | Accepted. Route (a): the registered RNG, seed derivation and draw order; bootstraps outside the exact-match set (`flip_cost.py` re-run reproduced the discrepancy). |
| F6 | Accepted. Step P0 has Codex confirm the cloud environment before G0; decision 5 and T4 state the local fallback plainly; the filtered route is added as an option. |
| F7 | Accepted. `extract.py` writes only registered aggregates through a `mapping.py` shared with `target.py`; CSV size re-estimated with 20 checkpoints (1.5-3 MB). |
| F8 | Accepted. The full logged range including 23.28 is quoted; a reading-time floor is labelled an assumption; 4-12 minutes per decision (240-720); non-decision rows labelled as having no precedent. |
| F9 | Accepted. Probe prompt and scorer added to H3a; `extract.py --reveal` and the revision lookup added to H3b. |
| F10 | Accepted. The summary labels corrected; hours marked as judgement; actual hours recorded per handoff. |
| F11 | Accepted. The fail rule is keyed to the freeze PR merging within 8 weeks of the recorded G0 date; the calendar is stated to have no precedent. |
| F12 | Accepted in part. The Adapter protocol and I7 are dropped; descriptive tables move to a post-run script outside X5. I6 is kept as a one-line schema test rather than dropped, because it costs almost nothing. |
| F13 | Accepted. The official price is cited from the reviewer's fetch; a 20k-output scenario is added ($60); the counted cap is set from instrument tokens; fallbacks are off; arms interleaved; the instrument failure path is registered. |
| F14 | Accepted. An allowlist first, the blacklist second. |
| F15 | Accepted. Stop rule 6 now has a registered formula built from the practice median. |

No finding was left unresolved. One choice remains his: decision 14 (guard or relabel).

**Codex's code review of `22e94c8` (PR #91).**

| Finding | Disposition |
| --- | --- |
| Private payloads in the public ledger | Accepted. Salted private sidecar with digests in the ledger (3.6); publication and decision 18 updated; fault 26. |
| Attestation polarity | Accepted. Questions are phrased about exposure, so "no" is compliant; a "yes" is a deviation; X2 names the questions. |
| Merge commit M inside commit B | Accepted. `registration` holds A and file hashes; a `seed_bound` entry binds M and the seed after the merge, before any seeded draw (3.5, 3.6, 3.8, H4). |
| Untimed intervals in the attention ratio | Accepted. Attention figures use only pairs timed in both arms, numerators and denominators alike; fault 17 updated. |

**Codex's recommendations on decisions 1-6 (Codex CLI, read-only, at `f1d34fb`, 2026-12-16).**
Asked for its own view on each G0 decision. Its recommendations are his to weigh at G0 and change
no recommendation here; two plan defects it found are fixed.

| Finding | Disposition |
| --- | --- |
| Goal 8 is taken and the plan is on hold (`docs/rulings.md:25`) | Accepted. Status block added; the proposed goal is drafted as goal 9. |
| H2c needs decision 20, but G1 came after H2c | Accepted. G1 now precedes H2c; dependency listed in section 8. |
| The scoped key was provisioned at G1, long before its first use in H4 | Accepted. Provisioned at G2a; decision 19 still rules on the arrangement. |
| Decision 1: defer; if reopened, scope the goal to this experiment | For Joshua at G0. |
| Decision 4: call arm 3 a standardised ordinary-AI comparator unless he confirms it matches his practice | For Joshua at G0. |
| Decision 5: no local fallback; stop if neither the cloud nor the filtered route qualifies; P0 cannot be answered from a local sandbox | For Joshua at G0. |
| Decision 6: keep the engine inside `experiments/datadecide/` until a second application needs it; stdlib-only cannot cover the pyarrow custodian | For Joshua at G0. |
