# Selecting the method

Each invocation states the applicable methods. The caller supplies the nature of the
work, the stakes and the evidence. No model reads an instruction to infer these fields.
The [pinned methods](../docs/methods/README.md) govern new work. Earlier commitments
retain their original versions.

| Scenario | What to supply | Advice in the example |
| --- | --- | --- |
| [Direct repair](examples/repair.json) | `work` of `routine` (default), `repair` or `exploration`. Use current checked facts. | Proceed within existing authority and rerun the reproducer. |
| [Open inquiry](examples/inquiry.json) | `work` of `unexplained`, `structural`, `statistical` or `irreversible`. Name the source, anomaly, sharp question, rival, hypothesis, prediction and affordable test. | Investigate the retry explanation against an independent event. |
| [Consequential test](examples/deployment.json) | `stakes` of `resources`, `deployment`, `reliance` or `scale`. Supply the dated terms, budget and deadline. | Hold the simulated pass pending independent confirmation and permission. |

Use both fields when a question is uncertain and consequential. Ordinary stakes
are the default. Control checks execution and Worldview keeps the evidence separate
from standing beliefs. Every example is synthetic.

### Inquiry

Follow [INQHIORI](../docs/methods/inqhiori-general-edition-2026-12-18.html) from the
source through integration. Preserve the raw evidence, including unexplained
observations. Use `prior_inconclusive` for earlier null or ambiguous hypotheses
on this same question. After three, change the question or close it as unanswered.

Record `observations` as distinct references. Use `interpretation` of `pending`,
`supported`, `refuted`, `null`, `ambiguous` or `error`. An error indicates a
broken measurement. For a completed investigation, provide a `proposal` for
a scoped change with reopening conditions, or explain why the evidence warrants
no change. No advice promotes a belief.

### Discipline

For [The Order v8](../docs/methods/the-order-v8-2026-12-18.md), point `commitment.source`
at a sufficient existing message or inquiry and supply its fields as in the example.
Include references to all `prior_attempts`. For a statistical claim, specify
`repeated_attempts` describing how repeated tests affect the required evidence.
Use the recorded budget across variants. Keep the original terms fixed once
testing begins. Timestamp comparisons check supplied chronology only.

Charge every deciding attempt, including a failed measurement. For project
records, each new result or replacement independent check needs a distinct
reference and a later time. A rerun preserves the earlier evidence. Reconcile
the attempt history before relying on another result.

Before observing a result, omit `finding`. After the test, give its `ref`, `revision`,
`at` and `outcome` (`pass`, `fail`, `uncertain` or `error`). Supply an independent
`confirmation` with the same fields, its own reference and `independent: true`.
Scaling also needs `fresh: true`. A `permission` reference identifies the separate
authority for the consequential action. `authorized` covers only the step under
consideration. The CLI checks reported facts. It cannot attest independence or
permissions, execute a response or approve adoption.

For dated standalone snapshots use `as_of` with a UTC offset. Stored projects take
time from the current clock. Keep limits in force while a test runs. This adviser
does not enforce them and cannot supervise unattended work.
