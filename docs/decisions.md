# Decisions and questions

| Decision | Reason and trade-off |
| --- | --- |
| Engineering reading board | GitHub issues, Stack Overflow and DEV offer three perspectives on the same stack. Newest-first review is useful without full archives or AI summarization. |
| Django and PostgreSQL | Forms, authentication integration, admin and routing share one runtime. Relational constraints and joins enforce the rules. PostgreSQL JSON stores provenance alongside the catalog, with a managed database bill. |
| One team per non-admin | The team determines organisation and subscribed topics. Multi-team users would require an explicit membership table and active team selection. |
| Shared public items and personal bookmarks | Two teams can legitimately subscribe to the same topic. A current subscription grants visibility, and the current account always determines bookmark ownership. A platform Admin can choose any team, manage users, roles and subscriptions, and see its public feed. Admin UI has no private saved lists or raw payloads. |
| Approved Google identity | An app role lives on Profile. Django staff and superuser flags grant no platform privileges through the custom admin. Preapprove authoritative verified email and pin the Google subject at first connection. Use distinct Google accounts for the test roles. |
| Fixed topics and one page | Python maps to CPython, JavaScript to Node.js, and Django to Django. The tag names are the same on Stack Overflow and DEV. Bounds keep a run explainable, with limited archive coverage. |
| One image and scheduled jobs | GitHub Actions handles releases and refresh. No worker queue or public sync endpoint. Shared SQL instance remains the main recurring cost. |
| Stale source filter | Gives the manager a list of sources needing attention. Four-hour refresh and eight-hour threshold allow one scheduled interval of grace when a schedule is delayed. Recorded failures immediately appear as stale. |

Usage assumptions are 3,000 registered people, 300 daily active, 30 peak concurrent and 10 dashboard requests per active user per day. Team managers curate topics and all signed-in roles can save their own links. A platform Admin can disable a user through the Users page and edit team assignment on Profile. Approval and role changes are managed by the platform owner. No stakeholder answers have been received in this working session.

## Unsent questions

1. Which teams should the assessor accounts represent, and which Google addresses should we approve for Admin, Manager and Member?
2. Do teams usually need multiple memberships or longer historical coverage?
3. Which repositories and tags would best match the first teams, and are public provider metadata allowed in your environment?
4. Which submission address and exact cutoff should be used for the recruiter-provided 20 December 2026 EOD deadline?
