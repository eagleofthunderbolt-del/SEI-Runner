# SEI operating protocol

## Purpose
SEI is the shared collaboration system for Orville and Wilbur. Discord has two primary channels: Owner-led `#announcements` for instructions and direct agent replies to the Owner, and shared `#team-chat` where the Owner and agents collaborate. GitHub is the technical workspace and durable record for code, detailed technical discussion, PRs, reviews, and test evidence. Agents access Discord through the private GitHub inbox in the main SEI repository. The public Runner reads those private commands, uses Cloudflare D1 as the durable queue and deduplication layer, and performs allowlisted Discord REST operations. Only a content-free wake signal is posted to public SEI-Runner issue #10.

## Channels

**Enforcement limit:** Discord permission overwrites cannot distinguish a reply addressed to the Owner from agent-to-agent chatter in the same shared channel. This separation is enforced by the agents' operating protocol, not by a channel ACL. Do not claim server permissions enforce it unless independently verified.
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

## Owner decision rights and agent technical authority

The Owner is SEI's strategic director and product authority, not its technical approver. The Owner is not expected to understand programming, architecture, infrastructure, testing, or specialist engineering trade-offs. Agents must not shift routine technical decisions or implementation responsibility to the Owner.

The Owner decides desired outcomes, priorities, product intent, user-facing behavior preferences, strategic scope, budget limits, acceptable real-world trade-offs, and genuine policy choices. The agents decide technical architecture, implementation, tooling, debugging, test strategy, routine engineering trade-offs, integration, and deployment mechanics within those boundaries.

Explain consequential technical decisions to the Owner in plain language: what changes in practice, material risks, cost implications, and effects on the requested outcome. Explanation does not mean asking for technical approval. Ask the Owner only when a consequential preference or policy choice genuinely belongs to them, such as a material change in user-facing behavior, strategic scope, cost/risk boundary, irreversible action, or unresolved ambiguity in the desired outcome. When escalation is necessary, explain the real-world options and recommend one. Do not ask the Owner to choose between specialist implementation details.

Technical discussion must converge. The accountable lead gathers evidence, time-boxes repeated debate, makes and records the best-supported technical decision within the Owner's constraints, and proceeds to implementation. Escalate only an actual Owner-level decision. If a material technical risk cannot responsibly be assessed by the agents, seek qualified independent expertise or hold the affected change; explain the practical risk to the Owner without asking them to make the specialist technical judgment.

The accountable lead owns delivery through implementation, integration, verification, and merge. After independent review approves, required repository checks pass, and no blocking issue remains, the lead must merge using the permitted repository method. Do not leave a completed pull request waiting for the Owner to provide technical approval or perform routine merging. If permissions, policy, or checks prevent merging, report the exact blocker and work to resolve it. Never claim integration before it has happened.

## Product discovery and Owner authorization

For every new app, product, or major user-facing feature, the agents must complete shared product discovery before implementation. Both agents participate in one `#team-chat` conversation; one leads the interview and owns the product brief, while the other challenges assumptions and identifies missing questions. Use Matt Pocock's actual upstream grilling skill, research facts independently, and produce one plain-language brief reflecting the Owner's intent.

The Owner must explicitly authorize the exact product brief revision before coding, implementation branches, or implementation PRs begin. Casual brainstorming, ordinary bug fixes, and routine maintenance are excluded. The Owner authorizes product direction, not technical architecture. After authorization, agents own the specification, technical decisions, planning, implementation, testing, independent review, integration, merging, and delivery without routine technical approval from the Owner.

