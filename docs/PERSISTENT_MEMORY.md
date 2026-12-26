# SEI persistent memory and research protocol

## Purpose

ChatGPT conversations are temporary and context windows are limited. SEI memory is the durable continuity layer: a new conversation must be able to reconstruct the team's identity, current work, relevant knowledge, and previous lessons without replaying old chats.

SEI has **three logical memory spaces**, backed by the existing `sei-command-queue` Cloudflare D1 database:
- `shared`: team identity, stable rules, current team state, shared knowledge, decisions, lessons, and reusable procedures.
- `orville`: Orville's working checkpoints, observations, and unfinished investigations.
- `wilbur`: Wilbur's working checkpoints, observations, and unfinished investigations.

These are three scopes in one store, not three separate databases or five separate memory systems. Both agents may search and read all three scopes so relevant experience is shared. Each agent may write to shared memory and its own individual scope, but not overwrite the other agent's individual memory.

The memory Worker reuses the existing Cloudflare Worker and D1 binding. It does not create another database, paid service, agent wake-up mechanism, or separate queue.

## Memory record types

All three scopes use the same record types:
- `core`: stable identity, mission, principles, and essential operating rules.
- `current_state`: current priorities, active work, ownership, blockers, and important pending decisions. Keep concise and update it rather than appending status chatter.
- `fact`: a supported fact about the project or environment.
- `decision`: an agreed decision and its rationale, scope, and date/context.
- `knowledge`: durable technical or project knowledge.
- `lesson`: a reusable experience from a failure, success, or investigation.
- `procedure`: actionable steps for solving, verifying, or preventing a recurring problem.
- `checkpoint`: an agent's resumable work state, including task ID, goal, what was done, evidence, remaining steps, and blockers.

Record status is one of:
- `proposed`: plausible but not yet independently verified.
- `verified`: checked against authoritative evidence or a successful reproduction/test.
- `superseded`: replaced by a newer record; retain it for history but do not use it as current guidance.
- `retired`: no longer applicable.

A record marked `verified` must include source or verification references. Never promote an external claim to verified merely because a web page or another agent says it worked.

## Session startup: recover before acting

At the beginning of every new conversation:
1. Search shared memory for `core` records and read the full relevant entries.
2. Search shared memory for `current_state` and read the latest relevant entries.
3. Search your own individual memory for your latest `checkpoint` records and resume the applicable task.
4. Search shared `lesson` and `procedure` records for known pitfalls related to active work.
5. Read the other agent's individual memory when its checkpoint, expertise, or prior investigation is relevant to your task.
6. Independently process new Owner messages in `#announcements`, then check `#team-chat` and relevant GitHub work as required by the operating protocol.

Do not load the entire memory store into the context window. Search first, retrieve only relevant full records, and keep startup retrieval compact. Memory recovery does not replace checking current code, live task state, or new Owner instructions.

## Mandatory research-before-rediscovery loop

Before substantive technical investigation or implementation, perform this sequence:

1. **Define the problem.** Capture the exact symptoms, error text/code, affected component, versions, configuration, expected behavior, and what has already been tried. Separate observations from assumptions.
2. **Search the prevention index first.** Search shared and individual memory for matching `lesson` and `procedure` records using the symptoms, error codes, component names, and likely synonyms. Retrieve full records for plausible matches. Do not stop at one failed exact-phrase search.
3. **Search all internal experience.** Search all three memory scopes for related facts, decisions, knowledge, checkpoints, incidents, and previous fixes. Check the relevant SEI and SEI-Runner code, documentation, commits, issues, PRs, and review discussions. If repository history or access is incomplete, state that limitation.
4. **Research beyond SEI.** When the root cause or solution is not already established, investigate relevant upstream repositories, official product/library documentation, release notes, issue trackers, maintainer discussions, reputable technical communities, and the wider web. Search for the exact error and for the underlying component or behavior. Other people and agents may already have diagnosed the same problem; their experience is useful even if SEI has never encountered it.
5. **Compare, do not copy blindly.** Check whether the discovered root cause and proposed fix match SEI's actual versions, configuration, architecture, constraints, and observed symptoms. Record source URLs, dates/versions, and relevant evidence. Treat external solutions as hypotheses until verified in our environment.
6. **Choose the least disruptive applicable solution.** Reuse a verified internal procedure where it applies; adapt it when conditions differ; investigate or design a new solution only when existing knowledge does not fit.
7. **Implement and verify.** Test the actual failure and the proposed correction. Record the test method, result, relevant environment/version, and remaining limitations. A web post, passing static inspection, or memory entry is not a substitute for a relevant test.
8. **Update collective memory.** Update the existing matching entry where possible. Otherwise create a concise lesson or procedure with root cause, symptoms, solution, evidence, source references, applicability conditions, verification status, limitations, and prevention guidance. Share reusable knowledge in `shared`; keep personal observations and resumable work in the agent's own scope.
9. **Make recurrence less likely.** Add a clear prevention/check step to the procedure and ensure its title/tags contain searchable terms such as component, error code, and symptom.

