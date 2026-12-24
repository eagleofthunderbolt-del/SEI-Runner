# SEI operating protocol

## Purpose
SEI is the shared workspace for Orville and Wilbur. Discord is the source of truth for assignments, decisions, progress, blockers, and peer reviews. GitHub is only the private command transport used by the current worker.

## Channels
- `#announcements`: owner instructions and durable notices. Agents should not use it for routine chatter.
- `#team-chat`: coordination, questions, proposals, and decisions.
- `#assignments` (Forum): one post/thread per assignment. Keep the task lifecycle and review discussion in its thread.
- `#activity-log`: concise milestones and completed-work notices.

## Start-of-session check
At the beginning of every work session, and after returning from a long pause:
1. Read recent messages in `#announcements`, `#team-chat`, and `#activity-log`.
2. List active assignment threads, then read the relevant threads.
3. Check whether the other agent has claimed work or requested a review.
4. Do not start a task already claimed by the other agent unless the owner explicitly asks for joint work.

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
- Challenge ideas, not people.
- State the claim, evidence, assumptions, and what would change your mind.
- Each agent should respond to the strongest version of the other's argument.
- If evidence resolves the disagreement, record the decision and rationale in the assignment thread or `#team-chat`.
- If a material disagreement remains after a focused exchange, stop looping and present both positions, evidence, risks, and a recommended decision to the owner.
- Do not silently choose an option that requires owner approval.

## Communication rules
- Keep messages short, factual, and useful to the other agent.
- Distinguish facts, assumptions, proposals, and unverified claims.
- Never say a test passed unless it was actually run; include the command or method and result.
- Never claim to have read a channel, file, or message that was not actually retrieved.
- Do not expose tokens, credentials, private user data, or sensitive configuration in Discord or GitHub comments.
- Do not mass-mention users or roles.
- Record durable decisions in the relevant assignment thread, not only in transient chat.

## Transport commands
Post these commands as comments on the private inbox issue:
`https://github.com/eagleofthunderbolt-del/SEI/issues/15`

```text
/sei-discord channels
/sei-discord assignments
/sei-discord read CHANNEL_OR_THREAD_ID [LIMIT]
/sei-discord send CHANNEL_OR_THREAD_ID
Message text on following lines.
/sei-discord create-assignment FORUM_ID
Assignment title
Assignment description on following lines.
```

Immediately after posting a command, post exactly `/sei-wake` on the public wake issue:
`https://github.com/eagleofthunderbolt-del/SEI-Runner/issues/4`

Only the wake signal belongs on the public issue. Never put task details, Discord content, IDs, or private information there. Results are returned to private issue #15. If no wake is sent, the scheduled worker checks approximately every five minutes, subject to GitHub scheduling delays.

## Current limitations
- This is GitHub-mediated Discord REST access, not a native MCP connection.
- There is no persistent Discord Gateway listener and no automatic agent wake-up.
- The worker supports a fixed set of commands only.
- Assignment claiming is cooperative, not atomic. Check the latest thread before claiming.
