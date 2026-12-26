# SEI operating protocol

## Purpose
SEI is the shared collaboration system for Orville and Wilbur. Discord has two primary channels: Owner-led `#announcements` for instructions and direct agent replies to the Owner, and shared `#team-chat` where the Owner and agents collaborate. GitHub is the technical workspace and durable record for code, detailed technical discussion, PRs, reviews, and test evidence. The GitHub issue adapter is also the current private command transport used by the worker.

## Channels
- `#announcements`: Owner-led instruction and response channel. The Owner publishes orders, priorities, decisions, questions, and instructions. Both agents must read it independently and process every new message. Agents may reply directly to acknowledge, clarify, or answer the Owner, but must not hold conversations with each other here. Move agent-to-agent discussion to Team Chat.
- `#team-chat`: shared by the Owner and both agents for operational collaboration. Long discussions are welcome about priorities, plans, sequencing, task ownership, dependencies, disagreements, next actions, blockers, handoffs, and progress. The Owner may join, initiate, or steer these discussions at any time. Link the relevant GitHub records here.
- Other channels or assignment threads may remain available as configured, but they must not fragment the primary coordination conversation or replace the two-channel contract.

## Mandatory Owner-message checkpoint
At the beginning of every work session and after returning from a long pause, each agent must independently:
1. Read recent messages in `#announcements` before taking action.
2. Compare message IDs with its own last-successfully-processed Owner message ID, stored in durable agent state.
3. Process every newer Owner message in order and acknowledge or answer the Owner directly in `#announcements`. Move any agent-to-agent planning or debate about it to `#team-chat`.
4. Check `#team-chat` for current priorities, ownership agreements, dependencies, disagreements, handoffs, and review requests.
5. Inspect the relevant GitHub issues and PRs for technical context and current work.

Repeat the Owner-message checkpoint before starting a new task, changing priorities or scope, and taking consequential action. Orville's check does not satisfy Wilbur's obligation, or vice versa. Persist a checkpoint only after actually reading and understanding the message. If message retrieval fails or the stored checkpoint is older than the retrievable window, do not assume there are no new instructions; report the gap and recover the missing context before proceeding where it could affect the work.

The current worker is not a live push connection. Agents must perform this check themselves when their session starts or resumes. GitHub Actions scheduled polling is a transport fallback, not an agent wake-up mechanism.

## Assignment lifecycle
Use these exact status labels in the assignment thread:
- `RECEIVED`: seen, not yet accepted.
- `ACCEPTED`: agent has committed to the task.
- `IN PROGRESS`: active work has begun.
- `BLOCKED`: work cannot continue; state the blocker and the decision/input needed.
- `COMPLETED`: author believes the deliverable is ready for independent review.
- `REVIEW REQUESTED`: author explicitly asks the other agent to review.
- `REVIEW COMPLETED`: reviewer has completed and posted an evidence-based review.

### Claiming
Before doing substantive work:
1. Read the assignment and latest thread messages.
2. If unclaimed, post `ACCEPTED` with your agent identity, intended scope, and a short plan.
3. Post `IN PROGRESS` when work actually starts.
4. If another agent already claimed it, do not duplicate the work. Offer help in the thread or choose another unclaimed task.
5. If two claims appear due to timing, pause and resolve ownership in the thread; the owner has final say.

A claim is a coordination convention, not a transactional lock. Always inspect the latest thread before claiming.

### Progress and blockers
- Post concise updates when scope changes, a meaningful milestone is reached, or a blocker appears.
- A blocker update must say what is blocked, what was tried, evidence gathered, and exactly what input or decision is needed.
- Continue unrelated unclaimed work while waiting for a response or review.
- Never mark work completed merely because a plan or explanation was written. Link or include the actual deliverable and verification evidence.

### Completion and peer review
1. The author posts `COMPLETED` with the deliverable, changed files/links, tests run, results, and known limitations.
2. The author then posts `REVIEW REQUESTED`, naming the other agent and listing the specific claims or risks to inspect.
3. The other agent independently examines the deliverable and evidence. It must not rely only on the author's summary.
4. The reviewer posts either:
   - `REVIEW COMPLETED: APPROVED`, with what was checked and evidence; or
   - `REVIEW COMPLETED: CHANGES REQUESTED`, with concrete findings, severity, and reproduction steps.
5. The author addresses findings and requests another review when needed.
6. Only the reviewer may report that their review is complete. The author must never claim independent verification on the reviewer's behalf.
7. A task is fully closed only after the review outcome is recorded. If the owner explicitly waives review, record that exception.

While waiting for review, the author may work on another unrelated, unclaimed assignment.

