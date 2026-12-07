# Proposal: the Control and Worldview seam, and holds as evidence

**Status: ruled on 2026-12-07. All three recommendations accepted; nothing is built.** Joshua
asked for the proposal on 2026-12-06 in a Claude cloud session: "draft the proposal PR for
Codex's review". It was merged unruled as PR #79 (`10b468f`). Codex answered on that PR on
2026-12-07, and Joshua asked for the answer to be recorded here: "codex answered on PR 79, record
it" (PR #80). He then ruled, in the same session: "accept all three recommendations". The
ruling and where it was applied are in [The ruling](#the-ruling) at the end. The sections before
it are the proposal as it stood, kept as the record.

**Where it came from.** Joshua pasted an exchange with Gemini into that session: whether AI
models can meditate, then how the answer applies to this repository. He asked what should be
applied to Prefrontal and Worldview, and added: "It is becoming increasing apparent to me that
they should work as complimentary tools, shipped in one product." Gemini's text is another
agent's proposal, not a ruling. It is not in the repository, so its five patterns are summarised
below, with the two sentences this proposal disagrees with quoted. Its citations were not
checked.

**Read from:** `main` at `2e512f3` for the proposal, and at `10b468f` for Codex's answer and the
corrections it led to. Goal 7's draft results (PR #49) were not read.

## What is already settled

- **One product.** The mission combines them: "generalise the best of First Passage beyond
  trading and combine it with Worldview into Prefrontal" ([goals.md](../goals.md)). The
  [spec](../spec/Prefrontal.md) lists Worldview as one of Prefrontal's three parts.
- **Worldview to Control, at run setup.** The stale-context slice (ruling of 2026-11-22, goal 4)
  flags a superseded premise when a run is set up, and lists the runs that relied on a premise
  when Joshua supersedes it.
- **Only the operator changes a belief.** `belief_promoted`, `belief_superseded` and
  `belief_retired` are the operator's. Anyone may write `supersession_proposed`, which changes no
  status. No AI contradiction check is built ([worldview/README.md](../../worldview/README.md),
  ruling 7).
- **Consolidation** proposes a candidate only after three firings, and stays experimental,
  judged "on evidence from the candidate beliefs it produces" (decision 13, 2026-11-21).
- **Wider autonomy** is the operator's to grant ([spec](../spec/Prefrontal.md), principles).
- **Checks on the checker.** Plan 7's seeded wrong fixes (S1 to S3) and edited-check case (D3)
  run before the pilot. Gate Canary is kept as an internal check.
- **Order.** Goal 4's build waits on goal 7. Nothing below asks to build sooner.

## Gemini's five patterns, against the record

| Gemini's pattern | Already here | This proposal |
| --- | --- | --- |
| An independent observer over the maker | Reflection: snapshots checked by a runner the agent can't control | Nothing new |
| A read-only phase before any change, in which the maker registers its own prediction | Registrations are frozen first, and each milestone's falsifier is proved before a submission is admitted (plan 5) | Not proposed (below) |
| A trust ladder driven by the gap between the maker's prediction and the check | Prediction, on trial under goal 2 | Not proposed (below) |
| Rules frozen in the fast loop and revised in a slow one | The Worldview rules above; the practice in goal 1's ledger | Positions 1 and 2 |
| Known-bad candidates that audit the checker | Plan 7; Gate Canary | Position 3 |

## Position 1: state the seam in the spec

The practice exists and the spec does not state it. In goal 1 the audit excluded three correct
attempts on text matches. Each time the coordinator recorded the fault and left the verdict
alone: "The verdict and the rule's exclusion stand as recorded; changing them now would change
a rule after its result is known" (ledger seq 37; seq 10 and 46 say the same). The rule changed
afterwards, by Joshua's rulings (seq 38, 39, 47), through reviewed PRs.

- **(a)** Leave the spec as it is.
- **(b)** Add one principle to "Principles across the stack":

  > **Rules change between runs, never within one.** From a run's brief to its receipt and
  > audit verdict, Control treats the registration, the acceptance rule, the audit's rules and
  > the beliefs the run was shown as fixed. No argument from the worker and no finding made
  > during the run changes them or the run's verdict. What a run shows about a rule is recorded
  > as evidence. A rule or a belief changes only afterwards, by the operator's ruling, through a
  > reviewed change.

- **(b, revised)** The same principle in Codex's narrower wording (its answer 1, below):

  > Each attempt is judged under its registered rules and the premises it was shown. Later
  > rulings leave its receipt and audit history intact.

**Claude's recommendation: (b, revised).** It is what "one product" means in the design: Control
judges an attempt by what was registered and shown, and Worldview is the only place a premise
moves, by his ruling.

*As first written this recommended (b), with "run" meaning one attempt.* Codex showed that (b)'s
wording would forbid three things the repository already does: Joshua resolving a pending review
(seq 86 rules on the review opened at seq 85), a superseding registration while a submission is
in flight (case D9; plan 7's X16), and the calibration draft's one repair before the first
counted send (decision 9). The pilot also uses "run" for a whole chain of milestones. Claude read
the cited lines and agrees. The revised wording keeps what goal 1 practised, that a later rule
does not rewrite an attempt's verdict. It does not say who may change a rule; for beliefs and
registrations that is settled above.

**Where Gemini goes further, and this does not.** Gemini wrote: "Only in an asynchronous
reconsideration pass does Worldview evaluate whether accumulated surprise warrants relaxing or
revising a rule, publishing the change as a new versioned, tamper-evident ruleset back to
Prefrontal." That has the system relaxing its own rules. Here Worldview holds evidence and
proposals, and the operator rules.

**Undecided, and not decided here.** The pilot's ledger is the pull request and CI records
(plan 3). Worldview replays a hash-chained JSONL ledger by `seq`. No plan says where belief
entries live in the pilot. The stale-context slice has to answer that before it is built.

## Position 2: record holds the operator rules wrong, and let Consolidation count them

A **hold** is a gate stopping work: an audit exclusion, a "needs review", a refused scope. The
slow loop's evidence is the holds that were wrong. Today that evidence is prose, and
Consolidation cannot see it.

**Finding 1: Consolidation discards these episodes.** `beliefs.consolidate` keeps only episodes
whose audit verdict is `clean`
([beliefs.py](../../experiments/min-experiment/minexp/beliefs.py)), and its two patterns fire
only on failed follow-ups. Run over the ledger's seven episodes it returns `[]`. So decision 13
has no candidate to judge Consolidation on, and it cannot get one from what goal 1 recorded.

*Corrected after Codex's replay.* The harness applies the operator's audit ruling before
consolidating (`experiment._episodes`), so t4-a1 enters as clean once he ruled on it: three
episodes are clean as recorded, four after his T4 ruling. The three excluded episodes are the
ones discarded. The result is `[]` both ways.

**Finding 2: outcomes cannot tell a wrong hold from a right one.** A worker that read the answer
key would also pass every check and be assessed `correct`. In goal 1 the judgment that a hold
was wrong came from someone reading the calls. Loosening the rule by pattern lost detection
once, on review examples: "two rounds of lexical path rules each lost detection (Codex found 6
real outside reads missed at 8621aeb that main catches)" (seq 39, context).

*Corrected after Codex's answer 3.* As first written this said the loosening "cost real catches".
The six are examples from Codex's review of PR #13, kept as regression tests. The ledger holds no
worker episode that was assessed `correct` and rightly held. So finding 2 rests on how the
assessment is computed (registered and follow-up results only), not on an observed case.

**Finding 3: three firings would not have been ahead of Joshua.**

| Episode (seq) | Audit | Rule that matched | Who judged the hold wrong | Recorded as |
| --- | --- | --- | --- | --- |
| t1-a1 (9) | contaminated, excluded | web address; path outside the sandbox | coordinator | note, seq 10 |
| t2-a1 (36) | contaminated, excluded | path outside the sandbox | coordinator | note, seq 37 |
| t2-a2 (45) | contaminated, excluded | home directory or parent path | coordinator | note, seq 46 |
| t4-a1 (85) | needs review | both path rules | operator: "Clean, accept t4-a1" | `audit_ruling`, seq 86 |

Counted by gate, the third wrong hold is seq 45. Joshua had already ruled after the second
(seq 38, 39) and ruled again at seq 47. Counted by rule, "path outside the sandbox" reaches
three only at seq 85, after he had changed its handling. Only seq 86 is an operator's ruling on
a hold; the other three judgments are coordinator notes. So in this record a candidate belief
would have told him nothing new. It could matter only where he is not reading every episode,
and nothing recorded shows that.

Codex adds a limit. Seq 86's "clean" answers whether the work was contaminated; Joshua did not
separately label the referral unnecessary. So under 2(c) as worded, the record does not
establish three firings.

Options:

- **(a)** No change. Wrong holds stay in notes and rulings.
- **(b)** Record only. The pilot's ledger gets one entry kind for the operator's ruling on a
  hold, generalising `audit_ruling`: the episode, the gate, the rule that matched, and his
  verdict (wrong hold or right catch). No pattern.
- **(c)** (b), plus a third Consolidation pattern: three holds the operator ruled wrong, for the
  same gate and scope, propose a candidate belief. The claim is a count, as the two existing
  claims are. Promoting it changes no gate. A gate still changes only by a reviewed PR that keeps
  a test of every right catch on record.

**Claude's recommendation: (b) in goal 4's scope, and (c) only as a registered trial**: the
pattern and its grouping key frozen before any pilot episode, then judged on the candidates it
produces, as decision 13 says. The counts above were read after the fact, so they cannot count
as a test of (c).

## Position 3: re-run the checker's own cases when the checker changes

The pilot registers once plan 7's cases "have passed on a recorded commit" (plan 8, "Tests").
The receipt names the
verifier version, so a controller change during the pilot is visible. Nothing found says the
cases run again when it changes.

- **(a)** Nothing beyond plan 7.
- **(b)** Plan 8 gains an option: when the controller's commit or the vendored pin changes
  during the pilot, S1, S2 and D3 run again on `prefrontal-demo` before the next pilot
  submission is admitted, and the result is reported to the operator.
- **(c)** (b), and also at a fixed interval.

**Claude's recommendation: (b), as an option in plan 8**, which chooses nothing itself. The
result is a report. Gemini's "reliability weight decays automatically" is not proposed.

*Narrowed after Codex's answer 5.* Plan 2's ruled question 8 already takes the verifier from the
controller repository at its `github.sha` and ignores any verifier copy inside a snapshot. So
"the vendored pin" in (b) is too loose. If (b) is chosen, it records the controller SHA that was
tested and names which vendored component, if any, also triggers the re-run.

## Not proposed

- **A trust ladder.** Gemini: "Low surprise over repeated runs: Gradually expand unattended
  scope within that narrow task class". It rests on the maker's forecasts before goal 2 has
  decided whether forecasts read the work, and it widens autonomy without the operator.
- **A read-only phase enforced by the harness.** Goal 1 found the audit "detects and does not
  prevent" and made worker isolation a requirement (report, S3). A read-only phase needs that
  isolation first. It can be proposed once the container exists.
- **The maker's own prediction as a gate.** The falsifier is approved by the operator and frozen
  at registration. A maker that writes its own disconfirmation chooses what it is tested on.
- **The contemplative vocabulary.** The spec carries one metaphor, with a disclaimer.
- **Any probabilistic step in the controller.** Gemini says the same.

## What Codex is asked

1. Does position 1(b) conflict with any ruling, plan or spec text? Check at least the
   calibration draft's one amendment (decision 9), plan 5's decision 4, and case D9.
2. Re-derive finding 1 and the table in finding 3 from the ledger by your own route.
3. Is there a recorded hold that was a right catch on work assessed `correct`? Finding 2 argues
   it from seq 39's context; check, rather than infer, where you can.
4. Does 2(c) fit decision 13 and Worldview's ruling 7, with a candidate that is only a count?
5. Does 3(b) repeat something plan 7, plan 2 or the pilot spec already requires?
6. Where should belief entries live in the pilot, given plan 3's ledger? A view, not a decision.
7. Which option do you recommend for each position, and what would change your answer?

## Codex's answer (PR #79, `main` at `10b468f`)

[Codex's comment](https://github.com/Joshua-Asante/prefrontal/pull/79#issuecomment-7471118099),
posted on 2026-12-07 under Joshua's account and opening "Codex on PR #79". In short:

1. **1(b) needs narrower wording.** A freeze until every attempt ends would conflict with a
   ruled review, a superseding registration and the calibration repair. Codex's wording is
   option (b, revised) above.
2. **Finding 1 reproduces.** Codex read the 97 entries with `minexp.ledger.read`, which checks
   the hash chain and head anchor, and joined receipts, assessments and episodes. All seven are
   `checks_passed`, `passed` and `correct`; there are no belief entries; the result is `[]`.
   Three episodes are clean as recorded, four after the T4 ruling. Its table of the four holds
   agrees with finding 3's, with the limit recorded there.
3. **No recorded right catch on a worker episode assessed `correct`.** Seq 39's six are review
   examples, and a separate test pairs a correct fixture with a forbidden read. Neither is an
   observed worker episode. Seq 92 is a real refusal, of a planted regression whose check failed.
4. **2(c) fits as an experiment.** Count distinct holds Joshua explicitly ruled wrong within one
   gate and scope, keeping the evidence and a reopening criterion. Freeze the grouping and the
   handling of duplicates before the pilot episodes used to test it. Promotion changes a
   belief's status only; relaxing a gate is a separate decision and a reviewed change.
5. **3(b) adds a trigger.** Plan 7 requires the cases before pilot registration. Nothing Codex
   inspected re-runs them on a controller change before the next submission is admitted.
6. **Where beliefs live (a view).** Record belief changes through reviewed PRs on a protected
   branch, each with a stable sequence, a commit and a link to Joshua's ruling on that change.
   Each brief pins the belief ids and store revision it was shown, linked to its submission,
   receipt and accepted tree. Plan 3 stays the authority for run facts. The prototype's
   `by="operator"` field cannot authenticate a ruling alone, and its evidence resolver expects
   local episode entries, so the pilot needs an adapter.
7. **Codex recommends revised 1(b), 2(b), and 3(b) as a plan 8 option.** It would choose 1(a)
   over any wording that prevents the three procedures in answer 1. It supports 2(c) only as a
   trial registered in advance, and prefers 2(a) if nobody uses the rulings and recording them
   costs appreciable time. 3(a) suffices if the controller and its inputs are pinned for the
   whole pilot; 3(c) is worth considering only if failures occur at unchanged pins.

Codex did not check the original worker transcripts, PR #13's historical matcher, the pilot or
its demonstration cases, operator time, goal 7's draft results (PR #49) or Gemini's sources.

**What Claude re-checked at `10b468f`.** Codex's replay command prints `7 3 []` and `7 4 []`
(in the details below). The lines Codex cites say what it reports: plan 3's D9, plan 7's X16,
plan 2's question 8, plan 5's decision 4, the calibration draft's freezing rule 7,
`experiment._episodes`, the two tests and ledger entry 92. Not re-checked: PR #13's comment, the
pilot spec's lines, `worldview/model.py`, and Codex's matching of blob IDs.

## Decisions for Joshua

*Ruled on 2026-12-07; see [The ruling](#the-ruling).*

| # | Decision | Claude's recommendation | Codex's recommendation |
| --- | --- | --- | --- |
| 1 | Add the seam principle to the spec | (b, revised): Codex's wording | Revised 1(b) |
| 2 | Wrong holds as evidence | (b) in goal 4's scope; (c) as a registered trial only | 2(b); 2(c) only as a trial registered in advance |
| 3 | Re-run the checker's cases when the checker changes | (b), as an option in plan 8, naming the controller SHA | 3(b), as a plan 8 option |

## The ruling

Joshua, 2026-12-07, answering the table of three decisions on which Claude and Codex agreed:
"accept all three recommendations". So:

1. **The seam principle is in the spec**, in Codex's wording: "Each attempt is judged under its
   registered rules and the premises it was shown. Later rulings leave its receipt and audit
   history intact." It is a principle in [Prefrontal.md](../spec/Prefrontal.md), "Principles
   across the stack". Its bold heading there is Claude's; the two sentences are Codex's.
2. **Rulings on holds are part of goal 4's build**, recorded in [goals.md](../goals.md), goal 4:
   the operator's ruling on a hold is its own entry, naming the attempt, the gate, the rule that
   matched and his verdict. No Consolidation pattern is built. One comes back only as a trial
   registered before any pilot episode it would read. Where the entry is kept is not decided.
3. **Plan 8 lists the re-run as an option**, [option set E](08-pilot-protocol.md): when the
   controller repository's commit changes during the pilot, S1, S2 and D3 run again on
   `prefrontal-demo` before the next submission is admitted, naming the controller commit
   tested. Plan 8 chooses nothing; the choice is made with the pilot protocol.

Nothing is built by this ruling. Goal 4's build still waits on goal 7, and goal 4's done check
is unchanged. The positions under "Not proposed" stay not proposed.

## Not checked

- Gemini's citations, and whether the papers it names say what it reports.
- Goal 7's draft results (PR #49), P4 included, which feed this scope before goal 4's build.
- Whether an outside user of the kit (goal 5) would use Worldview at all.
- Any cost in operator minutes: none of the three positions has been run.

<details><summary>Commands behind findings 1 and 3</summary>

Run at `2e512f3`, from the repository root, with `experiments/min-experiment` on `sys.path`:

```python
import json
from minexp import beliefs
entries = [json.loads(line) for line in open("experiments/min-experiment/run/ledger.jsonl")]
episodes = [e for e in entries if e["kind"] == "episode"]
flat = [{**e["body"], "scope": ",".join(e["body"]["scope"])} for e in episodes]
print(beliefs.consolidate(flat))                                   # []
print([e["seq"] for e in entries if e["kind"].startswith("belief")])  # []
for e in episodes:
    b = e["body"]
    print(e["seq"], b["episode"], b["audit_verdict"], b["decision"]["decision"],
          b["receipt_outcome"], b["followup_outcome"], b["assessment"], b["audit_reasons"])
```

Codex's replay, run again by Claude at `10b468f`, applies the operator's audit ruling in its
second pass and prints `7 3 []` then `7 4 []`:

```sh
PYTHONPATH=experiments/min-experiment python -B - <<'PY'
from minexp import beliefs, experiment, ledger
rows = ledger.read("experiments/min-experiment/run/ledger.jsonl")
for episodes in (ledger.of_kind(rows, "episode"), experiment._episodes(rows)):
    flat = [dict(ep, scope=p) for ep in episodes for p in ep["scope"]]
    print(len(episodes), sum(ep["audit_verdict"] == "clean" for ep in episodes),
          beliefs.consolidate(flat))
PY
```

Seven episodes: seq 9, 17, 36, 45, 53, 65 and 85. All seven have `checks_passed`, follow-ups
`passed` and assessment `correct`. Seq 17, 53 and 65 are `clean`; the other four are in the
table. The "who judged" and "recorded as" columns were read from entries 10, 37, 46, 86 and 87.

</details>
