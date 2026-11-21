# Milestone Branch Workflow

`main` holds the latest reviewed and integrated project state. Milestone branches hold work for one milestone and are pushed to GitHub. Use these names:

| Branch | Scope | Tracking files |
|---|---|---|
| `milestone/1-sdi` | Phase 1 Milestone 1 SDI DWH through queries | `milestones/m1/handout.md`, `milestones/m1/log.md` |
| `milestone/2-inventory` | Phase 2 inventory, expiry, replenishment | `milestones/m2/handout.md`, `milestones/m2/log.md` |
| `milestone/3-traceability` | Phase 3 traceability and cold chain | `milestones/m3/handout.md`, `milestones/m3/log.md` |

The three milestone branches are initialized from the current `main`. Keep Milestones 2 and 3 inactive until their turn. Before starting either one, merge the latest integrated `main` into it. Keep work and evidence on the active milestone branch. At each checkpoint, add a dated log entry and update the handout status, decisions, verification, and evidence. Commit those updates with the code they describe.

When a milestone passes review, merge it into `main`; obtain the user's push approval before publishing `main`. Before starting the next milestone, ensure its branch includes the newly integrated `main` state. Fast-forward or merge `main` into an inactive branch before implementation. Avoid independent copies of shared dimensions and ingestion code across branches.

The optional enterprise constellation can use `milestone/4-constellation` with `milestones/bonus/handout.md` and `milestones/bonus/log.md` when bonus work starts.

Phase 1 also has its own Milestone 2 for business BI and refresh. It is distinct from Phase 2 inventory. Plan branch `milestone/1-sdi-bi` from the reviewed integrated DWH when BI begins, with tracking in `milestones/phase1-m2-bi/`. See `docs/milestone_scope.md`.

## Push approval

Prepare and check changes locally. Before every push to GitHub, present the branch and changes and ask the user once for approval. Wait for that approval before pushing. Earlier push permissions do not waive this requirement, added by the user on 21 November 2026.
