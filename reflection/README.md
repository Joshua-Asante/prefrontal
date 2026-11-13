# Reflection: the pilot acceptance layer

Reflection checks a claimed result against checks the operator approved in advance, and issues a receipt bound to one snapshot (a tree hash). It is the only function the pilot builds in full. Acceptance rules and continuation live in [`judgment/`](../judgment/README.md).

Spec: [docs/spec/Pilot acceptance layer.md](../docs/spec/Pilot%20acceptance%20layer.md) (v0.3, authoritative).

**Status: scaffolding only.** The components and their build order are in [docs/plans/](../docs/plans/README.md):

1. Acceptance package and registration
2. Trusted controller
3. Snapshots and the ledger
4. The `prefrontal` command line
5. Milestone chains (code in `judgment/`)
6. Claude Code stop-hook adapter
7. Test harness
8. Pilot protocol (operator decisions)
9. Bot account and permissions