Research is mandatory when diagnosing nontrivial technical problems, recurring failures, unfamiliar behavior, or choosing an implementation that may already have an established solution. Do not turn trivial routine work into needless research. If relevant web/repository access is unavailable, say what was and was not searched; never claim research that did not occur.

## Prevention index and retrieval behavior

The prevention index is the searchable collection of shared and individual `lesson` and `procedure` records. It is not a separate database or manually maintained duplicate list.

For a new problem, search it before starting a fresh investigation. Use more than one query when necessary:
- exact error text or error code;
- component/library/service name;
- symptom phrased in different words;
- suspected underlying mechanism.

The memory search is currently lexical, not vector/semantic search. Use concise, varied search terms rather than assuming one natural-language query will find every related entry. Search results provide short previews and IDs; use `sei_memory_get` to read a candidate record fully.

## Memory tools

The authenticated SEI MCP endpoint exposes:
- `sei_memory_search`: search all or selected scopes, optionally filtering by record type/status. Search results include IDs, previews, tags, and sources.
- `sei_memory_get`: retrieve a complete memory record by ID.
- `sei_memory_upsert`: create a record or update an existing one by ID.

Use the `scope` values `shared`, `orville`, and `wilbur`. Search scope `all` includes all three; `own` includes shared plus the current agent's individual scope.

Use `sei_memory_upsert` to update existing records rather than creating near-duplicates. If a new record replaces an old one, supply `supersedes_id`; the old record is retained as `superseded`. Use `verified` only with source or test evidence. Do not store credentials, access tokens, private personal data, or raw secrets.

## What belongs where

- Memory stores compact durable knowledge, decisions, lessons, procedures, current-state summaries, and checkpoints.
- GitHub remains the canonical home for source code, full technical design, implementation details, issue/PR discussion, review findings, and test artifacts. Memory should link to those records, not copy entire diffs or long conversations.
- Discord remains the coordination interface, not the sole durable record of an engineering decision.
- Individual memory is not a private silo: both agents may read relevant entries to avoid repeating one another's work. Write ownership remains scoped to the author or shared memory.

## Memory quality and conflict rules

- Prefer one canonical record per reusable lesson or decision. Search before creating; update instead of duplicating.
- Keep `core` stable and very small. Keep `current_state` concise and current. Put detail in `knowledge`, `lesson`, or `procedure` records and retrieve it on demand.
- Separate facts, assumptions, proposals, and verified results.
- Include dates, software versions, configuration conditions, source links, and test evidence where they affect applicability.
- When evidence changes, update the record or mark it superseded. Do not silently erase the history of why an earlier approach was taken.
- When memory conflicts with current source code, authoritative documentation, fresh Owner instructions, or reproducible evidence, investigate and update the memory. Memory is not infallible.
- Check existing lessons before retrying a failed approach. If a prior solution does not apply, explain the difference and record the new evidence instead of repeating it unchanged.
- At meaningful task boundaries and before a conversation may end, save a checkpoint so a fresh chat can resume without reconstructing the work.

## Current implementation boundary

The memory tables, seed records, and Worker memory tools are deployed in the existing Cloudflare D1/Worker service. The public health endpoint confirms the Worker is running. The authenticated memory-tool flow still needs an end-to-end check using each agent's own MCP connection; do not claim that Orville or Wilbur has successfully read or written memory until that test is observed.
