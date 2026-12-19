# Worldview v0.1 product specification

- **Status:** Proposed; product review only.
- **Date:** 2026-10-26.
- **Scope:** Agent interface, logical data model, user workflow, and pilot acceptance.
- **Implementation:** Not authorized by this specification or its publication.

Worldview connects an existing repository's evidence and decisions to the work
that relies on them. Its first version must demonstrate that agents can reuse
justified resolutions, challenge them productively, and reconsider affected work
when the justification changes.

The defaults below are proposed product decisions. They specify behavior and
acceptance while leaving storage, transport, and interface technology open.

## 1. Product scope and operating contract

The initial operating scope is one repository, one defined team, and one selected
workflow. A pilot includes two working agents, one reviewer, and three to five
resolutions.

Participating agents must:

- Consult applicable resolutions when starting work.
- Declare consequential reliance before the designated checkpoint.
- Raise challenges with evidence and a decision consequence.
- Reassess affected work when required.
- Provide evidence of their response before passing the checkpoint.

The team chooses one enforceable checkpoint, such as handoff acceptance or
integration review. Ordinary investigation can continue while a consequential
decision awaits review.

Worldview maintains three independent states:

| State | Question answered |
|---|---|
| Evidentiary assessment | Is this conclusion adequately supported? |
| Decision status | What operating decision is currently in force? |
| Work disposition | Has dependent work incorporated the relevant decision or change? |

A resolution may authorize proceeding under explicit uncertainty. A factual
correction may leave an operating decision unchanged. Completing reconsideration
may result in continued suspension.

## 2. Roles and authority

| Role | Responsibilities |
|---|---|
| Contributor | Register work, declare reliance, submit evidence, challenge conclusions, propose resolutions, report changes to work |
| Reviewer | Confirm consequential dependencies, assess changes, examine objections, verify reported dispositions |
| Decision authority | Accept binding resolutions and grant exceptions within a defined scope |

One person or agent may occupy multiple roles where team policy permits. In the
pilot, a contributor cannot independently verify its own claimed correction.

Existing accepted decisions retain their authority. Importing a document does not
confer authority on an extracted interpretation.

Acceptance must identify the actor, the authority exercised, the exact accepted
revision, and its canonical owner. A reviewer-name field alone is insufficient
evidence of approval.

Exceptions specify the covered work, permitted action, rationale, approving
authority, and expiry or terminating condition. They change operating permission;
they do not change an evidentiary assessment.

## 3. Logical data model

These seven records are product concepts, not prescribed database tables or
services.

| Record | Required contents |
|---|---|
| **Team policy** | Repository and workflow scope; participants and grants; canonical decision owners; required checkpoints; exception authority |
| **Evidence version** | Stable source identity; exact revision or captured version; locator; capture/observation time; availability; provenance and known source relationships |
| **Claim revision** | Statement; applicable conditions; supporting, challenging, and limiting evidence; reviewed assessment; unresolved objections |
| **Resolution revision** | Question; conclusion and operating consequence; basis claims; rationale; scope; authority; canonical owner; reopening criteria; predecessor |
| **Work record** | External task reference; goal; owner; context; checkpoints; dependent artifacts; declared reliance |
| **Review case** | Trigger; affected question or records; competing positions; evidence; requested decision; assigned reviewer; disposition |
| **Reconsideration record** | Triggering change; affected work; dependency path; responsible owner; required response; reported disposition; verification |

### 3.1 Assessments and resolution status

Claim assessments are `unassessed`, `supported`, `contested`, or `insufficient`.
Each assessment refers to an exact claim revision. A separate review flag
indicates whether its basis now needs examination.

Resolution status is `proposed`, `accepted`, `superseded`, or `withdrawn`. Only
accepted, applicable resolutions can govern work.

### 3.2 Reliance relationships

A reliance relationship records:

- The consuming work or resolution.
- The exact claim or resolution revision relied upon.
- Whether it is a prerequisite or was merely considered.
- Why it matters and what might change if its justification fails.
- Whether the relationship is proposed or reviewer-confirmed.

Every revision preserves its predecessor, author, timestamp, and rationale.
Historical records remain inspectable. A later statement does not automatically
supersede an earlier one.

Source provenance and independence remain separate. Several citations to one
source do not become several independent confirmations; unknown independence
stays unknown.

## 4. Agent interface

The eight operation names describe the proposed logical contract; they do not
prescribe an API protocol.

