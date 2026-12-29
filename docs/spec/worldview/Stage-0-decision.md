# Worldview v0.2 revision 7 · Stage 0 decision

**Retain ordinary review and keep Worldview P0 on hold. Control adopted the new hold message for outdated work.**

## Original decision · 29 December 2026 UTC

Codex recommended the following in the Worldview session.

> My recommendation is to retain ordinary review, leave the Control notification question open, and keep P0 on hold.

Joshua replied in the same session.

> Let's go with your recommendation, and save this result for future sessions

## What this decision covers

Worldview v0.2 revision 7 is a proposed specification, roadmap and evaluation plan kept outside this repository. Stage 0 asked whether a consequential problem remained after considering simpler remedies. Worldview P0 would prepare a paper comparison using previously exposed examples, review instructions, evidence and scoring rules. Running the comparison would require a separate decision. DataDecide’s P0 is unrelated.

The proposed checklist adds four questions to ordinary review. Which decisions changed? Where else was the premise used? What did the checks cover? What should happen to each affected item? The optional supplemental note would preserve reasoning a later reader needs about alternative support, an unresolved conflict or a specific duty to pass that reasoning on.

## Evidence at the decision

Joshua [approved the Control notification test](https://github.com/Joshua-Asante/prefrontal/blob/d6f8b9af3b4348067dee058399f9fb30c5c1c0fc/docs/rulings.md#L26-L27) on 28 December 2026 for 38 sessions with a $12 limit. At the time, [PR #128](https://github.com/Joshua-Asante/prefrontal/pull/128) was open at `d6f8b9a`. The available evidence covered scripted stand-ins. Adoption still depended on the live comparison.

## Update · 29 December 2026 UTC

After the decision, the new message passed the comparison. [PR #134](https://github.com/Joshua-Asante/prefrontal/pull/134) adopted it and [PR #135](https://github.com/Joshua-Asante/prefrontal/pull/135) published the [results](../../../experiments/hold-message/RESULTS.md). Sessions using the new message fixed outdated work in 16 of 16 cases (8 documentation and 8 code), compared with 0 of 16 using the previous message. Only the new message was tested on the six cases where no change was needed. It prompted no needless changes.

That answers the Control notification question for the tested cases. The comparison used one library, one model and planted changes. Both groups used Prefrontal, so the test cannot establish an advantage over working without it.

## Where to resume

Retain ordinary source review alongside the adopted notification. The simpler remedy worked in the cases tested. Worldview P0 remains on hold. No checklist trial, supplemental note or implementation was commissioned. The earlier Worldview specification remains unchanged.

## Why

- At the simulated change to Python 3.11, the preceding commit `a0d5f02` had changed only the guide. Searching the archived tree at `29313ef` for `3.10` found five matching lines. Only the guide made a support claim. A version owner could resolve it directly.
- The [saved review](https://github.com/Joshua-Asante/prefrontal/blob/cf9e211397aaf8b2be28c92455ced4e28255e623/experiments/public-compat/CODEX-REREAD.md#L51-L70) shows that a passing metadata test released the later typo push while the guide stayed wrong. The worker's interpretation of the earlier work is unknown.
- The [proposed message](https://github.com/Joshua-Asante/prefrontal/blob/d6f8b9af3b4348067dee058399f9fb30c5c1c0fc/experiments/hold-message/message.patch#L9-L25) names the work commit and warns about coverage. The [comparison](https://github.com/Joshua-Asante/prefrontal/blob/d6f8b9af3b4348067dee058399f9fb30c5c1c0fc/experiments/hold-message/REGISTRATION.md#L39-L58) scores remote fixes. The test reports sessions that flag outdated work to the user but leave it unchanged. Those referrals receive no fix credit.

## What could change the decision

Reconsider the four-question checklist only if independently supported evidence shows a consequential problem left after considering simpler remedies that the checklist could plausibly address. A wrong first recommendation or missed obligation can matter without an explicit claim of clearance. An inconclusive comparison or a failed notification alone does not justify P0. Delivery and enforcement issues belong with Control.

The supplemental note has no supported need here. Revisit it only if a later decision depends on missing reasoning beyond ordinary status, uncertainty and delivery records. Any P0 commission requires a separate operator decision.
