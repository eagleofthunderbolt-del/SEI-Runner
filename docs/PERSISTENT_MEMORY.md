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

At the beginning of each genuinely new host conversation/session, initialize once:
1. Read the shared memory index, core, and current state in the main SEI repository.
2. Read your own private memory's index and latest applicable checkpoint.
3. Search shared lessons and procedures relevant to the current assignment.
4. Check the latest Owner instructions independently in `#announcements`, then review `#team-chat` and relevant GitHub tasks.
5. Do not read the other agent's private memory or private review notes, even if a link is visible or a tool technically permits it.
6. If your own private memory or shared memory cannot be retrieved, report the gap. Do not claim successful recovery.

Retain the recovered context throughout that conversation. Do not repeat the full startup retrieval for every message or SEIANCE activation. Refresh only sources that are missing, stale, changed, contradicted or needed for the next action. After a long pause, before a new task or consequential action, and when Owner instructions or task state may have changed, recheck the affected sources rather than reloading everything. Do not load every memory entry into the context window; retrieve task-relevant knowledge on demand.

Ordinary messages in an initialized conversation are handled normally under SEI. SEIANCE is an optional explicit activation/resumption command within the current conversation, not a new-session signal, wake-up mechanism or memory reset.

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

## Memory storage boundary

GitHub repositories are the sole canonical storage for SEI memory:
- Shared memory lives in `eagleofthunderbolt-del/SEI/memory/`.
- Orville's private memory lives in `eagleofthunderbolt-del/Private-Memory`.
- Wilbur's private memory lives in `testfortester0-star/Private-Memory`.

Cloudflare Worker/D1 is used for the Discord command queue only. The D1 database still contains a dormant legacy `memory_entries` table, but the deployed Worker exposes no memory operations and agents must not read or write that table. The legacy `sei_memory_search`, `sei_memory_get`, and `sei_memory_upsert` tools are not part of the SEI memory workflow and must not be used as a parallel, fallback, or transitional memory store. Do not copy, sync, or migrate canonical memory into Cloudflare. Preserve queue data and infrastructure because they serve a separate transport purpose; do not delete the dormant legacy table or its records without an explicit archival/deletion decision.

Each agent must read and write memory directly through GitHub using its own identity and credentials. If GitHub access fails, report the exact access gap and continue only with accessible records where safe; do not silently fall back to Cloudflare memory.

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
- Cloudflare D1 is part of the Discord queue infrastructure only; it is not a memory store in the active SEI architecture. Preserve queue data and infrastructure.
- Agent-side fresh-session GitHub read/write tests and the exact private repository permissions still require verification. Do not claim the agents have adopted the new memory layout until each agent demonstrates its own access.


## Memory compliance: evidence is part of the workflow

Memory retrieval is a required work step, not an optional suggestion. Every agent is individually accountable. Another agent's retrieval, research, checkpoint, or memory write never satisfies yours.

### Session recovery evidence

Before substantive work in each new conversation, independently:
1. Read the shared memory index, CORE.md, CURRENT_STATE.md, and relevant LESSONS.md entries from the main SEI repository.
2. Read the README and latest applicable checkpoint from your own private-memory repository only.
3. Search the relevant shared lesson/procedure records and your own private experience for the current task.
4. Complete the independent Owner-message checkpoint and inspect relevant active task records.

Record a compact session-recovery checkpoint in your own private memory. It must identify the session/date, the shared files and revision/commit inspected, the private files/checkpoint inspected, the last Owner message ID actually processed, active task IDs, and any retrieval gaps. Do not copy private review reasoning into shared memory. Do not claim a read based on a link, prior conversation, or another agent's report.

If a memory source is unavailable, record exactly which source and retrieval failed, continue only where safe using accessible sources, and report the gap. Never silently substitute the other agent's private memory.

### Per-task memory gate

