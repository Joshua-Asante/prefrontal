---
name: work-decomposition
description: "Sizes a unit of work or a body of input before it starts and cuts what is too big: into children that each have one output and their own check, plus a parent manifest, or into disjoint read batches for depth-1 sub-agents with a spot-check of the sources. Use when a handoff, plan step, PR or this session's task will not fit one focused session (\"break this down\", \"split this\", \"too big for one session\", independent deliverables or unrelated code areas in one handoff, a BLOCKED or NEEDS_CONTEXT return citing scope), or when a question needs pairwise, multi-hop or list-everything reading across scattered sources."
---

# Work decomposition: size it before you start it

Two protocols: **work-shaped** (cut the work into children that each fit one session or one handoff) and **input-shaped** (cut the reading when the input does not fit one context).

If both shapes apply, size the input first: the work cannot be sized until the reading it takes is known. If the parent's done cannot be stated in two sentences, it is not yet a unit of work: refine the question before cutting.

## Work-shaped: cut the work

### Oversize tells

Any one means the unit is presumptively too big.

| Tell | Cut line it usually reveals |
|---|---|
| More **acceptance conditions** than one PR could plausibly leave passing together | One child per cluster of conditions that can be checked alone |
| **Several independent deliverables or unrelated code areas** (modules or owners) that do not consume each other's outputs | One child per deliverable or area |
| More than **one context window** of work | One child per session-sized deliverable, each with its own resume handoff. Compaction keeps the plan and loses the detail the checks need |
| **Internal sequencing**: step N's input is step N-1's output, which does not exist yet | Cut at the first output that must exist before the next spec can be frozen |
| A **BLOCKED** or **NEEDS_CONTEXT** return that cites scope | The handoff was mis-sized; re-cut before any re-dispatch |

### The atomic-unit test (every child must pass all six)

1. **One named output**: a file, a PR, a results artifact, a decision record. Never "progress on".
2. **One named check the child's own return can run**: a pytest node id, a script's `--check` mode, a registered acceptance package. A child that cannot name its check is not a unit yet.
3. **Independently revertible**: one PR, one revert, and every *parallel* sibling still passes its own check. A child on a *depends-on* edge reverts leaf-first, dependents first. A revert that would silently break a sibling with no edge to it means the footprint or the edge is wrong.
4. **Fits one session with margin**: no step whose detail must survive a compaction.
5. **No shared file, state or interface** with any parallel sibling, or an explicit *depends-on* edge that makes it sequential; a disjoint file list alone does not make children parallel. Shared index and status files (for example `docs/plans/README.md`) are reserved to the parent's integration commit.
6. **Frozen, or explicitly judgment-owned**: a child that needs a judgment call mid-build stays with the coordinator, and so does a child on an operator-owned surface (`AGENTS.md`, registered acceptance packages), whatever its size. Never launder a judgment task into a "small handoff".

Name each child `<verb> <object> so that <observable outcome>`: "Add a hash-mismatch test so that an edited check file cannot pass registration", not "work on the registry". If the outcome clause cannot be written, the child has no check and is not cut yet.

Lower bound: do not cut below the cost of a handoff. A build smaller than its handoff stays in the open session: fold it into a sibling or do it in that session.

### Procedure

1. **State the parent's done** in two sentences plus its acceptance check.
2. **List candidate children** along natural boundaries: deliverable, module or owner, file footprint, cluster of conditions. Run the six-point test on each; cut further or merge back until every child passes. Each child's check is its own, specialised from the parent's, never the parent's list pasted in.
3. **Map dependencies.** Write each child's depends-on edges; a child is not dispatched until every child it depends on has merged. A cycle means a boundary is wrong. Integrate incrementally: merge in dependency order with the fast checks run between merges, never one consolidation at the end.
4. **Write the parent manifest** before anything is dispatched, one row per child: `child · owner · branch · spec @ frozen hash | head SHA · footprint · depends-on · status`.
   - Statuses: `STUB / QUEUED / DISPATCHED / RETURNED / MERGED / OVERTAKEN / WITHDRAWN`. `STUB` means not yet freezable; nothing is dispatched from a stub.
   - `RETURNED` always carries the four-state return and its disposition, so the row says whether work is still owed: `RETURNED (DONE)`, `RETURNED (DONE_WITH_CONCERNS: <concern>)`, `RETURNED (NEEDS_CONTEXT: <missing premise> -> <owner> | re-cut)`, `RETURNED (BLOCKED: <reason>)`. A child never stays `DISPATCHED` after its return. A `NEEDS_CONTEXT` return for a stale premise or an open operator decision goes to the coordinator or operator to fix the premise, then back to `QUEUED`; re-cut only when the return cites scope.
   - The parent lists every child; a child absent from the manifest does not exist. Before any session opens work in the area, the manifest says who holds it.
5. **Hand the children off.** Write each handoff with `superpowers:writing-plans`. The executor runs `handoff-verify` on each handoff's premises before starting. This skill's deliverable ends at the manifest and the child specs.

## Input-shaped: cut the reading

Treat the input as something to query, not a document to load: a session that loads twenty files "for context" reasons from a blur.

| Situation | Approach |
|---|---|
| One file, one function, one needle | Read directly |
| Localised answer, well under one context | Read directly, by line range |
| Raw reading too long to carry for the rest of the session | Decompose |
| **Pairwise, quadratic or multi-hop** reasoning across scattered sources ("which plans contradict each other", "every caller of X and what each passes") | Decompose **even if it would fit** |
| A list-everything task (every TODO, every call site) | Decompose |

### Protocol (in order)

1. **Size before reading.** List the candidate set, including untracked and ignored files (`git ls-files -c -o -- <glob>`; a plain `git ls-files` lists only the index), and count its lines and bytes before opening anything. An empty `rg` over ignored paths is not "nothing there": use `rg --no-ignore`.
2. **Filter.** Search before reading a directory; never list a tree recursively in place of a query. Chain filters (path glob, then content pattern, then file type) until what remains is the candidate set.
3. **Chunk** into natural units (file, module, section, line range) in **disjoint batches**: 5 to 10 files per batch, or the sections of one oversized file. For a pairwise or multi-hop question over two to four sources, one batch per source; pairs are formed in the join (step 6), never by a batch re-reading another batch's source. Never pad a batch with unrelated files. Write the batch count down before launching.
4. **Fan out one level deep.** One sub-agent per batch, each with a self-contained brief, launched as **one parallel wave**, then merged. These sub-agents answer and do not spawn agents; no two read the same content. For a pairwise or multi-hop question, ask each for a *comparable inventory* under one schema, never the final verdict: two conflicting sources in different batches would both report no finding.
5. **Spot-check** the merged answer on a smaller window: re-open the minimal evidence behind each load-bearing line. Settle a disagreement between batches by re-reading the disputed span, not by re-running the wave.
6. **Synthesise** (aggregate, deduplicate, categorise), then write the answer with `file:line` references. For pairwise or multi-hop questions, join across batches: compare the inventories (in your own context, or with one further agent that reads only the inventories) and re-read both endpoints of every flagged pair.

Minimum sub-agent brief:

```
Files: <the batch: exact paths, nothing else>
Question: <one question, the same wording for every batch>
Return: <schema, e.g. one row per finding: path, line, claim, verbatim quote>
Do not: open files outside the batch; spawn agents; summarise beyond the schema
```