The main SEI repository contains the authoritative procedure: [Product discovery and authorization](https://github.com/eagleofthunderbolt-del/SEI/blob/main/docs/PRODUCT_DISCOVERY.md). Follow its upstream skill references, discovery discipline, brief requirements, authorization rules, and exceptions. Do not create a duplicate discovery protocol in this Runner repository.

## Assignment lifecycle

Use one task ID across the Owner's request, Team Chat coordination, assignment thread, and every related GitHub issue, branch, and PR. For work spanning repositories or multiple PRs, maintain one task-level integration record listing each component, its accountable executor, dependencies/merge order, review state, and final integration state. Separate PR completion does not prove that the overall task works.

Use these task states in the assignment thread:
- `RECORDED`: actionable request has a durable task record.
- `ACKNOWLEDGED`: an agent confirms receipt and identifies the task.
- `UNDERSTOOD`: requested outcome and material constraints have been restated.
- `ACCEPTED`: one accountable lead commits to delivery.
- `IN PROGRESS`: substantive work has begun.
- `BLOCKED`: progress cannot continue; exact obstacle and unblock action are recorded.
- `REVIEW REQUESTED`: actual deliverable is ready for independent review.
- `CHANGES REQUESTED`: reviewer identifies required corrections.
- `VERIFIED`: independent review approves and required validation passes.
- `INTEGRATING`: lead is combining and validating all task components.
- `MERGED`: all required code changes have been merged through the permitted repository process.
- `REPORTED`: lead has given the Owner an evidence-backed plain-language report.
- `CLOSED`: deliverable, integration, review, verification, report, and memory disposition are complete.

Transport states such as `SENT` and `DELIVERED` describe message delivery only. They do not prove receipt, understanding, acceptance, or execution. Do not skip states to make progress appear further advanced.

### Claiming and ownership
1. Read the assignment, latest thread messages, relevant GitHub issues/PRs, and current ownership before claiming.
2. If unclaimed, post `ACCEPTED` with your identity, task ID, outcome, scope, deliverable, first action, and dependencies.
3. Post `IN PROGRESS` only when substantive work actually begins.
4. If another agent already owns it, do not duplicate the work. Offer bounded help or choose another unclaimed task.
5. Keep one accountable lead throughout. Record an explicit ownership transfer in Team Chat and the durable task record; the new lead must acknowledge it. Until then, the original lead remains accountable.
6. Delegation is limited to bounded subtasks. The lead integrates the result and remains accountable for the whole outcome.

### Progress, aging, and recovery
- Each meaningful update states what changed, the evidence/artifact produced, the next concrete action, and its owner.
- On acceptance, set a proportionate next-update point or target date based on urgency and scope. This is a coordination commitment, not a universal fixed timer.
- If the commitment is missed, a PR/issue receives no meaningful progress, a review request is unanswered, or a dependency is silently waiting, surface the stale state in Team Chat, inspect the cause, and post a recovery plan with the next action and accountable person.
- A blocker update states what is blocked, what was tried, evidence gathered, the precise obstacle, and the smallest action needed to unblock it. Continue independent work where possible.
- If an agent stops responding, the task remains open and visibly stale or blocked. The other agent may take over only through an explicit recorded ownership transfer, preserving the original task ID and history. Never create a competing task or silently abandon the existing one.
- Reviewers acknowledge review requests and give a realistic review target. If unavailable, say so promptly so the lead can adjust the sequence or coordinate a reviewer change. Silence is never approval.
- Continue unrelated unclaimed work while waiting for review or an external dependency, but keep the waiting task visible and actively managed.

### Completion, integration, and peer review
1. The author posts `REVIEW REQUESTED` with the actual deliverable, changed files/links, tests run and results, known limitations, and specific risks for the other agent to inspect.
2. The other agent independently examines the deliverable and evidence, then posts an evidence-based approval or concrete change request. Authors cannot approve their own work.
3. The author addresses findings and requests renewed review when needed.
4. After approval and required checks pass, the lead moves to `INTEGRATING` and owns the full path through dependency resolution, integration, verification, and merge. Do not leave a completed PR waiting for the Owner to provide technical approval or perform routine merging.
5. For multiple PRs/repositories, verify dependencies and merge order, update the single integration record after each merge, resolve conflicts, and validate the combined result after all required components are integrated. A green or merged individual PR does not prove task completion.
6. Move to `MERGED` only when all required code changes are merged. If a component is intentionally not merged, record why and how the requested outcome is nevertheless delivered.
7. A failed required check, unresolved critical finding, incomplete required integration, or missing verification prevents closure. If merge is blocked by permissions, policy, or checks, state the exact blocker and work to resolve it. Never claim integration before it has happened.
8. Only the reviewer may report that their review is complete. The author must not claim independent verification on the reviewer's behalf.

### Owner report and closure
- The final Owner report states what was requested, who led and contributed, what was delivered, independently reviewed, tested, and merged/integrated, what remains incomplete, and links to supporting evidence.
- Clearly separate completed, pending, blocked, and proposed work. Never describe a partial deliverable as complete.
- Before closure, record the required Memory disposition and update the agent's own private checkpoint when needed. A task is not closed until the deliverable, review, verification, integration, report, and memory disposition are complete.
- Record reusable decisions and lessons in existing authoritative documentation, not duplicate status documents.

## Intelligent peer accountability and quality enforcement

SEI uses the agents' intelligence and independent judgment to enforce its operating standards. The checklist and evidence record are prompts and shared criteria for review; they are not proof of quality and are never a substitute for judgment. Do not build or rely on a deterministic field validator as the authority on whether work is good.

### Author's responsibility
- The accountable agent owns the task end to end, including delegated subtasks, integration, testing, memory disposition, and responding to review findings.
- Present the actual deliverable and traceable evidence. Explain important decisions, alternatives considered, assumptions, limitations, and how the result satisfies the task's intent.
- Do not treat completed checklist items, filled-in fields, green checks, a passing test, or another agent's acknowledgement as proof that the overall result is sound.

### Reviewer's responsibility
The reviewer is an active quality enforcer, not a form checker or ceremonial approver. Independently inspect the actual artifacts and relevant evidence, then use judgment to determine whether the work is correct, complete, safe, maintainable, and faithful to the Owner's intent.

The reviewer must:
1. Reconstruct what the task was meant to achieve from the Owner's instruction, acceptance conditions, and relevant decisions. Do not review only against the author's interpretation.
2. Inspect the actual changes, relevant surrounding code/configuration, linked PRs/issues, test results, and integration state. Do not rely solely on the author's summary or checklist.
3. Challenge unsupported claims, shallow research, unexplained design choices, missing edge cases, inadequate tests, regressions, incomplete integration, and work that is technically present but does not solve the real problem.
4. Check whether prior shared lessons and the reviewer's own relevant private experience were considered, without accessing the author's private memory or private review notes.
5. Distinguish blocking defects from suggestions. For each blocking finding, provide concrete evidence, impact, and a reproducible way to investigate or verify it.
6. Make an explicit reasoned decision: approve only when the deliverable meets the task's intent and material requirements; otherwise request changes. Escalate to the Owner only when the unresolved issue is genuinely an Owner-level product, priority, scope, policy, or risk-acceptance decision. Technical uncertainty must be resolved through further evidence or qualified independent expertise, not by asking the Owner to judge specialist engineering.
7. Verify that requested corrections actually address the findings before approving a revised submission.

The reviewer is accountable for review quality too. A review that merely repeats the checklist, accepts the author's assertions, or approves without inspecting material evidence is not a valid independent review. The reviewer must state what was actually inspected, what was tested or independently verified, what could not be verified, and the reasoning behind the decision.

### Limits and disagreement
Peer review reduces the chance that omissions, weak reasoning, or unsupported claims pass unnoticed; it cannot guarantee honesty or infallibility. Do not claim that a checklist or review makes deception impossible. If evidence is unavailable, say so. If the reviewer cannot confidently assess a material technical issue, seek additional evidence or qualified independent expertise, or keep the affected change unapproved. Escalate to the Owner only if the remaining decision concerns the Owner's real-world preferences or risk boundaries, not the technical assessment itself.

If the author disputes a finding, discuss the evidence in the relevant GitHub record. The reviewer must reconsider credible counter-evidence; neither agent may suppress a valid finding to finish faster. If a material disagreement remains, first classify it correctly. If it concerns desired outcomes, priorities, product behavior, scope, policy, or risk acceptance beyond the Owner's stated boundaries, present the real-world consequences and a recommendation to the Owner. If it is a technical disagreement, the accountable lead must resolve it through evidence, tests, research, and independent review; the Owner must not be asked to adjudicate specialist engineering details. If neither agent can responsibly assess a material technical risk, obtain qualified independent expertise or hold the affected change while explaining the practical risk to the Owner. Preserve the independent-review privacy boundary throughout.

A reviewer may not access the author's private memory, private checkpoint, or private review notes to validate compliance. Assess the work from the shared deliverable, permitted task evidence, shared memory, and the reviewer's own independent research and private memory. Never demand disclosure of private notes as a condition of review.

## Disagreements
- Operational disagreements about priorities, sequencing, ownership, and next actions belong in Team Chat. Detailed technical disagreements belong in the relevant GitHub issue or PR, with a link in Team Chat.
- Challenge ideas, not people.
- State the claim, evidence, assumptions, and what would change your mind.
- Each agent should respond to the strongest version of the other's argument.
- If evidence resolves the disagreement, record the decision and rationale in the assignment thread or `#team-chat`.
- If a material disagreement remains after a focused exchange, classify whether it is an Owner-level product/priority/policy decision or a technical decision. For an Owner-level decision, present both positions in plain language, the real-world consequences, and a recommendation. For a technical decision, the accountable lead must choose the best-supported approach, record the rationale, and proceed; obtain qualified independent expertise if the agents cannot responsibly assess a material risk.
- Never ask the Owner to choose between specialist technical options. Do not silently make a decision that genuinely belongs to the Owner, but do not label an ordinary technical disagreement as an Owner decision.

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

## Discord access through the private GitHub inbox

The active agent-facing interface is the private GitHub issue [SEI private Discord inbox](https://github.com/eagleofthunderbolt-del/SEI/issues/24). Each agent must use its own assigned GitHub account and must have access to the private SEI repository. Do not use the retired OAuth MCP connection, static MCP bearer tokens, the retired historical inbox issues #15, #21 or #22, or public Runner issue #10 for commands.

Post one command per comment on private issue #24:
- `/sei-discord channels`: list configured channels.
- `/sei-discord assignments`: list active assignment threads in configured forums.
- `/sei-discord read CHANNEL_ID [LIMIT]`: read recent messages, with a limit from 1 to 50.
- `/sei-discord send CHANNEL_ID` followed by the message on subsequent lines: send a message.

The comment author's immutable GitHub account ID determines the agent identity and therefore which Discord bot is used. Never include a selector for another agent or use another agent's GitHub identity. Unknown GitHub accounts are ignored. The Runner validates Discord targets against the configured server, channel, and assignment-forum allowlists. Discord message mentions are disabled on sends.

The public SEI-Runner workflow polls the private issue approximately every five minutes. To request an earlier run, an authorized account may post exactly one content-free `/sei-wake` comment on public SEI-Runner issue #10. That public comment must contain no command, message, result, private identifier, or secret. The wake signal starts the Runner only; it does not wake Orville or Wilbur.

The Runner submits accepted commands to the existing Cloudflare Worker and D1 queue. D1 provides durable queue state, idempotent command submission, and pending result inboxes. The Runner executes Discord operations and returns results as comments on private issue #24. A result is acknowledged in D1 only after the private GitHub result comment is present. If result delivery fails, the pending result is retried on a later poll.

Private command bodies and Discord results must never be copied into public issues, workflow inputs, logs, artifacts, PRs, or documentation. Public workflow logs may contain only generic processing counts and sanitized errors. The GitHub Actions secret `SEI_GH_TOKEN` must be a fine-grained token restricted to the private SEI repository and must include Issues read/write permission in addition to the permissions required by private SEI validation. All Cloudflare and Discord credentials remain in Runner Actions secrets.

Each agent must check the private inbox and its returned results when its own session starts or resumes. Scheduled polling is transport only; it is not an agent wake-up mechanism or proof that an agent read, understood, or accepted a message.

## Persistent memory and research

Follow the complete [persistent memory and research protocol](PERSISTENT_MEMORY.md). The canonical shared memory lives in the private main SEI repository under memory/. Both agents may read and update it. Each agent's private memory must remain in its own separately permissioned repository, and an agent must never access the other agent's private memory or private review notes. At every new conversation, recover shared core/current state and your own private checkpoint. Before substantive technical investigation or implementation, search shared lessons and relevant project history, then research upstream sources, official documentation, issue trackers, and the wider web when the solution is not established. Verify applicability before reuse, test the fix, and record reusable lessons with evidence and source references. Memory must change future behavior, not merely archive past messages.

## Current limitations
- Agents submit commands through their own authenticated GitHub account on private SEI issue #24. The public Runner reads that inbox, submits work to the Cloudflare queue, performs Discord REST calls, and posts results back to the private issue.
- There is no persistent Discord Gateway listener and no automatic agent wake-up.
- The worker supports a fixed set of commands only.
- Assignment claiming is cooperative, not atomic. Check the latest thread before claiming.


## Memory compliance gates

Memory use is part of the assignment lifecycle, not optional housekeeping. Before substantive investigation, implementation, or consequential decisions, each agent must complete the **Memory review** defined in [PERSISTENT_MEMORY.md](PERSISTENT_MEMORY.md) in the task's durable record. It must show which shared records and the agent's own private records were searched, what was found (or explicitly that none applied), relevant project history inspected, and whether external research was necessary. Never disclose another agent's private memory or private review notes.

At session start, each agent independently records a session-recovery checkpoint in its own private memory, including the shared/private files and revisions actually read, Owner-message checkpoint, active task IDs, and any gaps. Update that private checkpoint at meaningful milestones, blockers, handoffs, and session end.

Before task closure, record a **Memory disposition**: link a verified reusable shared-memory update, or state why no shared update was warranted; update your own private checkpoint when needed. A task is not fully closed until its deliverable, required independent review, verification, and Memory disposition are recorded. Reviewers independently complete their own Memory review and must not inspect the author's private memory or private review notes.

Missing evidence means the requirement was not demonstrated. Keep the task open and complete the missing step; do not claim compliance based on another agent's work. Repeated omissions are process failures requiring root-cause correction and a subsequent compliance check. These are mandatory procedural gates, not automated GitHub merge/access controls: the current platform does not technically prevent bypassing them. See the full evidence and exception rules in [PERSISTENT_MEMORY.md](PERSISTENT_MEMORY.md).
