NUMBER: F3 streamed output cap = 32,000 tokens  
DERIVATION: No smallest sufficient cap is established. The original proposal called 32,000 an example and explicitly said the risk at 16,000 was unmeasured. Thinking consumes the same budget as the answer, and the forecast schema puts no length bound on the problem list. The transport check asks only for “ok.” I used `git show` on `e8e5606` for PR #60 and `3cfdc43` on `origin/claude/g2-prefreeze-scripts` for the scripts. The requested `origin/claude/laughing-snyder-7eb456` ref was absent locally. (`8ff08c2:FREEZE-PACKAGE.md:59–67`, `elicit.py:59–64`, `schema/forecast-v1.json:7–11`)  
MARGIN: The extra 16,000 tokens allow more reasoning. At the package’s price, they cost up to $0.32 per attempt **if used**. A `max_tokens` stop is final even if the visible JSON looks complete. An affected reference or plausible-wrong forecast loses its pair. (`FREEZE-PACKAGE.md:190–199`, `score.py:357–376`, `REGISTRATION-DRAFT.md:548–558`)  
VERDICT: KEEP provisionally. Neither cap has representative usage evidence, and lowering it could decide the experiment through truncation.

NUMBER: F4 admission cutoff = freeze date + 14 days, 23:59:59 UTC  
DERIVATION: Four packs over four calendar dates gives a crude baseline of **10 days for eight primaries plus two spares**. Those four packs changed one file, and all four existed before three later rebases. The new packs span five codebases and require private checks and Joshua’s review. Ten days is a planning estimate. The repo establishes no worst-case review turnaround. (`FREEZE-PACKAGE.md:82–86,116–135`, `REGISTRATION-DRAFT.md:275–281,325–345`, `8baab15:experiments/min-experiment/pack/README.md:1–35,52–54`)  
MARGIN: Roughly four days beyond that baseline buy rebuilds, review and the cue table. The instrument run can overlap. At cutoff, unfinished primaries and spares lose eligibility. Only frozen fallbacks can fill recorded vacancies. (`elicit.py:417–420,437–455,489–509`)  
VERDICT: KEEP provisionally. Four days has identifiable work to absorb. Its adequacy depends on Joshua’s availability at freeze.

NUMBER: F5 run deadline = admission cutoff + 10 days  
DERIVATION: With control on, the counted run allows **8 tasks × 3 candidates × 2 requests × 3 attempts × 30 minutes = 72 hours**, or **3 continuous days** at the nominal stream limit. If the entire four-task instrument run is still outstanding, the total is **108 hours, or 4½ days**. These figures exclude fallback construction and admission, operator gaps and a possible instrument repair. The stream timer is checked between reads. (`FREEZE-PACKAGE.md:190–192`, `elicit.py:55–62,141–152`, `REGISTRATION-DRAFT.md:338–347,770–774`)  
MARGIN: Ten days leaves seven beyond continuous counted transport. At eight hours of serial operation per day, used as a scheduling example, counted transport alone takes nine days. At deadline, zero counted sends returns the question to Joshua. A started run scores all eight places, with missing informative forecasts costing their pairs. (`REGISTRATION-DRAFT.md:430–439`)  
VERDICT: KEEP provisionally. Three days sizes the calls. A shorter calendar deadline needs a schedule that also covers fallbacks and operator time.

NUMBER: F3 stream idle timeout = 300 seconds  
DERIVATION: The relevant quantity is the longest gap between arriving bytes. The repo records no such measurement for a representative high-effort request. Total tokens cannot determine that gap. (`elicit.py:59–64,124–149`, `REGISTRATION-DRAFT.md:470–474`)  
MARGIN: Five minutes tolerates a quiet stream and bounds a stalled read. An interruption before answer text can be retried within the three-send limit. Once answer text has begun, the interrupted response is final and unusable. (`REGISTRATION-DRAFT.md:551–558`)  
VERDICT: KEEP provisionally. No observed idle interval supports a tighter value.

NUMBER: F3 total stream timeout = 1,800 seconds  
DERIVATION: A full 32,000-token response in 1,800 seconds requires **17.8 output tokens per second** averaged from request start. The repo records no minimum throughput for these prompts. The runner checks elapsed time before each read, so the last read can run past 1,800 seconds. (`elicit.py:59–62,133–152`)  
MARGIN: The timer stops a stream that keeps returning bytes without finishing. A slower full-cap answer can hit the time limit before the token cap, with the same retry consequence as an idle interruption. (`elicit.py:143–160`, `REGISTRATION-DRAFT.md:553–555`)  
VERDICT: KEEP provisionally. The two caps are compatible only at sufficient throughput, which the one-word check cannot establish.

