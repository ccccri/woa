# Session log

One entry per agent turn, **newest first**. Never edit or delete old entries (append a
correction in a new entry instead). `tools/handoff.py` reads the top entry.

Template (copy it to the top, below this header block):

```
## YYYY-MM-DD — <claude|opencode> — <short title>
**Request:** what the user asked (one or two lines, English).
**Done:** what changed and why; list touched files/areas.
**Verified:** tests run and results; manual checks.
**Not done / open:** anything left, unverified, or blocked; questions for the user.
**Next:** the single most useful next step (agent or user).
```

<!-- entries below -->

## 2026-12-18 — claude — Fixes, retention, compliance and accessibility; update submitted
**Request:** Do the needed fixes: more memory, say clearly that "turn off" does not work, auto-remove users who enable the skill but
never configure it, check compliance (laws, accessibility, fonts), complete what was left.
**Done:** Lambda memory 1024 MB + init-phase priming (cold start 3.3 s -> ~0.8 s measured), DynamoDB 15/15, `max_users` 2000;
`woa-retention` (30-day link / 90-day account clean-up, dry-run tested then run; 156 clocks started, nothing deleted);
"turn on only" in listings, site, terms and discovery description; site rewritten for WCAG 2.1 AA (axe 0 violations on 5 pages x 2
languages, contrast checked in both themes, dark/light, skip link, data export button); privacy policy + terms rewritten (GDPR),
accessibility statement, `team/COMPLIANCE.md`; skill listings updated in the console (it-IT, en-GB, en-US), personal-info
declaration -> Yes, validation 0 errors, update submitted for review. Fixed a bug of my own (language buttons hidden by the selector).
**Verified:** 61 tests (with moto), cfn-lint, live site/API smoke tests, 0 Lambda errors after deploy, CloudWatch cold-start reports.
**Not done / open:** Controller real name + email (owner's choice, public). T-18. Amazon review pending. No Alexa API to disable a
skill on a user's account, so retention deletes WOA's data only.
**Next:** Watch the review email; decide T-12/T-18.

## 2026-12-18 — claude — Status report: skill is live, usage and cost review
**Request:** Report on consumption, AWS credits, usage and possible bugs.
**Done:** Re-installed the AWS CLI (it had been removed from ~/.local/bin; official installer, signature verified)
and logged in with `aws login` (the login link must be opened in Helium; see team/CONTEXT.md). Read-only review of
Budgets, CloudWatch (Lambda/DynamoDB), logs and DynamoDB (aggregated), billing credits and the Alexa console. Findings in
STATUS "Next step". No code or infrastructure changed.
**Verified:** 50 tests pass; site and API respond; 0 Lambda errors in 30 days; budget actual 0.00 USD; stack UPDATE_COMPLETE.
**Not done / open:** T-22 (cold starts), T-23 (onboarding), T-24 (cap and DynamoDB capacity), T-12 (privacy contact), T-18.
**Next:** Owner decides which of T-22..T-24 and T-12 to do.

## 2026-12-03 — claude — Submitted for certification
**Request:** "invia" — submit the skill.
**Done:** The user confirmed the cost-stop SNS email (now confirmed). Submission page: version message,
"Certify and publish now", clicked "Submit for review". Console: "WOA - Wake on LAN has been
submitted!". Closed leftover AWS sign-in tabs.
**Verified:** Console redirect `?skillsubmitted=<skill id>` and confirmation text.
**Not done / open:** Certification result pending (days). T-18 optional; T-20 latency watch.
**Next:** Wait for Amazon's certification email; handle feedback (T-21).

## 2026-12-03 — claude — Usage limits deployed after two failed deploys
**Request:** Before going public: keep a reserved margin (~100 wakes/month) for the owner while
other users count against the same free tier.
**Done:** `limits.py` (owner exempt; 500 users, 300 wakes/user/month, 100000 wakes/month), two-stage
kill switch (0.5 USD owner-only, 5 USD full stop), setup page "WOA is full" message, privacy text,
DynamoDB `CONFIG/SETTINGS` written with the family account as owner (id only in DynamoDB) and
`STATS/USERS`=2. Deploy problems and fixes: (1) SNS policy needs one statement per topic;
(2) `deploy.sh` had deleted old code packages so CloudFormation rollbacks failed
(UPDATE_ROLLBACK_FAILED): recovered with continue-update-rollback and by re-uploading the missing
key rebuilt from git (`b87e4da`); artifacts are now kept; (3) a budget replacement needs a new
name → `woa-cost-guard-v2`. Final deploy UPDATE_COMPLETE.
**Verified:** 50 tests (with moto); cfn-lint; functions 256 MB; budget notifications 1%/0.5/5/forecast;
Discover 200; API 401 without token.
**Not done / open:** User must confirm the cost-stop SNS email. The cost-alerts topic has no email
subscription any more (budget still emails directly at 1 cent). Certification not submitted yet.
**Next:** User's final OK → Certification → Submission → "Submit for review".

## 2026-12-03 — claude — Certification prepared (not submitted)
**Request:** Prepare the certification submission with the name "WOA - Wake on LAN".
**Done:** Renamed site/privacy/terms/skill.json (pushed) and the three console listings; re-ran
validation (0 errors); filled the Submission version message, publishing preference "Certify and
publish now". Did NOT click "Submit for review": publishing needs the user's explicit final OK.
**Verified:** Listing names read back in it-IT/en-GB/en-US; validation 0 errors; 39 tests pass.
**Not done / open:** Final submit (user OK). T-18 LWA secret reset status unknown.
**Next:** On the user's OK click "Submit for review" (Certification → Submission); then watch
the certification email/feedback.

## 2026-12-03 — claude — Skill finished and verified end to end
**Request:** "Finish the work; do not stop until the skill is complete, working and usable"
(browser extension available).
**Done:** Committed the Smart Home permission fix (D-018). Filled the store listings it-IT/en-GB/en-US
(JS value setting was needed: slow typing froze the console), uploaded icons; Privacy & Compliance
(filled by the agent at the user's explicit request); enabled Beta test and invited the family
account; validation 0 errors. The user accepted the beta, linked the account, added "PC" and
"Servidores" on the setup page. Real test: PC suspended → "Alexa, accendi PC" → resumed in 3 s.
Lambda memory 256 MB (D-017).
**Verified:** CloudWatch: AcceptGrant, Discover, ReportState, TurnOn, `wake sent`; DynamoDB grant
region EU; journalctl resume 3 s after TurnOn; 39 tests pass.
**Not done / open:** Public certification needs the user's decision (T-15). T-18 secret reset not
confirmed. `aws login` sessions expire: when a browser login is needed open the URL in the
default browser (`xdg-open`); the account selector must pick "Minimum Delightful Product".
**Next:** User decides on certification; before submitting, T-18 and T-13.

## 2026-11-19 — claude — Stockholm rejected by Alexa; cost guard; plan to unlock eu-west-1
**Request:** The user deployed to eu-north-1; the Alexa console rejected the ARN. The user chose to
unlock the AWS account (option 1) with the strict condition that nothing is ever charged to the card.
**Done:** Verified the SCP denies us-east-1/us-west-2/eu-west-1. Added the cost guard (budget, SNS,
`woa-killswitch` + tests), `AlertEmail`/`StopAtUsd` parameters, deploy.sh → eu-west-1 + alert email +
S3 artifact cleanup. Deleted everything in eu-north-1 (stack, retained table, SAM bucket). D-016,
STATUS T-19, CONTEXT, USER_STEPS, ARCHITECTURE §6b, AGENTS, README, privacy (Ireland).
**Verified:** 39 tests pass; cfn-lint clean; eu-north-1 empty (no stacks/log groups).
**Not done / open:** Account upgrade + advanced features + SCP edit (user, guided). Redeploy.
Told the user honestly: no absolute cap exists on the Paid Plan; the guard makes charges practically
impossible and credits pay first.
**Next:** Guide the user through settings.aws.com upgrade + advanced features (T-19).

## 2026-11-19 — claude — Guided Amazon Developer setup in the browser; deploy script
**Request:** The user found the written instructions confusing and asked to be guided step by step
while the agent watches the screen (Helium browser with the Claude in Chrome extension).
**Done:** Watched the screens and guided: LWA security profile `WOA` (privacy URL, Allowed Origins
`https://ccccri.github.io`), skill "WOA: Wake On Alexa" (Smart Home, Provision your own, it-IT +
en-US + en-GB), Permissions → Send Alexa Events. All IDs (public) recorded in CONTEXT. The user
clicked every save/create button. Added `tools/deploy.sh` (asks the skill-messaging secret
hidden, deploys to eu-north-1, prints outputs) and rewrote USER_STEPS 1.5 around it.
**Verified:** Screens checked after each step; `bash -n tools/deploy.sh`; tests pass.
**Not done / open:** A page search exposed a fragment of the LWA client secret to the agent tool
(not stored) → T-18 reset before publishing. Deploy not run yet. Lesson: on Amazon console pages
use screenshots/zoom, not `find`/`read_page`, because hidden secrets are in the DOM.
**Next:** User runs `tools/deploy.sh`, gives `SkillFunctionArn` + `ApiUrl`; then T-10 and Part 2.

## 2026-11-19 — claude — Amazon accounts: personal developer, family account as beta tester
**Request:** The user signed up to AWS with the personal Amazon account while the Echo devices are on
the family account; asked if that is fine and what to do on developer.amazon.com.
**Done:** Explained (in chat) USER_STEPS 1.2-1.4. User chose: developer account on the personal
account, family account invited as beta tester (D-015). Updated CONTEXT, USER_STEPS (intro, new
Part 2 step 6 beta test, Part 3 uses the family account), STATUS.
**Verified:** Docs only; 37 tests pass.
**Not done / open:** Beta testing for Smart Home skills before certification is assumed, not verified.
**Next:** User does USER_STEPS 1.2-1.4 and sends Skill ID + the two client IDs (never secrets).

## 2026-11-19 — claude — AWS account setup, Agent Toolkit, region change to eu-north-1
**Request:** The user signed up to AWS (new AWS experience) and asked to follow AWS's "Agent
Toolkit" setup prompt; asked how MFA works. Chose to install the toolkit too.
**Done:** Installed AWS CLI 2.41.1 and uv (user-local); user logged in with `aws login --profile woa`
(region eu-north-1); installed the Agent Toolkit for Claude Code and OpenCode with auto-update off
and pointed `aws-mcp` at profile `woa`; installed SAM CLI 1.173.0. Did not add AWS rules to this
repo. Found that the AWS project is locked to eu-north-1: added D-013 (deploy there, test it in
T-17) and D-014 (AWS access rules for agents); updated STATUS, CONTEXT (AWS account section),
USER_STEPS 1.1/1.5, AGENTS.md (AWS rule, deploy command), ARCHITECTURE, README, privacy policy
(Sweden) and the `config.js` placeholder.
**Verified:** `aws sts get-caller-identity` OK; `aws-mcp` connected in both Claude Code and
OpenCode; `aws agent-toolkit list-available-skills` OK; free plan active (USD 100, until
2027-05-19); 37 tests pass.
**Not done / open:** Nothing deployed yet. Unverified whether Alexa accepts a Stockholm Lambda
(T-17). The free plan ends 2027-05-19 (see Known risks).
**Next:** User does USER_STEPS 1.2-1.4 (Amazon Developer, LWA profile, skill), then T-17.

## 2026-11-19 — claude — Team workflow for Claude Code + OpenCode
**Request:** From now on Claude Code and OpenCode alternate on this project; the repo must contain
everything, fully explained, plus a way to pass information between agents (what changed, what is
left, shared project memory).
**Done:** Added `AGENTS.md` (shared rules, read by OpenCode), `CLAUDE.md` (imports AGENTS.md and
STATUS), `opencode.json` (auto-loads `team/STATUS.md`), `team/` (STATUS, LOG, DECISIONS, CONTEXT,
ARCHITECTURE, USER_STEPS, README) and `tools/handoff.py` (start/end/status + lock + secret scan).
Moved all knowledge from Claude's private memory into `team/`. README links the team docs.
**Verified:** 37 unit tests pass; `handoff.py start/end/status` exercised; OpenCode 2.2.5 binary
checked: it loads `AGENTS.md` (walking up from cwd) and `instructions` from project `opencode.json`;
it does not read `CLAUDE.md`.
**Not done / open:** Deployment still waits for the user's account setup (STATUS T-09).
**Next:** User does `team/USER_STEPS.md` Part 1, then any agent does T-10.

## 2026-11-06 — claude — Initial implementation (reconstructed entry)
**Request:** Build WOA: free Alexa Smart Home skill for Wake on LAN (Lambda + DynamoDB + SAM,
LWA account linking, GitHub Pages setup page, skill package, tests), IT + EN.
**Done:** All code in `src/woa/`, tests, `template.yaml`, `docs/` site, `skill-package/`, icons.
Created public repo `ccccri/woa` and enabled GitHub Pages from `/docs`. Commit c0dbcdd.
**Verified:** 37 tests (incl. DynamoDB with moto) pass; cfn-lint clean; JS syntax checked;
Pages URLs return 200.
**Not done / open:** Nothing deployed (needs user accounts). See STATUS "Unverified assumptions".
**Next:** User account setup (USER_STEPS Part 1).
