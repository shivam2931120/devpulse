# Render operations

Render is the approved hosting platform, as reported by Shivam on 18 December 2026. The owner retains the approval message. The prior GCP plan is archived in `docs/archive/` and is not part of the active deployment.

## Architecture and release

A Render Free Docker web service runs Django/Gunicorn and WhiteNoise. The existing Render Free Postgres instance stores profiles, memberships, bookmarks, raw snapshots and normalized items. Both are in Singapore. Google Auth Platform supplies OAuth credentials only; Google does not host this application or database.

Application: https://devpulse-shivam2931120.onrender.com/
Repository: https://github.com/shivam2931120/devpulse
Service ID: srv-dchaomuk1f9s739qh1og
Database ID: dpg-dchahcgm7kps73c4rdog-a

Push main; GitHub runs PostgreSQL tests, migration consistency checks and a dependency audit. Render's `checksPass` trigger builds and deploys the checked commit. Docker collects static assets during build. The current application schema is already migrated. For future schema changes, perform a reviewed migration against the existing database before shipping code that requires it; do not assume Render Free provides a predeploy job or shell. Use additive migrations and retain schema compatibility for rollback.

For an explicit redeploy of a checked commit, authenticate gh and Render CLI, set GITHUB_SHA and run `bash scripts/release.sh`. The script verifies the check result first. Routine pushes use Render's automatic deployment integration.

## Environment variables

Set these in Render → devpulse-shivam2931120 → Environment. Keep values out of Git.

| Variable | Value or source |
| --- | --- |
| DEVPULSE_ENV | production |
| DEVPULSE_DEMO | 0 (or unset) |
| DJANGO_SECRET_KEY | Unique stable generated signing secret |
| PGHOST | Database internal hostname from Render Connections |
| PGPORT | 5432 |
| PGDATABASE / PGUSER / PGPASSWORD | Existing database's connection details |
| DJANGO_ALLOWED_HOSTS | devpulse-shivam2931120.onrender.com |
| DJANGO_CSRF_ORIGINS | https://devpulse-shivam2931120.onrender.com |
| GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET | Google Auth Platform → Clients → DevPulse web client |
| DEVPULSE_REFRESH_TOKEN | Long random token; same value in GitHub repository secret |
| GITHUB_SOURCE_TOKEN | Fine-grained public-repository read-only token, to avoid the shared anonymous quota |

In GitHub Settings → Secrets and variables → Actions, set secret DEVPULSE_REFRESH_TOKEN and repository variable RENDER_RELEASE_ENABLED=true. No GCP credentials are needed by the active workflows. Never import the local .env into production: it enables demo access and contains local database values.

## Google accounts

Configure the exact redirect URI `https://devpulse-shivam2931120.onrender.com/accounts/google/login/callback/`. Start login at /login/, never the callback. Both profile and email scopes are required. Google testing-mode users must be permitted in Audience and separately provisioned in DevPulse with the intended role. Admin, Manager and Member are application roles, not Google project roles.

The owner Admin is active with a bound Google subject. Manager and Member email addresses still require owner input. Use `manage.py provision EMAIL ROLE --organisation Atlas --team Platform` for non-admin roles against the hosted database. Keep any temporary database external allow-list limited to the operator IP and restore it immediately afterward. Do not reset pinned Google subjects to bypass an unexplained mismatch.

## Collection and monitoring

The Refresh data workflow runs at minute 17 every four hours UTC and supports manual dispatch. It POSTs to /internal/refresh/ with the separate bearer secret. Missing or incorrect credentials return 403, concurrent runs return 409, and partial provider failures return 503 after retaining previous catalog data. A PostgreSQL advisory lock prevents overlapping collection. Gunicorn allows 120 seconds; the workflow bounds its request at 180 seconds. No paid Render cron service is used.

Inspect GitHub Actions → Refresh data for provider summaries and independent health results. Inspect Render → Logs for sanitized request paths and failures. Never copy OAuth callback query parameters or secret values into public evidence. Respect provider retry/backoff deadlines. A successful health response proves database connectivity, not source freshness.

Latest recorded scheduled execution: https://github.com/shivam2931120/devpulse/actions/runs/50231775895 . Refresh failed; health passed. Initial manual execution confirmed Stack Overflow and DEV updates but GitHub throttling. GITHUB_SOURCE_TOKEN and a subsequent successful refresh remain outstanding.

## Recovery and availability

Use Render Deploys to redeploy a known-good checked commit. Match rollback code to the current schema. Database restoration requires an operator-managed backup; this project has not configured or verified automated backups on the Free database. Export authorized data with pg_dump over TLS before schema changes and restore into a separate database before repointing the service. Do not delete the original database during recovery.

The database currently expires on 15 January 2027. A 20 December submission's 14-day window ends 3 January 2027, within that date. Free web instances sleep with inactivity and have quota limits, so no uptime or latency SLA is claimed. Retain both resources and check health, refresh runs and assessor access throughout review. No paid plan or billing method was added. Render approval does not itself waive any remaining budget-alert requirement; confirm applicability with the recruiter if still required.

For load and scale discussion, retain the original assumptions (3,000 registered, 300 daily active, 30 peak concurrent). Free hosting is an assessment deployment, not evidence those loads are supported. Two workers with four threads allow up to eight simultaneous request threads on the single instance; budget database connections accordingly. Measure production latency before stating performance. Historical GCP cost estimates are archived and do not describe the current Free deployment.
