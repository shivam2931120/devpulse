#!/usr/bin/env bash
set -euo pipefail
# Normal releases are automatic: push main, wait for checks, then Render deploys.
# Use this operator command only to redeploy an already checked commit.
: "${GITHUB_SHA:?Set GITHUB_SHA to the full checked main commit SHA}"
repo=shivam2931120/devpulse
service=srv-dchaomuk1f9s739qh1og
checks=$(gh api "repos/${repo}/commits/${GITHUB_SHA}/check-runs" --jq '[.check_runs[] | select(.name == "check")] | length')
[[ "$checks" -gt 0 ]]
result=$(gh api "repos/${repo}/commits/${GITHUB_SHA}/check-runs" --jq '[.check_runs[] | select(.name == "check")][0].conclusion')
[[ "$result" == success ]]
render deploys create "$service" --commit "$GITHUB_SHA" --confirm
