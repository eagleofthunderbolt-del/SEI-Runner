# Private SEI validation on the public Runner

## Purpose

The main SEI repository remains private. This workflow runs its pull-request validation from the already-public `eagleofthunderbolt-del/SEI-Runner` repository, so ordinary GitHub-hosted runner usage is charged to the public Runner workflow rather than to private SEI Actions usage.

The workflow polls open SEI pull requests every 15 minutes and can also be started manually. It validates each exact head commit and publishes a commit status named `sei-runner/ci` back to the private SEI repository. Commits without pytest files are clearly marked as skipped rather than described as test passes.

## One-time connection

Add one fine-grained personal access token as an Actions secret in **SEI-Runner**:

- Secret name: `SEI_GH_TOKEN`
- Resource owner: `eagleofthunderbolt-del`
- Repository access: only `SEI`
- Repository permissions:
  - Contents: Read-only
  - Pull requests: Read-only
  - Commit statuses: Read and write

Do not use a classic token with broad account access. Do not put the token in a file, workflow, issue, Discord message, or chat. The secret belongs only in the Runner repository's Actions secrets.

Settings link: https://github.com/eagleofthunderbolt-del/SEI-Runner/settings/secrets/actions/new

## Security boundaries

- SEI source is downloaded only for the exact pull-request head SHA.
- Private source is never committed to SEI-Runner, uploaded as an artifact, or printed in public logs.
- The token is used only in the source-download and status-publication steps. It is not passed into the test container.
- Tests run in a disposable Docker container with no network access, a read-only source mount, no secrets, and a temporary writable directory.
- Test output and private pull-request identifiers/commit SHAs are withheld from public logs and workflow outputs.
- Only a pass/fail commit status is written back to the private SEI commit. Commits with no pytest files receive an explicit successful status stating that test execution was skipped.
- Changes to this public workflow require explicit Owner authorization and a security check before they are merged and run with the repository secret.

The current SEI test suite uses pytest and declares no additional runtime dependencies. The isolated image installs pytest only. The workflow runs the repository's pytest suite; it does not run the separate Git-dependent memory fixture script because source archives do not include Git metadata. If the project adds dependencies or requires external services, update this workflow deliberately rather than giving private test code unrestricted access to credentials or network access.

## Scheduling and reruns

The workflow checks open pull requests every 15 minutes. A push to the Runner's default branch also triggers an immediate poll, which is useful after a private SEI implementation update. A commit already checked recently is not needlessly re-run. Failed or pending checks are retried after 30 minutes. Use the workflow's manual **force** input to rerun immediately.

A GitHub-hosted runner or account-level Actions restriction can still prevent the public workflow from starting. Public-repository standard runner usage avoids private-repository compute charges, but it cannot override an account-wide suspension, disabled Actions, or GitHub service failure.

## Status

Each private SEI head commit receives the `sei-runner/ci` status. This is separate from the public Runner's own workflow checks. A successful status means the configured pytest suite ran successfully for that exact SHA. It does not imply that a separate memory-fixture script was run. It does not replace independent engineering review or product/Owner acceptance.
