# Part C reflection

**AI contributions.** I asked Codex to build a minimal Django/PostgreSQL offline slice first. It created the seed, browser sign-in and scoped team board, then checked saving and cross-team denial. I asked it to make collection independently testable. It wrote mocked provider tests and ran a read-only smoke check against all three live endpoints. I asked it to verify the deliverable and explain the code for an interview. It compared SQL and ORM counts and indexed the study notes by committed source lines.

**Implementation mistakes caught by checks.** Codex initially enabled allauth's social-only setting without setting the email verification policy required by that mode. Django's system check rejected the configuration. We set the local account verification policy to none and enforce verified provider email in the Google adapter. Codex also applied manifest static storage to local tests. Django's test runner disables DEBUG, so template rendering failed without a collected manifest. Local and test settings now use conventional Django static storage. The built production image runs collectstatic for WhiteNoise.

**OAuth correction during live validation.** The Google provider initially requested only profile access. Its approval adapter needed a verified email, so an otherwise valid Google flow was denied. Inspecting the real authorization redirect revealed the missing email permission. Explicit profile and email scopes fixed it; the hosted owner record now has a bound Google identity.

**Technology I explored: Google OAuth.** During deployment, I worked through creating a web OAuth client in Google Auth Platform, registering the exact Render callback URL, configuring test users, and adding the client credentials to Render environment variables. The live sign-in issue showed why the requested scopes matter: DevPulse needed a verified email to match an approved account, but initially requested only profile access. The implementation was corrected to request both profile and email. This gives me a concrete flow to explain: Google verifies the identity; DevPulse separately checks the approved email, active account, role and pinned Google subject. A Google test-user entry alone does not grant a DevPulse role, and opening an old callback URL cannot start a new login.

**Three questions for version 2.** Which groups need multi-team membership? How much history should the board retain? What delay or coverage loss should trigger an alert to team managers?

**One more week.** I would verify the release with three assessor identities, rehearse recovery and measure dashboard performance with a larger catalog. I would use observed missed items to decide whether a bounded second page is worth the provider quota.