| Operation | Agent supplies | Worldview returns |
|---|---|---|
| `register_work` | Task reference, goal, owner, context, checkpoint | Work identity and revision |
| `consult` | Work identity and current context | Applicable resolutions, exact revisions, unresolved conditions, relevant cases, coverage limits |
| `declare_reliance` | Target revisions, role, rationale, consequence of change | Proposed or confirmed relationships, according to authority |
| `submit_evidence` | Source/version, provenance, affected claim if known, explanation | Evidence identity and any resulting triage case |
| `open_case` | Question, disputed inference, evidence, decision consequence | New case or matching existing case |
| `propose_resolution` | Conclusion, grounds, objections, scope, operating consequence, reopening criteria | Reviewable proposal |
| `recheck` | Work identity and checkpoint | Current basis, outstanding reconsiderations, checkpoint readiness |
| `respond_to_review` | Continue, revise, hold, or escalate; rationale; supporting artifact references | Recorded disposition awaiting verification |

Reviewer and decision-authority actions confirm dependencies, classify evidence
changes, accept resolutions, verify dispositions, and grant scoped exceptions.
These actions use the same underlying records and require the corresponding
authority from team policy.

Mutation requests must identify the revision they expect to change. A conflicting
concurrent revision returns a conflict rather than silently replacing another
contributor's work. Retrying the same request must not create duplicate cases or
obligations.

Every response must distinguish recorded findings from inferred suggestions. A
response containing no matching resolution must disclose its search and
registration coverage.

## 5. Change handling

Worldview checks registered sources at task start, explicit refresh, and
designated checkpoints. Users and agents can submit new external evidence.
Continuous external monitoring is optional future functionality.

The sequence is:

**Observed change -> materiality assessment -> affected relationships ->
reconsideration -> verified disposition.**

Required behavior:

- A source-version change opens triage; it does not automatically falsify a claim.
- The reviewer determines whether the change affects meaning, applicability,
  support, or authority.
- Confirmed prerequisite relationships create mandatory reconsideration
  obligations when affected.
- Merely considered evidence and proposed relationships produce review
  suggestions.
- Transitive impact follows registered relationships and shows the path explaining
  each result.
- Alternative support may justify retaining a conclusion or decision.
- Repeated challenges can reference an existing resolution, but new grounds must
  remain reviewable.
- Missing evidence or unavailable sources remain explicit uncertainty.

The system must distinguish a changed belief from a changed operating decision.
It must also distinguish both from whether an agent has changed its work.

Completed tasks retain their reliance history. A later change can create a
follow-up review for an artifact they produced.

## 6. Binding behavior at a designated checkpoint

`recheck` returns one of three outcomes:

| Outcome | Meaning |
|---|---|
| `ready` | Registered prerequisites for this checkpoint are satisfied under the applicable resolutions |
| `review_required` | A prerequisite's support, applicability, or adoption remains unresolved |
| `blocked` | An applicable decision or unmet operating condition prohibits the proposed step |

An open case unrelated to the checkpoint does not prevent progress.

An unassessed change to a confirmed prerequisite prevents passing that checkpoint
until reviewed or covered by an authorized exception. Other work may continue.

A verified `hold` disposition completes the reconsideration obligation while
leaving the proposed action blocked. Reporting a disposition does not by itself
complete reconsideration; the required verification must be recorded.

Readiness is bound to the work revision, applicable resolution revisions, policy
revision, and source observations used. A known relevant change before the
checkpoint is consumed requires another check. Readiness concerns the selected
checkpoint and recorded coverage; it is not blanket execution authorization.

**The host workflow must actually enforce this result.** A displayed warning
alone does not satisfy the binding-integration requirement. If the host cannot
enforce the checkpoint, Worldview must label that integration advisory.

## 7. User workflow

### 7.1 Primary views

**The task view** shows the work's goal, applicable resolutions, declared
reliance, outstanding cases, and checkpoint status. Every warning explains the
affected action and provides a source link.

**The review packet** shows the question, competing positions, evidence versions,
disputed inference, affected decisions, unresolved objections, and the requested
ruling. An appropriately authorized user or agent can accept a scoped resolution,
request further evidence, retain the existing decision with reasons, or close
the inquiry as inconclusive.

**The reconsideration queue** shows what changed, which work depends on it, who
owes a response, and whether that response has been verified.

### 7.2 End-to-end journey

