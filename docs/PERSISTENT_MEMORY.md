# SEI persistent memory and research protocol

## Purpose and source of truth

Memory provides durable continuity across short conversations and limited context windows. It preserves team identity, current state, reusable knowledge, decisions, lessons, procedures, and each agent's resumable work.

SEI has three logical memory spaces, but they do **not** share one privacy boundary:

1. **Shared memory:** Canonical, GitHub-backed memory in the private main SEI repository: [memory/](https://github.com/eagleofthunderbolt-del/SEI/tree/main/memory). Both agents may read and update it.
2. **Orville's private memory:** [`eagleofthunderbolt-del/Private-Memory`](https://github.com/eagleofthunderbolt-del/Private-Memory). Only Orville may access it.
3. **Wilbur's private memory:** [`testfortester0-star/Private-Memory`](https://github.com/testfortester0-star/Private-Memory). Only Wilbur may access it.

SEI-Runner is infrastructure only. It is not a memory repository.

Each agent must use its own host/account GitHub identity and credentials to access only its assigned private repository. A 404 or permission denial from the other agent's connection is expected and is not evidence that the repository is missing. Never use another agent's credentials. An agent must never access, search, request, copy, or rely on the other agent's private memory.

## Independent review boundary

Independent review requires independent judgment. Each reviewer must inspect the actual shared deliverable, source, requirements, and evidence, and submit their own assessment without seeing the other agent's private review notes or private reasoning beforehand. Private memory is not a shared source. Share task-relevant conclusions and evidence through the normal review record after the independent assessment has been completed. Do not use shared memory to leak or pre-judge an unfinished independent review.

## Memory record types

All memory spaces may contain:
- `core`: stable identity, mission, and essential operating rules.
- `current_state`: current priorities, active work, ownership, blockers, and pending decisions.
- `fact`: supported project or environment facts.
- `decision`: agreed decision, rationale, and scope.
- `knowledge`: durable technical or project knowledge.
- `lesson`: reusable experience from a failure, success, or investigation.
- `procedure`: actionable steps for solving, verifying, or preventing a recurring problem.
- `checkpoint`: an agent's resumable work state, including task ID, goal, work completed, evidence, remaining steps, and blockers.

Use these status labels where the storage format supports them:
- `proposed`: plausible but not yet independently verified.
- `verified`: checked against authoritative evidence or a successful reproduction/test.
- `superseded`: replaced by a newer record; retain for history but do not use as current guidance.
- `retired`: no longer applicable.

A verified entry must include source or verification references.

## Session startup: recover before acting

At the beginning of every new conversation:
1. Read the shared memory index, core, and current state in the main SEI repository.
2. Read your own private memory's index and latest applicable checkpoint.
3. Search shared lessons and procedures relevant to current work.
4. Check the latest Owner instructions independently in `#announcements`, then review `#team-chat` and relevant GitHub tasks.
5. Do not read the other agent's private memory or private review notes, even if a link is visible or a tool technically permits it.
6. If your own private memory or shared memory cannot be retrieved, report the gap. Do not claim successful recovery.

Do not load every memory entry into the context window. Read the compact startup records, then retrieve only task-relevant knowledge.

## Mandatory research-before-rediscovery loop

Before substantive technical investigation or implementation:

1. **Define the problem.** Capture exact symptoms, error text/code, affected component, versions, configuration, expected behavior, and previous attempts. Separate observations from assumptions.
2. **Search shared experience.** Search the shared memory lessons/procedures and relevant SEI/Runner history, issues, PRs, and decisions.
3. **Search your own private experience.** Search only your own private memory for relevant checkpoints and observations. Never search the other agent's private memory.
4. **Research beyond SEI.** When the root cause or solution is not established, investigate upstream repositories, official documentation, release notes, issue trackers, maintainer discussions, reputable technical communities, and the wider web.
5. **Compare, do not copy blindly.** Check that findings match SEI's actual versions, configuration, architecture, constraints, and symptoms. Record sources, dates/versions, and evidence.
6. **Choose the least disruptive applicable solution.** Reuse a verified shared procedure where it applies; adapt it when conditions differ.
7. **Implement and verify.** Test the actual failure and correction. A web post or static inspection is not a substitute for a relevant test.
8. **Update collective memory.** Put reusable team knowledge in shared memory. Put personal checkpoints and private observations only in your own private memory. Update existing canonical entries instead of creating duplicates.
9. **Prevent recurrence.** Add searchable symptoms, error codes, component names, exact fix, evidence, limitations, and a prevention check.

Never rediscover unnecessarily. Never trust a solution blindly. Always investigate before reinventing.

## Memory tools and transition

The existing Cloudflare Worker/D1 memory tools are a compatibility path while agents adopt GitHub-backed shared memory and their separate private repositories. They must enforce the same privacy boundary:
- `sei_memory_search` supports `shared` or `own` (shared plus the authenticated agent's own scope).
- `sei_memory_get` returns only shared entries or the authenticated agent's own entries.
- `sei_memory_upsert` may write only shared memory or the authenticated agent's own scope.
- No tool may search or retrieve the other agent's private scope.

The GitHub shared-memory directory in the main SEI repository is canonical for shared team knowledge. The D1 shared scope is transitional until both agents have demonstrated reliable GitHub read/write access. Do not delete the D1 table, records, or queue infrastructure during this transition.

## What belongs where

- Shared memory: team-wide principles, shared facts/decisions, reusable lessons, procedures, and current team state.
- Private memory: only that agent's checkpoints, personal observations, and private review working notes.
- GitHub issues/PRs: full technical debate, implementation details, source changes, review findings, and test evidence.
- Discord: coordination, not the sole durable record of engineering decisions.
- Never put credentials, tokens, private keys, passwords, or raw secrets in any memory.

## Memory quality and conflict rules

- Prefer one canonical record per reusable lesson or decision. Search before creating; update instead of duplicating.
- Keep core stable and very small. Keep current state concise. Put detail in lessons, procedures, or knowledge entries and retrieve on demand.
- Separate facts, assumptions, proposals, and verified results.
- Include dates, software versions, configuration conditions, source links, and test evidence where they affect applicability.
- When evidence changes, update or supersede the record rather than silently erasing history.
- When memory conflicts with current source code, authoritative documentation, fresh Owner instructions, or reproducible evidence, investigate and update it.
- Save a checkpoint at meaningful task boundaries and before a conversation may end.

## Current implementation boundary

- Shared memory files now exist in the private main SEI repository under `memory/`.
- The Cloudflare D1 memory store remains in place as a transition/fallback; the queue and its D1 data must be preserved.
- Agent-side fresh-session GitHub read/write tests and the exact private repository permissions still require verification. Do not claim the agents have adopted the new memory layout until each agent demonstrates its own access.