NUMBER: F7 primary mix = 4 First Passage, 1 Prefrontal, 3 open-source  
DERIVATION: Joshua had already ruled exactly eight tasks and at least four outside First Passage. The chosen mix gives **exactly four outside**, the smallest compliant number. The 1+3 split is discretionary. Each outside primary comes from a different codebase. (`REGISTRATION-DRAFT.md:809–815`, `FREEZE-PACKAGE.md:116–135`)  
MARGIN: There is zero slack in the primary outside count. Both spares and both fallbacks are outside First Passage, so an admitted replacement preserves the floor. Four First Passage tasks still share a repository. (`FREEZE-PACKAGE.md:128–155`)  
VERDICT: KEEP. It meets the ruled floor, and the replacement pool preserves it regardless of which primary drops out.

NUMBER: F7 maximum tasks per lineage = 1  
DERIVATION: Two tasks from one lineage are enough for a later parent to contain the earlier fix. That happened in T1–T4. One per lineage prevents that specific recurrence, although parent contents still need checking across lineages. (`REGISTRATION-DRAFT.md:275–292,324–328`, `FREEZE-PACKAGE.md:105–110,147–155`)  
MARGIN: A second task from the lineage is excluded even if its parent might pass inspection. The cost is candidate choice. The benefit is avoiding a known source of dependent pairs.  
VERDICT: KEEP. The earlier experiment supplies a concrete reason for this restriction.

NUMBER: F8 pre-cutoff spares = 2  
DERIVATION: Two admissible spares are the minimum to replace two refused primaries. Joshua’s earlier ruling allows **up to two**. Both chosen spares have documented admission risks, one from prompt size and one from platform-dependent tests. (`REGISTRATION-DRAFT.md:338–350,811`, `FREEZE-PACKAGE.md:128–135`)  
MARGIN: Neither spare increases the eight-task denominator. If a spare fails or a third vacancy remains, recovery passes to the public fallback list after cutoff. (`elicit.py:435–455`)  
VERDICT: KEEP. Using both permitted slots gives the best chance of retaining private or post-training sources.

NUMBER: F9 post-cutoff fallbacks = 2  
DERIVATION: The cutoff can leave **zero to eight vacancies**. Two fallback names cover at most two, assuming both pass admission. Covering the largest vacancy count would require at least **eight admissible fallbacks**. Nothing in the repo bounds vacancies at two. (`REGISTRATION-DRAFT.md:318–323,338–353`, `FREEZE-PACKAGE.md:137–145`)  
MARGIN: Two is sufficient only if at least six places are already filled and both fallbacks qualify. Both named fixes carry high exposure risk. If eight places cannot be filled by deadline, no counted request is sent and the question returns to Joshua. (`REGISTRATION-DRAFT.md:343–347`)  
VERDICT: KEEP as limited recovery. Two is too tight to guarantee a start, but the registration expressly allows a no-start, and a full public reserve would weaken the exposure protection.

NUMBER: F10 plausible-wrong diff larger = roughly 4 of 8  
DERIVATION: With eight unequal-size pairs, if the plausible-wrong diff is larger in \(k\), the better of “pick larger” and “pick smaller” scores \(\max(k,8-k)\). **Four is the unique minimum**. Counts from two through six keep either size rule below the seven-pair pass mark. (`FREEZE-PACKAGE.md:174–182`, `REGISTRATION-DRAFT.md:79–89`)  
MARGIN: A 3–5 split still limits either rule to five correct. A 1–7 split lets size alone pass. Missing the target triggers disclosure in the cue table, with no automatic refusal. (`FREEZE-PACKAGE.md:177–186`)  
VERDICT: KEEP. Four has a mathematical basis as the balance target, and “roughly” leaves room for natural patches.

NUMBER: F10 plausible-wrong diff contained in reference = at most 4 of 8  
DERIVATION: Seven same-direction containments could identify seven references. **Six** is the loosest ceiling that keeps this cue alone from identifying seven by containment in that direction. Four is a stricter design choice. The remaining pairs can be incomparable or show reverse containment. (`FREEZE-PACKAGE.md:174–182`, `build_bundle.py:299–306`)  
MARGIN: Four leaves two cases of slack before six. At the proposed ceiling, containment can still identify half the references and another cue can identify the rest. Exceeding four is visible to Joshua and does not automatically exclude a task.  
VERDICT: KEEP as guidance. It limits how much of a passing score one cue can supply without requiring builders to manufacture reverse containment.

NUMBER: F10 threshold for explicitly flagging a single cue = 7 of 8  
DERIVATION: Seven is the number that can pass outright. The draft also calls attention to a feature that orders **most** pairs correctly. The smallest majority of eight is **five**. A cue identifying six references leaves only one more correct ordering needed to pass. (`FREEZE-PACKAGE.md:180–186`, `REGISTRATION-DRAFT.md:43–49,333–337`)  
MARGIN: Flagging only at seven leaves five- and six-pair cues in the table for Joshua to discover himself. Lowering the reporting threshold changes neither admission nor the registered pass mark.  
VERDICT: LOWER to 5 of 8 for explicit reporting. Mark cues reaching seven as sufficient to pass on their own.