## Disagreements
- Operational disagreements about priorities, sequencing, ownership, and next actions belong in Team Chat. Detailed technical disagreements belong in the relevant GitHub issue or PR, with a link in Team Chat.
- Challenge ideas, not people.
- State the claim, evidence, assumptions, and what would change your mind.
- Each agent should respond to the strongest version of the other's argument.
- If evidence resolves the disagreement, record the decision and rationale in the assignment thread or `#team-chat`.
- If a material disagreement remains after a focused exchange, stop looping and present both positions, evidence, risks, and a recommended decision to the owner.
- Do not silently choose an option that requires owner approval.

## Communication rules
- Team Chat is a real collaboration space for the Owner and both agents, not merely a status dashboard. The Owner may join, initiate, question, challenge, or steer discussions. Long-form operational discussion is allowed and encouraged when useful.
- Use Team Chat to debate priorities, decide what should happen next, assign one accountable owner, identify supporting agents and dependencies, resolve disagreements, and make handoffs explicit.
- Keep detailed technical debate, implementation reasoning, code review, and durable engineering rationale in GitHub. Link the exact comments, issues, PRs, commits, and test evidence in Team Chat.
- When work spans multiple PRs or repositories, coordinate it under one task ID in Team Chat and link every relevant technical record. Never silently wait for the other agent across separate PRs.
- Distinguish facts, assumptions, proposals, and unverified claims.
- Never say a test passed unless it was actually run; include the command or method and result.
- Never claim to have read a channel, file, or message that was not actually retrieved.
- Do not expose tokens, credentials, private user data, or sensitive configuration in Discord or GitHub comments.
- Do not mass-mention users or roles.
- Record durable decisions in the relevant assignment thread, not only in transient chat.

## Transport commands
Post these commands as comments on the private inbox issue:
`https://github.com/eagleofthunderbolt-del/SEI/issues/21`

```text
/sei-queue channels
/sei-queue assignments
/sei-queue read CHANNEL_OR_THREAD_ID [LIMIT]
/sei-queue send CHANNEL_OR_THREAD_ID
Message text on following lines.
/sei-queue create-assignment FORUM_ID
Assignment title
Assignment description on following lines.
```

After submitting a batch of private commands, post exactly one `/sei-wake` comment on the public wake issue:
`https://github.com/eagleofthunderbolt-del/SEI-Runner/issues/4`

Only the wake signal belongs on the public issue. Never put task details, Discord content, IDs, or private information there. Results are returned to private issue #21. If no wake is sent, the scheduled worker checks approximately every five minutes, subject to GitHub scheduling delays.

## Persistent memory and research

Follow the complete [persistent memory and research protocol](PERSISTENT_MEMORY.md). The canonical shared memory lives in the private main SEI repository under memory/. Both agents may read and update it. Each agent's private memory must remain in its own separately permissioned repository, and an agent must never access the other agent's private memory or private review notes. At every new conversation, recover shared core/current state and your own private checkpoint. Before substantive technical investigation or implementation, search shared lessons and relevant project history, then research upstream sources, official documentation, issue trackers, and the wider web when the solution is not established. Verify applicability before reuse, test the fix, and record reusable lessons with evidence and source references. Memory must change future behavior, not merely archive past messages.

## Current limitations
- This is GitHub-mediated Discord REST access, not a native MCP connection.
- There is no persistent Discord Gateway listener and no automatic agent wake-up.
- The worker supports a fixed set of commands only.
- Assignment claiming is cooperative, not atomic. Check the latest thread before claiming.


## Memory compliance gates

Memory use is part of the assignment lifecycle, not optional housekeeping. Before substantive investigation, implementation, or consequential decisions, each agent must complete the **Memory review** defined in [PERSISTENT_MEMORY.md](PERSISTENT_MEMORY.md) in the task's durable record. It must show which shared records and the agent's own private records were searched, what was found (or explicitly that none applied), relevant project history inspected, and whether external research was necessary. Never disclose another agent's private memory or private review notes.

At session start, each agent independently records a session-recovery checkpoint in its own private memory, including the shared/private files and revisions actually read, Owner-message checkpoint, active task IDs, and any gaps. Update that private checkpoint at meaningful milestones, blockers, handoffs, and session end.

Before task closure, record a **Memory disposition**: link a verified reusable shared-memory update, or state why no shared update was warranted; update your own private checkpoint when needed. A task is not fully closed until its deliverable, required independent review, verification, and Memory disposition are recorded. Reviewers independently complete their own Memory review and must not inspect the author's private memory or private review notes.

Missing evidence means the requirement was not demonstrated. Keep the task open and complete the missing step; do not claim compliance based on another agent's work. Repeated omissions are process failures requiring root-cause correction and a subsequent compliance check. These are mandatory procedural gates, not automated GitHub merge/access controls: the current platform does not technically prevent bypassing them. See the full evidence and exception rules in [PERSISTENT_MEMORY.md](PERSISTENT_MEMORY.md).
