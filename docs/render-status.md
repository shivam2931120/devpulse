# Render release and submission status

Updated 18 December 2026. Render hosting was approved, as reported by Shivam in this session. This is the primary deployment path. The approval message itself is retained by the owner.

Application: https://devpulse-shivam2931120.onrender.com/
Repository: https://github.com/shivam2931120/devpulse

## Runtime and automation

The existing web service and PostgreSQL database use Free plans. No billing method is required by this setup. The database's recorded expiry is 15 January 2027: submit by 31 December to fit a 14-day review period before that expiry. Free service suspension, quotas and provider outages mean availability cannot be guaranteed. Do not delete or suspend either resource during assessment.

Google sign-in explicitly requests profile and email. The owner Admin record is active and has a bound Google subject, verified directly in the hosted database on 17 December. This confirms the account was connected through Google; browser checks of each role remain separate evidence. Manager and Member need explicit owner-selected Google identities and provisioning; Google test users alone do not grant application roles.

GitHub Actions runs PostgreSQL tests and a dependency audit on pushes. Render is configured with `autoDeployTrigger: checksPass`; a successful CI run for commit b7f5cc7 automatically triggered Render deployment dep-dchtrhrl550s73fsnvbg on 17 December, confirming the integration works for this service. The active workflows now use Render exclusively; prior GCP instructions are archived.

The Refresh data workflow calls a machine-only HTTPS POST every four hours at minute 17 UTC. Its credential is stored as DEVPULSE_REFRESH_TOKEN in Render and GitHub Secrets. The endpoint denies missing or incorrect credentials, accepts no user provisioning inputs, and holds a PostgreSQL advisory lock against overlapping refreshes. Partial provider failure returns 503 after preserving prior data. Logs contain provider summaries, not OAuth codes or secrets. The Gunicorn request timeout is 120 seconds. Health is checked even if the refresh fails.

## Evidence to retain

- GitHub Actions check run and manual refresh run URLs.
- First subsequent scheduled refresh run URL; a manual dispatch is not scheduled-run evidence.
- Render deployment ID, commit SHA, Free plan and database expiry.
- Live health, login UI, protected dashboard redirect, disabled local demo route.
- Real Google sign-in with approved Admin, Manager and Member accounts; unknown-account rejection.
- A real Manager topic update and a Member save/remove action with private saved lists.

Do not include secrets, cookies, OAuth callback parameters or personal account details in screenshots or video.

## Four-minute recording script

0:00–0:25: Face visible, introduce the team reading board and mention the approved Render hosting.
0:25–1:15: Manager Google sign-in, subscribed topics, source counts and topic update; restore the subscription.
1:15–2:00: Member Google sign-in, source filter, save/remove a link, Saved view.
2:00–2:35: Show source freshness and explain partial failure preserves existing data. Clearly label any local failure simulation.
2:35–3:35: Show successful CI, Render deploy, refresh workflow summary and sanitized source/raw-versus-normalized evidence.
3:35–4:00: Explain bounded collection, free-service limitations and future improvements.

Record with a real camera/microphone and inspect the video before submission. Do not claim unverified access or invent personal learning.

## Database evidence (17 December 2026)

The hosted database contained one active, Google-bound Admin approval; no Manager or Member approval yet. There were three raw snapshots (one per provider) and 65 normalized items: GitHub 5, Stack Overflow 30, DEV 30. All three initial source states had no recorded error. Evidence collection temporarily allowed only the operator IP and restored the previous empty external allow-list afterward.

## Automated check evidence

[Successful CI and dependency audit](https://github.com/shivam2931120/devpulse/actions/runs/50059209106) ran all 20 tests against PostgreSQL. The initial local suite passed 19 tests and the new machine-refresh authentication test also passed. Render automatically deployed the checked commit.

## Live HTTP evidence

The deployed dark login and CSS returned HTTP 200; the anonymous dashboard returned 302 to login; the local demo route returned 404; and an unauthenticated refresh request returned 403. The database health endpoint returned 200.

## Live refresh evidence

[First manual hosted refresh](https://github.com/shivam2931120/devpulse/actions/runs/50059593062) reached the authenticated endpoint. Stack Overflow and DEV each refreshed 30 items successfully; GitHub reported provider_throttle on Render's shared IP. The workflow correctly failed with HTTP 503 rather than reporting a complete refresh. The earlier GitHub catalog remains available. Configure a fine-grained, read-only public-repository token as GITHUB_SOURCE_TOKEN in Render, then retry after the recorded provider backoff expires. Do not use a token with private repository or write privileges for ingestion.

Scheduled runs have now occurred. Run 50231775895 on 18 December failed during refresh, while its independent health check passed: https://github.com/shivam2931120/devpulse/actions/runs/50231775895 . This is genuine schedule evidence, not evidence of a fully successful refresh.

## Submission verification — 19 December 2026

The owner reports the remaining preparation complete. Live health returned OK. Scheduled workflow run [50447488586](https://github.com/shivam2931120/devpulse/actions/runs/50447488586) completed successfully, supplying genuine successful schedule evidence after adding GITHUB_SOURCE_TOKEN. Manual run [50311656878](https://github.com/shivam2931120/devpulse/actions/runs/50311656878) also succeeded. Earlier throttle failures remain historical evidence. The final submission bundle and one-page reflection are generated under output/. The recording link and recruiter recipient must be supplied by the owner; neither was inferred.
