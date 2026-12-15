# Requirement map

| Requirement | Evidence in this repository | State |
| --- | --- | --- |
| PostgreSQL, clean startup, migrations, fixtures | Compose, README, seed and offline sync commands | Locally verified |
| Three live providers, raw storage, normalized catalog, idempotency, replay | Collectors, processing, sync command and ingestion tests | Verified on PostgreSQL with fixtures and live Python data |
| Organisation, team and user scoping with Admin, Manager and Member | Models, shared scope, admin, views and direct-request tests | Locally verified |
| Integrated Google login with controlled provisioning | OAuth routes, adapter, provisioning and identity tests | Local redirect, approval and guards verified. Live Google sign-in pending |
| Dashboard, filters, bookmarks, stale data and accessibility | Templates, tests and browser checks | Locally verified |
| SQL, latency, scale, cost and weakness evaluation | Team summary, evaluation and operations | Locally measured or estimated as labeled |
| Automated checks, deploy, refresh, managed cloud, logs | GitHub workflows, Dockerfile, release script and operations | Local image and workflow syntax verified. Hosted runs, logs and 14-day availability pending |
| Public repository, deploy URL and assessor accounts | Submission checklist | Needs owner authorization and cloud setup |
| Reflection, video and submission | One-page draft, timed demo script and email draft | Needs Shivam's personal learning detail, video recording and sending |
| Private interview preparation | Sibling study guide and verified source inventory | Delivered separately |
| Optional infrastructure as code | Deployment runbook and shell script | Terraform deferred |
