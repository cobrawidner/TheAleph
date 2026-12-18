# The Aleph | Art queue

One row per deliverable. Start with ART-001 and increment the highest number. The table starts empty. Use repository-relative paths. Keep completed rows for history.

| ID | Priority | Asset and brief | State | Owner | Revision and proof | Updated |
| --- | --- | --- | --- | --- | --- | --- |
| ART-001 | High | Hero combat stances: tune the five load-out poses (standing and walking, outside town) in art/concepts/classes/stances.json. How-to in HANDOFF.md. | Review | Codex | r2: art/concepts/proof/stance_review_r2.png, art/concepts/proof/stance_dirs_r2.png and art/concepts/proof/stance_editor_r2_*.png (r1 preserved) | 2026-12-18 |
| ART-002 | High | Worn shield looks by tier: 3 new held-shield models (buckler, tower, aegis) beside today's ballistic shield, 5 views each, for the hero's shield layer. Spec in HANDOFF.md. | Integrated | Claude | r1 approved by Travis; in game: art/concepts/proof/shields_ingame.png | 2026-12-18 |

## Workflow

- **Requested** — Claude or Travis adds the asset, tier, intended use, references, required size, views or frames, pivot, format and target path as applicable. Put long specs in HANDOFF.md under the same ID. Assign Codex for art.
- **In progress** — The assignee claims the row before working. Re-read before saving and preserve concurrent changes.
- **Review** — Codex links the revision and proof for Travis. For changes, return to In progress and keep the previous proof.
- **Ready** — Record Travis's approval and revision in HANDOFF.md. Assign Claude for integration. A changed revision needs fresh review.
- **Integrated** — Claude records the runtime paths and verification results. Mark Done after verification passes.
- **Blocked** — Record the missing decision or dependency and who can resolve it. Resume the prior state when resolved.

Use YYYY-MM-DD for updates. For equal priorities take the oldest request first. Do not infer approval from silence.
