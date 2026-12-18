# Evaluation

The cases below ran on Django 5.2 with PostgreSQL 17 using the local test suite. Provider failure cases use controlled inputs. The optional Python live smoke check independently reached all three public endpoints and returned 30 raw records from each endpoint on the tested request. A full Python sync into a separate local database retained three raw snapshots and normalized 10 GitHub issues, 30 Stack Overflow questions and 30 DEV articles. SQL and ORM counts agreed. These are observations from one collection, and counts will vary.

| ID | Setup | Action | Expected | Observed | Evidence | Status and explanation |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | Platform seed | Sign in as Mira | Three attributed sources | Three provider names, author and Stack Overflow license displayed | `test_attribution_and_browser_login` | Pass |
| 02 | Raw fixture and a newer capture | Replay earlier row | Original JSON intact | Payload equality and newer source reference retained | `test_repeat_sync_replay_and_raw_payload` | Pass |
| 03 | Three topics and three providers | Sync twice | Stable item identity | Eight items remained, including one shared DEV link | `test_repeat_sync_replay_and_raw_payload` | Pass |
| 04 | Admin and two organisations | Edit organisation names | Both edits allowed | Both names persisted | `test_admin_two_organisations` | Pass |
| 05 | Platform manager | Change Platform and Web | Own team only | Own POST redirected, Web returned 403 | `test_manager_only_changes_owned_team` | Pass |
| 06 | Member session | Forge team and admin POST | Writes denied | Both returned 403 after following the admin redirect | `test_member_direct_manager_and_admin_posts_denied` | Pass |
| 07 | Beacon member | Read Atlas or save its item | Deny cross-scope access | Foreign team returned 403, invisible item returned 404 | `test_cross_organisation_request_denied` | Pass |
| 08 | Two Platform members | View Saved and remove colleague item | Only personal saved links | Colleague link absent and bookmark preserved | `test_private_bookmark_and_revocation` | Pass |
| 09 | Approval adapter and production settings | Try unknown, unverified, disabled and wrong subject. Enable demo in production | Reject each | Each identity rejected and production config failed early | `test_oauth_requires_active_approved_verified_identity_and_pins_subject`, `test_demo_setting_rejected_in_production` | Local pass. Live Google handshake pending |
| 10 | Seed plus 11 GitHub extras | Run SQL, filter, paginate | Distinct numbers agree | DEV 1, GitHub 2, Stack 2 before extras. DEV/Python filter 1. GitHub page 2 holds 3 after extras | `test_counts_filters_pagination_sql` | Pass |
| 11 | Nine provider/topic pairs | Timeout GitHub/Python | Keep prior link, mark stale, refresh others | Eight total items retained. One pair failed, two other Python pairs refreshed, command failed after continuing | `test_partial_failure_keeps_data_and_stale_filter` | Limitation reproduced. New GitHub/Python items remain unavailable. Check the error and retry after recovery. |
| 12 | Two DEV/Python records | Include unsafe malformed URL | One ignored, raw preserved and loss visible | Two raw records, one invalid record reported, no unsafe item | `test_malformed_record_visible_as_coverage_loss` | Limitation reproduced. Coverage can fall to 1 of 2 for a batch. Inspect the raw payload privately and replay after a parser fix. |
| 13 | Controlled 31-record provider dataset | Fetch one 30-record page | Older record omitted and page cap set | One HTTP call, 30 records, oldest unavailable, cap true | `test_cap_excludes_record_beyond_first_page` | Limitation reproduced. A second bounded page could improve busy-topic coverage after verifying quotas. |
| 14 | HTML-encoded markup, unsafe URLs and a PR | Normalize and validate | Strip markup, reject URLs, ignore PR | Plain title retained, three unsafe URLs rejected and PR skipped | `test_normalization_strips_html_and_excludes_pull_requests` | Pass |
| 15 | Member with saved Python item | Remove team's Python topic | Old link loses visibility | Saved result absent, old bookmark POST returned 404 | `test_private_bookmark_and_revocation` | Pass |
| 16 | CSRF-enforcing client | Post bookmark without token | Deny | 403 | `test_csrf_blocks_forged_write` | Pass |
| 17 | Mocked Stack provider backoff | Run two live-mode commands consecutively | Defer future provider calls until the deadline | First run made seven calls and deferred two pairs. Second made six calls and contacted no Stack endpoints. | `test_provider_backoff_persists_across_live_runs` | Pass |
| 18 | Two provider attempts finish out of order | Record a newer timeout before an older success | Keep the latest error and the longer backoff while updating the last success | The newer timeout and deadline remained, and the older success was recorded | `test_overlapping_attempts_keep_latest_status` | Pass |

## Verification commands

- Fresh Git archive with PostgreSQL 17 from Compose. Ran `migrate --noinput`, `seed_data` twice, `sync_data --offline` twice, `check`, `makemigrations --check --dry-run`, `team_summary demo-mira 1` and `test`. The initial archive passed 17 tests and the final suite passed 18 after adding persistent backoff.
- `docker build -t devpulse:local .` passed. The built service served a database health response, hashed local Bootstrap and the Google login page. The demo route returned 404.
- Simulated local OAuth initiation with placeholder credentials. The POST returned 302 to Google and generated the expected callback. A callback without state returned 401. No real account was authenticated in this step.
- Chromium loaded the Atlas Labs Platform member dashboard at 1440 × 900 and 390 × 844 with no horizontal overflow. The browser requested a missing favicon. Dashboard and static assets loaded.
- `pip-audit -r requirements.txt` reported no known vulnerabilities. `actionlint` 1.7.12 and `bash -n scripts/release.sh` passed locally. GitHub-hosted execution remains pending.

## Safety

Production stores secrets in Render environment variables and GitHub Secrets, with HTTPS cookies, trusted hosts and approved Google identities. OAuth request queries are excluded from application access log format. Avoid exposing callback query strings in screenshots or platform logs. Django escapes templates. The collector pins HTTPS destinations, disallows redirects, bounds network work, validates normalized links and stores provider JSON separately. The UI renders only cleaned fields. Provider text can still be inaccurate or objectionable and trusted provider pages can contain unsafe user-authored content. Only authorized database operators can inspect raw JSON.

The server scopes reads and aggregates before exposing results, protects writes with CSRF, and uses database uniqueness for canonical records and bookmarks. Admin power extends to membership and organisation configuration. The tests exercise direct requests. The local runtime dependency scan reported no known advisories at execution. CI scans its installed environment. Live OAuth, permissions on deployed resources and workflow execution remain external checks.
