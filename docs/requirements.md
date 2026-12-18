# Requirement map

| Requirement | Evidence in this repository | State |
| --- | --- | --- |
| PostgreSQL, clean startup, migrations, fixtures | Compose, README, seed and offline sync commands | Locally verified |
| Three live providers, raw storage, normalized catalog, idempotency, replay | Collectors, processing, sync command and ingestion tests | Verified on PostgreSQL with fixtures and live Python data |
| Organisation, team and user scoping with Admin, Manager and Member | Models, shared scope, admin, views and direct-request tests | Locally verified |
| Integrated Google login with controlled provisioning | OAuth routes, adapter, provisioning and identity tests | Live email scope verified; hosted active Admin has a bound Google identity. Manager/Member identities pending |
| Dashboard, filters, bookmarks, stale data and accessibility | Templates, tests and browser checks | Locally verified |
| SQL, latency, scale, cost and weakness evaluation | Team summary, evaluation and operations | Locally measured or estimated as labeled |
| Automated checks, deploy, refresh, managed cloud, logs | GitHub workflows, Dockerfile, release script and operations | GitHub CI passed; Render automatically deployed checked commit; hosted refresh verified with GitHub throttle reported. Scheduled executions observed; latest refresh failed while health passed |
| Public repository, deploy URL and assessor accounts | Submission checklist | Public repository and Render URL available; Manager/Member approvals pending |
| Reflection, video and submission | One-page draft, timed demo script and email draft | Needs Shivam's personal learning detail, video recording and sending |
| Private interview preparation | Sibling study guide and verified source inventory | Delivered separately |
| Optional infrastructure as code | Deployment runbook and shell script | Terraform deferred |

## Implementation size

The project uses one Django app, two GitHub workflows and six pinned runtime dependencies. Its five user-facing features use Django views, forms, templates and admin. There is one small custom stylesheet. The health endpoint and management commands support operations.

| Category | Lines |
| --- | ---: |
| Application code, settings and templates | 1,205 |
| Tests | 319 |
| Deployment and configuration | 212 |
| Generated Django files and migrations | 198 |

These are physical source lines, including blank lines and comments. The handwritten total is 1,736. The prompt's 850–1,350 line range is a guideline. The total includes the PostgreSQL tests, explicit ingestion failure handling, OAuth approval and the deploy and refresh workflows. Prose and vendored Bootstrap are excluded.

Current hosted evidence and limitations: [Render status](render-status.md).

Render hosting approval was reported by Shivam on 18 December 2026. The approved hosting platform is Render; GCP-specific service requirements in the former runbook are historical. Other assignment requirements remain unchanged unless separately approved.
