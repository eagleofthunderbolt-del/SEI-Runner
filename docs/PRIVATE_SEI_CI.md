# Private SEI validation on the public Runner

## Purpose

The main SEI repository remains private. This workflow runs its pull-request validation from the already-public `eagleofthunderbolt-del/SEI-Runner` repository, so ordinary GitHub-hosted runner usage is charged to the public Runner workflow rather than to private SEI Actions usage.

The workflow polls open SEI pull requests every 15 minutes and can also be started manually. For each pull request, it validates GitHub's current synthetic merge snapshot (the PR head combined with its current base), not the head commit in isolation. It publishes the resulting `sei-runner/ci` status on the private PR head commit. The validation marker in the status description identifies the merge snapshot that was tested, so a changed base causes a fresh validation. Commits without pytest files are clearly marked as skipped rather than described as test passes.

## One-time connection

Add one fine-grained personal access token as an Actions secret in **SEI-Runner**:

- Secret name: `SEI_GH_TOKEN`
- Resource owner: `eagleofthunderbolt-del`
- Repository access: only `SEI`
- Repository permissions:
  - Contents: Read-only
  - Pull requests: Read-only
  - Commit statuses: Read and write
- Issues: Read and write (required by the private Discord inbox bridge)

Do not use a classic token with broad account access. Do not put the token in a file, workflow, issue, Discord message, or chat. The secret belongs only in the Runner repository's Actions secrets.

Settings link: https://github.com/eagleofthunderbolt-del/SEI-Runner/settings/secrets/actions/new

## Security boundaries

- The private source archive is downloaded only for the exact GitHub-generated merge snapshot associated with an open PR.
- Private source is never committed to SEI-Runner, uploaded as an artifact, or printed in public logs.
- The token is used for private repository reads, commit-status publication, and reading/writing comments on private issue #24 for the Discord bridge. It is not passed into the test container or forwarded to the archive-download host.
- Tests run in a disposable Docker container with no network access, a read-only source mount, no secrets, dropped Linux capabilities, no-new-privileges, resource limits, and a temporary writable directory.
- Test output, private pull-request identifiers, and private commit SHAs are withheld from public logs and workflow outputs.
- Validation results are written to commit statuses in the private SEI repository. Failure statuses may include limited test names or sanitized error summaries for private debugging; raw test output remains on the ephemeral runner and is not published as a public artifact or log.
- Commits with no pytest files receive an explicit successful status stating that test execution was skipped.
- Changes to this public workflow require explicit Owner authorization and a security check before they are merged and run with the repository secret.

The isolated image installs pytest only. The workflow runs the repository's pytest suite; it does not run the separate Git-dependent memory fixture script because source archives do not include Git metadata. If the project adds dependencies or requires external services, update this workflow deliberately rather than giving private test code unrestricted access to credentials or network access.

## Scheduling and reruns

The workflow checks open pull requests every 15 minutes. A push to the Runner's default branch also triggers an immediate poll, which is useful after a private SEI implementation update. A commit already checked recently is not needlessly re-run. Failed or pending checks are retried after 30 minutes. Use the workflow's manual **force** input to rerun immediately.

A GitHub-hosted runner or account-level Actions restriction can still prevent the public workflow from starting. Public-repository standard runner usage avoids private-repository compute charges, but it cannot override an account-wide suspension, disabled Actions, or GitHub service failure.

## Verified operation

On 2026-12-27, public Runner workflow run [52117563720](https://github.com/eagleofthunderbolt-del/SEI-Runner/actions/runs/52117563720) completed successfully after the Runner main-branch update. It accessed the private SEI pull-request set, ran the isolated validation workflow, and published statuses to the corresponding private commits. The exact commit statuses and tested merge-snapshot markers remain the authoritative evidence for each PR.

A successful status means the configured pytest suite ran successfully for the marked merge snapshot. It does not imply that a separate memory-fixture script was run. It does not replace independent engineering review or product/Owner acceptance.