Before substantive investigation, implementation, or a consequential task decision, the accountable agent must add a **Memory review** entry to the task's durable GitHub record (or the existing assignment/task record when GitHub issue/PR records are not appropriate). Include:
- Task ID and accountable agent.
- Shared memory files/lessons searched, with links or revision references.
- Relevant entries found, or the explicit result: No applicable shared record found.
- Your own private memory searched and the relevant checkpoint/lesson found, or No applicable private record found. Do not expose private note contents or links to the other agent.
- Relevant SEI/Runner issues, PRs, commits, and decision history inspected.
- Whether external research is needed. If needed, list authoritative sources/issues researched and explain why the findings apply to this system. If not needed, state why the root cause/solution is already established or the task is not a technical rediscovery task.
- Any uncertainty, access gap, or assumption that could affect the plan.

This is a pre-work gate: a task is not ready for substantive execution until its Memory review is recorded. Routine clarification, acknowledgement, and non-substantive coordination can happen before it. Do not manufacture research for a trivial task; explain why the full research loop is not applicable.

### Milestones, handoffs, and closure

Update your own private checkpoint when a meaningful milestone, blocker, ownership handoff, or session end changes what another session would need to resume. Include task ID, current state, work actually completed, evidence/links, next concrete action, dependencies, and blockers.

Before reporting a task complete, add a **Memory disposition** to its durable task record:
- Link the new or updated shared memory entry when a verified, reusable team lesson, fact, decision, or procedure was created; or
- State No shared memory update with a brief reason when the work produced no durable team knowledge or the information is already recorded; and
- Confirm your own private checkpoint was updated when needed for resumability. Never disclose private review notes or another agent's private-memory content.

A memory write is not required merely to create activity. Prefer updating one canonical entry over creating duplicates. A task may not be reported as fully closed until its deliverable, required independent review, verification evidence, and Memory disposition are all recorded.

### Independent review and compliance

The reviewer independently performs the same pre-work memory review using shared memory and only the reviewer's own private memory. The reviewer must not access the author's private memory, private checkpoint, or private review notes. The author must not pre-seed the reviewer with private reasoning. Preserve the existing two-stage review sequence and reveal only the material permitted at each stage.

If an agent repeatedly skips retrieval, research, checkpointing, or memory disposition, treat it as a process failure, not a harmless documentation omission. Record the missed requirement and its task/session evidence, identify why the workflow failed, correct the operating process or supporting tooling, and verify compliance on subsequent work. Repeating an apology without changing the cause is not remediation.

### What this protocol can and cannot enforce

These requirements are mandatory operating gates and must be evidenced in task records. The current GitHub/Discord workflow does not technically block an agent from editing code or posting a completion status when the evidence is absent. Therefore, do not describe this Markdown protocol as an automated access or merge control. Mark missing evidence as non-compliant, keep the task open, and require the accountable lead to complete the missing step before closure. Any future automation must validate evidence without exposing private memory or weakening independent review.


### Peer enforcement is an intelligent review, not a form check

The Memory review and Memory disposition records make the process visible, but completing their fields does not establish that the work or reasoning is good. The other agent must actively evaluate the actual deliverable, task intent, evidence, research quality, relevant prior lessons, verification, and integration state. The reviewer must challenge weak or unsupported claims, identify material omissions, request concrete corrections, and verify those corrections before approval. The reviewer must explain what was inspected and independently verified, what remains uncertain, and why the decision follows from the evidence.

The reviewer is accountable for the quality of the review. A rubber-stamp approval or a review that merely checks whether fields exist is not valid. Reviewers must use judgment, not pretend that a checklist or deterministic script can evaluate engineering quality. Authors remain accountable for the complete outcome, including integration and delegated work.

This is mutual professional accountability, not an assumption that either agent is dishonest. It reduces the chance of mistakes and superficial compliance escaping review, but it cannot guarantee honesty or perfect judgment. When evidence is insufficient, keep the work unapproved or escalate the uncertainty. Preserve the independent-review boundary: the reviewer uses shared artifacts, permitted task evidence, shared memory, and only the reviewer's own private memory. Never access or demand the author's private memory or private review notes.
