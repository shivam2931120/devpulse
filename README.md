# DevPulse

DevPulse gives engineering teams one reading board for recent GitHub issues, Stack Overflow questions and DEV Community articles. A manager chooses the team's topics. Members can save links privately. Keyword search matches titles or authors within the permitted team feed; removable filter chips and Clear filters make browsing easier. The freshness view shows when a source needs attention.

## Run on Linux

Use Python 3.14, Docker with Compose, and a shell in the repository root.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Replace the three placeholder values in `.env` with a local Django key, database password and demo password of at least 12 characters. Use shell-safe values when sourcing the file.

```bash
set -a
source .env
set +a
docker compose up -d --wait
python manage.py migrate --noinput
python manage.py seed_data
python manage.py runserver 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/demo/login/> and use the demo password you set.

| Role | Login | What to try |
| --- | --- | --- |
| Admin | `demo-admin` | Browse both organisations and manage memberships in Administration |
| Manager | `demo-manager` | Change Atlas Labs Platform subscriptions |
| Member | `demo-mira` or `demo-sam` | Compare private Saved views on the same team |
| Member | `demo-lee` | Compare the separate Beacon Works Studio feed |

## How it works

```mermaid
flowchart LR
    Browser --> Django
    Django --> Google[Google sign-in]
    Django --> DB[(PostgreSQL)]
    Actions[GitHub Actions] --> Refresh[Authenticated Render refresh endpoint]
    Actions --> CI[PostgreSQL tests and audit]
    CI --> Deploy[Render deploy after checks pass]
    Deploy --> Django
    GitHub & StackOverflow & DEV --> Refresh
    Refresh --> DB
```

PostgreSQL stores relational membership and bookmarks alongside raw JSON. An organisation has teams, teams subscribe to topics, and items may have multiple topics. A source payload is retained separately and linked from each cleaned item. Provider plus external ID identifies an item. A unique user-item pair identifies a bookmark. The automatic foreign-key and join-table indexes support scoping, and the item date and ID index supports stable newest-first ordering. [Schema](hub/models.py) · [Parameterized SQL and ORM comparison](hub/management/commands/team_summary.py)

```bash
python manage.py sync_data --offline
python manage.py team_summary demo-mira 1
python manage.py test
python -m pip install pip-audit==2.10.1
python -m pip_audit -r requirements.txt
```

Team ID 1 is Platform on a fresh seed. Platform's seven-day totals are GitHub 2, Stack Overflow 2 and DEV 1. The SQL command only accepts a team the named active user may access. Use a separate database for live data and run `sync_data --smoke` for an opt-in provider check that writes no application rows.

## Deployment and submission

Render Free is the approved deployment platform (approval reported by Shivam on 18 December 2026). Render builds the Docker image after GitHub checks pass and serves Django with a managed Render PostgreSQL database. GitHub Actions calls the authenticated refresh endpoint every four hours. Google Cloud is used only for OAuth client configuration. See the [operations guide](docs/operations.md) and [live evidence](docs/render-status.md).

[Decision log](docs/decisions.md) · [Evaluation and safety](docs/evaluation.md) · [Submission and demo](docs/submission.md) · [Part C draft](docs/reflection.md) · [Requirement map](docs/requirements.md)