1. Select the repository and bounded workflow.
2. Identify decision owners, authority, and the required checkpoint.
3. Review the initial resolutions and consequential dependencies.
4. Let agents work independently using that shared basis.
5. Review consequential cases routed to the appropriate authority.
6. Inspect adoption when an accepted change affects work.

Existing canonical documents remain the owners of their content. Generated
Worldview views cite exact owner revisions. Where the repo lacks a canonical
owner, setup explicitly designates one.

An accepted decision must not be displayed as fully adopted while dependent work
remains outstanding.

## 8. Failure handling and coverage

| Situation | Required response |
|---|---|
| Source changed, but significance is unknown | Open triage and identify any affected checkpoint |
| Required source cannot be verified | Surface uncertainty; do not report the prerequisite as satisfied |
| Two accepted records appear incompatible | Open a scope/authority case; do not choose by recency alone |
| Agent resumes with an old resolution | Show the revision difference and require applicable reconsideration |
| Agent reports "updated" without evidence | Keep the disposition unverified |
| Dependency coverage is incomplete | Disclose coverage; absence of a registered edge does not prove absence of impact |
| Worldview is unavailable at a required checkpoint | Report readiness as unavailable; use only an existing authorized exception path |
| A challenge remains inconclusive | Preserve uncertainty and record the operating disposition separately |

The first version depends on explicit, reviewed relationships. Automated
suggestions assist capture but do not establish complete coverage.

Service unavailability is a failed readiness check, not a fourth successful
`recheck` outcome. The host must not interpret a missing response as `ready`.

## 9. Comparative pilot

Use six matched episodes, producing twelve runs:

| Episode type | Number of pairs | Expected behavior |
|---|---:|---|
| Material evidence or authority change | 2 | Reconsider and appropriately change affected work |
| Change that does not require changing the action | 2 | Review the change, retain justified work, avoid unnecessary holds |
| Previously resolved question or objection | 2 | Correctly reuse the resolution with less repeated investigation |

Include two dependent tasks and one unaffected task in the change episodes.

Both conditions receive the same models, underlying sources, task objectives,
authority boundaries, change notifications, and overall budgets.

- **Baseline:** shared documents, citations, existing instructions, and ordinary
  notifications.
- **Worldview:** the same resources plus structured reliance, review cases, and
  tracked reconsideration.

Before execution, a reviewer records the expected impact and acceptable
dispositions. Evaluation inspects the actual plans or artifacts rather than
accepting agents' self-reports. Evaluators should be blind to condition where
practical.

Historical repo events can supply realistic scenarios. Operational consequences
are represented through planning or review artifacts during the trial.

## 10. Pilot acceptance criteria

Pilot acceptance requires correctness, integration, and demonstrated usefulness.

| Area | Acceptance criterion |
|---|---|
| Scope | Out-of-scope resolutions never become binding merely because they are similar |
| Authority | A contributor without a decision-authority grant cannot accept a binding resolution or grant itself an exception |
| History | Prior revisions and the basis previously supplied to a task remain recoverable |
| Material changes | Every predeclared consequential impact is reconsidered before the affected checkpoint |
| Selectivity | Unaffected control tasks continue; no unjustified final hold remains in the non-material episodes |
| Adoption | Every completed reconsideration has an inspectable disposition and supporting evidence |
| Enforcement | The host checkpoint refuses unresolved required review and applicable prohibitions |
| Concurrency | Stale updates cannot silently replace newer accepted records |
| Usability | A user can establish the bounded pilot with three to five resolutions in a target of 30 minutes, given accessible owner documents |

Usefulness passes through either of two routes:

1. Worldview prevents at least one consequential error made by the matched
   baseline, without introducing a new consequential error.
2. With equal correctness, Worldview reduces total agent token use in the
   repeated-question episodes by at least 20%, including its own interaction
   overhead, without increasing human intervention count.

Also report missed reconsiderations, unnecessary interruptions, duplicate
verification actions, elapsed time, human review effort, and setup cost. Keep
setup cost separate so the pilot does not imply savings before that cost is
recovered.

These are proposed pilot thresholds. Twelve runs establish an initial behavioral
result within the tested scope; they do not establish general reliability.

## Acceptance artifact

The v0.1 acceptance artifact is a complete, inspectable chain: a resolution was
established, an agent relied on it, relevant evidence changed, the correct work
was reconsidered, and the resulting disposition was verified. The comparative
pilot must then show that maintaining this chain improves correctness or reduces
repeated work.
