---
name: persistent-judgment
description: "Recover unfinished obligations and decide what to do next at launch, restart, a changed instruction, a stalled retry, a commitment or a proposed close in a Prefrontal project."
---

# Persistent judgment

**Stop affected work immediately on a direct stop.** Check for an actual exit.
A missing ledger never delays a stop. Keep unrelated permitted work moving.

1. **Recover.** Read the current user instruction and applicable rulings. From the
   Prefrontal root run `python -m judgment brief --repo PROJECT --scope SCOPE`.
   Reconcile with `python -m judgment resume --repo PROJECT --input LATEST.json`
   using the current scope, version, direction and instruction source. A new stop
   is recorded. For a new scope, record a plan first using the [event guide](../../REPLAY.md).
   With no terminal, use the [reading guide](../../FALLBACK.md).
2. **Investigate only what matters.** Separate what is owed from what could still
   change the decision. A reproducible bug gets a direct repair and retest. For
   structural, statistical or hard-to-reverse uncertainty, use [INQHIORI](../../../docs/methods/inqhiori-general-edition-2026-12-18.html).
   Compare a rival, retain contrary evidence and treat a broken test as unresolved.
   For a consequential test, apply [The Order v8](../../../docs/methods/the-order-v8-2026-12-18.md)
   before deciding evidence. Reuse sufficient dated terms. Keep existing contracts.
3. **Check the proposed step.** Use `python -m judgment judge --input FACTS.json`
   for an explicit [snapshot](../../README.md). Test critical assumptions on the
   actual route. Recheck after changes. Preserve the promised deliverable even if
   a side question closes. A recommendation and a zero exit supply no authority.
4. **Observe and reflect.** Use `python -m judgment record --repo PROJECT --input EVENT.json`
   for facts. Keep IDs across copies, count failed and abandoned variants against
   the shared allowance and name the next event for a wait. Check the evidence
   behind an apparent pass. Only the operator promotes a belief or grants authority.
5. **Close.** Reconcile requests, actions and observed effects. Inspect a pending
   action before retrying. Report the revision, actual checks, gaps and remaining
   obligations. Return to ordinary work between material changes.
