> Historical GCP plan. Render is the approved active deployment as of 18 December 2026. See ../operations.md.

# Operations

## Environments

| Variable | Use |
| --- | --- |
| `DEVPULSE_ENV` | Local enables loopback development. The default is production. |
| `DEVPULSE_DEMO` | Set to 1 only locally. Enables password route, seed, fixture sync and fixture visibility. |
| `DJANGO_SECRET_KEY` | Session and other signing. Use a unique stable value per environment. |
| `PGDATABASE`, `PGUSER`, `PGPASSWORD` | Database and account, defaulting to `devpulse` except for password, which is required. |
| `PGHOST`, `PGPORT` | Local defaults are 127.0.0.1 and 55432. Cloud uses `/cloudsql/PROJECT:REGION:INSTANCE` and 5432. |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_ORIGINS` | Comma-separated hosts and HTTPS origins for the Cloud Run endpoint. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Both required to expose Google login. Use a separate OAuth app for any local OAuth experiments. |
| `DEVPULSE_DEMO_PASSWORD` | Shared fictional password chosen locally, at least 12 characters. |
| `GITHUB_SOURCE_TOKEN` | Optional provider token for authorized higher GitHub quota. Default live public requests use no token. |

Start with the README for a clean offline rehearsal. Seed twice and run `sync_data --offline` twice. Check all five demo accounts. Compare two members' Saved views, try a manager subscription update, and visit the cross-organisation team URL as Lee. Use the controlled timeout test in `hub.tests.test_ingestion.SyncTests.test_partial_failure_keeps_data_and_stale_filter` to reproduce failure without a provider outage. Run the same tests from a checkout with a fresh PostgreSQL database.

In `python manage.py shell` use `RawSnapshot.objects.values("id", "provider", "status", "rejected")[:5]` after importing `RawSnapshot` and `Item` from `hub.models`. Compare that metadata with `Item.objects.values("source_id", "provider", "external_id", "title")[:5]`. Use `python manage.py sync_data --replay SNAPSHOT_ID` to reprocess a retained row. Older snapshots cannot overwrite a newer item representation. Replay changes processing metadata while retaining payload and fetch provenance. For live runs use a separate database, set demo to 0 and provision allowed accounts and topics first. Subscribe a team before running `sync_data`. Use `sync_data --smoke` to check public endpoints without inserting rows.

## Cloud setup after authorization

1. Sign into Google Cloud with your own account and verify the chosen project's billing link in **Billing → Account management**. In **Billing → Budgets & alerts**, create an alert scoped to the project using the approved amount and thresholds at 50%, 90% and 100%. Verify recipients. Alert notifications do not cap spending.
2. Enable Cloud Run, Cloud SQL Admin, Artifact Registry, Secret Manager, IAM, IAM Credentials and Security Token Service APIs. Select Iowa (`us-central1`). Create a zonal PostgreSQL 17 Enterprise instance with automated backups, 10 GiB SSD and no authorized client networks. Use the Cloud Run integration socket. Create database and login `devpulse`, separate from the default postgres account. Start with the shared micro SKU for this limited assessment, if available for the configuration. Enable deletion protection. Create a same-region Docker Artifact Registry repository.
3. Obtain the project number and compute the host `devpulse-PROJECT_NUMBER.us-central1.run.app`. In Google Auth Platform create an external web OAuth app and register `https://HOST/accounts/google/login/callback/` exactly. Add approved identities as test users when using testing mode. Publish the OAuth app if needed for assessor access under your project policy. Before enabling public invocation, add a Logs Router exclusion on the default sink for `resource.type="cloud_run_revision" AND httpRequest.requestUrl=~"/accounts/google/login/callback/"` to avoid retaining the OAuth callback query. Restrict logging access and inspect a test callback with no identity details in screenshots. [Cloud Run URL format](https://docs.cloud.google.com/run/docs/triggering/https-request) · [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect)
4. Store the signing key, database password, OAuth ID and OAuth secret as `devpulse-django-key`, `devpulse-db-password`, `devpulse-google-id` and `devpulse-google-secret` in Secret Manager. Create a dedicated runtime service account with Cloud SQL Client and Secret Accessor on those four secrets only.
5. Use a dedicated project and separate release and refresh service accounts. Grant release Cloud Run Admin within the dedicated project for initial resource creation and the public-invocation toggle, Artifact Registry Writer on the selected repository and Service Account User on the runtime account. Grant refresh Cloud Run Invoker on `devpulse-sync` once it exists and read-only execution status permissions needed by `--wait` (Cloud Run Viewer in the dedicated project). Give neither CI identity direct Secret Manager access. Enable only GitHub's production and ingestion environments from main.
6. Create GitHub OIDC Workload Identity Federation providers in **separate pools** for release and refresh. Use issuer `https://token.actions.githubusercontent.com`, map `google.subject=assertion.sub` and `attribute.repository_id=assertion.repository_id`. For release set the attribute condition to `assertion.repository_id == 'REPO_NUMERIC_ID' && assertion.ref == 'refs/heads/main' && assertion.sub == 'repo:OWNER/REPO:environment:production'`. For refresh use `environment:ingestion`. On each target service account grant Workload Identity User only to `principalSet://iam.googleapis.com/projects/PROJECT_NUMBER/locations/global/workloadIdentityPools/POOL/attribute.repository_id/REPO_NUMERIC_ID` for its own pool. Protect main and review workflow changes. [Google GitHub authentication configuration](https://github.com/google-github-actions/auth)
7. Set GitHub repository variables `GCP_PROJECT`, `GCP_REGION`, `GCP_REGISTRY`, `GCP_SQL_INSTANCE` (full connection name), `GCP_RUNTIME_SA`, `GCP_SERVICE_HOST`, `GCP_RELEASE_PROVIDER`, `GCP_RELEASE_SA`, `GCP_REFRESH_PROVIDER`, `GCP_REFRESH_SA`, `DJANGO_KEY_VERSION`, `DB_PASSWORD_VERSION` and `GOOGLE_SECRET_VERSION`. Provider values are full `projects/NUMBER/locations/global/workloadIdentityPools/POOL/providers/PROVIDER` names. Service account values are account emails. Version variables contain numeric Secret Manager versions. The OAuth client ID is pinned to version 1. Enable `CLOUD_RELEASE_ENABLED=true` only after authorized setup.
8. Push an authorized main commit. Confirm the checks and audit run. The release builds and pushes once, resolves the digest, migrates through a job, sets the sync job and deploys the web service using that digest. Cloud Run checks the Gunicorn port at startup. The workflow then checks database health and the login UI over HTTPS using the configured hostname and requires HTTP 404 on the local demo login route. Confirm the Cloud Run URL and the image digest on both resources. The Google OAuth callback must still be exercised with real identities.
9. Approve actual assessors only with authorization. To run initial provisioning, an operator with job override permission can use the already migrated job with argument overrides. Repeat for each approved identity and use the administration UI to configure subscriptions. Example placeholders follow.

```bash
gcloud run jobs execute devpulse-migrate --region us-central1 --wait \
  --args manage.py,provision,ADMIN_GOOGLE_ADDRESS,admin
gcloud run jobs execute devpulse-migrate --region us-central1 --wait \
  --args manage.py,provision,MANAGER_GOOGLE_ADDRESS,manager,--organisation,Atlas,--team,Platform
gcloud run jobs execute devpulse-migrate --region us-central1 --wait \
  --args manage.py,provision,MEMBER_GOOGLE_ADDRESS,member,--organisation,Atlas,--team,Platform
gcloud run jobs execute devpulse-sync --region us-central1 --wait
```

Use a private operator terminal and treat Cloud Audit Logs as sensitive when provisioning. In a clean browser, verify approved Admin, Manager and Member access, denied unknown users and absence of the demo route. Check all three sources, save and remove as Member, update a topic as Manager. Verify **Actions → Refresh data → Run workflow**, then check the next automatically scheduled run at minute 17 every fourth hour UTC. GitHub schedules can be delayed or disabled after public repository inactivity. The hosted scheduler and all external cloud checks remain pending.

## Monitoring and recovery

In **Cloud Run → Jobs → devpulse-sync → Executions**, open the unsuccessful execution and inspect provider statuses. In Logs Explorer filter by `resource.type="cloud_run_job" AND resource.labels.job_name="devpulse-sync"`. Compare the run ID, duration, accepted/rejected counts and error label with SourceState. Monitor service 5xx, request latency, job failures, database connections, disk and billing daily during assessment. Alerts should notify the owner on sustained 5xx, ingestion failure, low storage and budget threshold. For throttle or backoff allow the provider's advertised wait before manual retry. The command stores the next allowed time in SourceState, skips requests to that provider until it expires, and continues the other providers. It does not automatically retry. Replays operate on snapshot IDs. Release and refresh workflows share a concurrency group. If commands overlap outside GitHub Actions, duplicate requests can occur. PostgreSQL row locks and timestamp comparisons preserve the latest item and source status during writes.

If a new release fails, cancel pending releases, find the last healthy revision and restore its traffic. Restore the matching sync image only after verifying schema compatibility.

```bash
gcloud run revisions list --service devpulse --region us-central1
gcloud run services update-traffic devpulse --region us-central1 --to-revisions OLD_REVISION=100
gcloud run jobs update devpulse-sync --region us-central1 --image OLD_IMMUTABLE_IMAGE
```

Use compatible additive migrations while an old revision can still serve. For an incompatible recovery, pause releases and refresh, restore a chosen backup to a separate Cloud SQL instance from **Cloud SQL → Backups → Restore**, confirm migration state, team counts and identity bindings with restricted access, then repoint service and jobs using the release configuration after approval. Retain the original instance until recovery is validated. A restore can lose changes since the chosen backup.

Keep snapshots for the 14-day assessment and measure storage. Afterward, agree on a retention window, archive or delete old unreferenced snapshots in controlled batches and keep every snapshot referenced by an item. PostgreSQL protects current references. Keep automated backups, one known-good image, monitored assessor access and billing through the full availability period. After the 14 days and approval, disable refresh/release, export any authorized data, revoke assessor approvals, and delete the service, jobs, SQL instance, registry and app secrets once recovery needs are resolved.

## Load and cost

Assumptions are 3,000 registered, 300 daily active, 30 simultaneous requests at peak and 10 dashboard views per active user daily. Dashboard traffic is `300 × 10 × 30 = 90,000/month` plus sign-ins, static asset misses and other requests. With three topics, three providers and six syncs a day, the ceiling is `3 × 3 × 6 × 30 = 1,620` scheduled provider requests, excluding retries and smoke checks. Each feed query returns up to 10 rows per page and totals use distinct IDs. The authenticated member dashboard typically performs session and user lookups, profile/team, topics, two aggregates, freshness, page count, page content and saved ownership lookups. Django's query capture measured 10 database queries on one authenticated Platform dashboard request using the local seed. With two workers and four threads each, four Cloud Run instances cap simultaneous request database connections around 32, plus jobs and operator sessions. Check PostgreSQL's `SHOW max_connections` before raising either cap and keep capacity for old revisions during rollout.

A local loopback HTTP measurement used the Django development server, PostgreSQL 17 in Docker and an authenticated Platform member on Linux with Python 3.14. The seeded catalog held 8 normalized items and Platform could see 5. After five warmup requests, 50 sequential requests measured 129.33 ms median and 153.30 ms nearest-rank p95. This excludes browser rendering and external network latency. A possible improvement is to calculate total and seven-day counts in one grouped query using conditional aggregation.

Estimates use Iowa, USD, published rates checked on 15 December 2026, and a month of 730 database hours. Credits, taxes, and existing spend are excluded.

| Item | Estimate |
| --- | --- |
| Cloud SQL db-f1-micro, including idle | `730 × $0.0105 = $7.67`. Shared CPU lacks the Cloud SQL SLA. |
| Cloud SQL SSD and backup | `10 × $0.17 + 5 × $0.08 = $2.10`. Estimate 5 GiB of retained backup storage. |
| Run service | Assume 110,000 requests including secondary requests, 0.25 seconds each at 1 vCPU and 0.5 GiB. Gross `27,500 × ($0.000024 + 0.5 × $0.0000025) + 0.11 × $0.40 = $0.74`. Zero minimum instances. |
| Run jobs | 180 jobs at the 60-second minimum or less, billed as 10,800 seconds at 1 vCPU and 0.5 GiB. Gross `10,800 × ($0.000018 + 0.5 × $0.000002) = $0.21`, plus releases. |
| Internet transfer | Assume 3 GiB output. At the North America reference tier, `2 × $0.12 = $0.24` after eligible free transfer. Check the India destination rate for assessors and compare to actual egress. |
| Logs and image retention | Estimate 1 GiB logs under the 50 GiB project allowance, and 1 GiB registry with `(1 − 0.5) × $0.10 = $0.05`. |
| Secrets and scheduling | Four active secret versions and fewer than 10,000 accesses assumed inside free quotas. GitHub-hosted standard Linux jobs on a public repo are assumed included. |

Budget estimate is approximately **$10.06/month** with available Cloud Run free allocations and the North America transfer reference, or **$11.01 plus changes in transfer and free allowances** with gross compute. Add slack for backup growth and assessor location. Raw response storage can be materially larger than normalized links. Recheck rates and the actual destination mix before provisioning. [Cloud SQL](https://cloud.google.com/sql/pricing) · [Cloud Run](https://cloud.google.com/run/pricing) · [Network](https://cloud.google.com/vpc/network-pricing) · [Logging](https://cloud.google.com/products/observability/pricing) · [Artifact Registry](https://cloud.google.com/artifact-registry/pricing) · [Secret Manager](https://cloud.google.com/secret-manager/pricing) · [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## Provider coverage and attribution

GitHub lists the most recently created repository issues and may include pull requests, which the parser discards. Stack Exchange lists newly created questions by tag. DEV returns published articles for the tag in API order. The first page has at most 30 vendor records per request. This window is bounded by item count and provider order. The dashboard's seven days applies to items present in the catalog. Source link, provider, author and returned license metadata are shown. The app republishes link metadata and excludes bodies from the UI. Use the linked provider for full content and applicable terms. [GitHub issues](https://docs.github.com/en/rest/issues/issues#list-repository-issues) · [GitHub rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) · [Stack questions](https://api.stackexchange.com/docs/questions) · [Stack throttles](https://api.stackexchange.com/docs/throttle) · [Stack attribution](https://stackoverflow.com/help/licensing) · [Forem API](https://developers.forem.com/api/v1)
