# Render release and submission status

Updated 17 December 2026. This documents the Render fallback; employer approval for this hosting deviation remains outside this work.

Application: https://devpulse-shivam2931120.onrender.com/
Repository: https://github.com/shivam2931120/devpulse

## Runtime and automation

The existing web service and PostgreSQL database use Free plans. No billing method is required by this setup. The database's recorded expiry is 15 January 2027: submit by 1 January to fit a 14-day review period before that expiry. Free service suspension, quotas and provider outages mean availability cannot be guaranteed. Do not delete or suspend either resource during assessment.

Google sign-in explicitly requests profile and email. The owner email is the intended Admin identity. Successful owner sign-in must still be confirmed in a real browser. Manager and Member need explicit owner-selected Google identities and provisioning; Google test users alone do not grant application roles.

GitHub Actions runs PostgreSQL tests and a dependency audit on pushes. Render is configured with `autoDeployTrigger: checksPass`; verify that future checked commits actually trigger deployments, because public-URL repositories may need a connected Git provider for automatic deploys. The GCP release remains disabled.

The Refresh data workflow calls a machine-only HTTPS POST every four hours at minute 17 UTC. Its credential is stored as DEVPULSE_REFRESH_TOKEN in Render and GitHub Secrets. The endpoint denies missing or incorrect credentials, accepts no user provisioning inputs, and holds a PostgreSQL advisory lock against overlapping refreshes. Partial provider failure returns 503 after preserving prior data. Logs contain provider summaries, not OAuth codes or secrets. The Gunicorn request timeout is 120 seconds. Health is checked after each successful refresh.

## Evidence to retain

- GitHub Actions check run and manual refresh run URLs.
- First subsequent scheduled refresh run URL; a manual dispatch is not scheduled-run evidence.
- Render deployment ID, commit SHA, Free plan and database expiry.
- Live health, login UI, protected dashboard redirect, disabled local demo route.
- Real Google sign-in with approved Admin, Manager and Member accounts; unknown-account rejection.
- A real Manager topic update and a Member save/remove action with private saved lists.

Do not include secrets, cookies, OAuth callback parameters or personal account details in screenshots or video.

## Four-minute recording script

0:00–0:25: Face visible, introduce the team reading board and disclose Render hosting.
0:25–1:15: Manager Google sign-in, subscribed topics, source counts and topic update; restore the subscription.
1:15–2:00: Member Google sign-in, source filter, save/remove a link, Saved view.
2:00–2:35: Show source freshness and explain partial failure preserves existing data. Clearly label any local failure simulation.
2:35–3:35: Show successful CI, Render deploy, refresh workflow summary and sanitized source/raw-versus-normalized evidence.
3:35–4:00: Explain bounded collection, free-service limitations and future improvements.

Record with a real camera/microphone and inspect the video before submission. Do not claim unverified access or invent personal learning.
