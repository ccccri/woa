# Project status

**Last updated:** 2026-12-18 by claude
**Phase:** 4 — LIVE in the Alexa skill store since 2026-12-07 ("WOA - Wake on LAN"); real users; monitoring

## Next step

The skill passed certification and has been **Live** since 2026-12-07 (console status "Live"; separate "In Dev"
copy still exists). Usage report 2026-12-18 (AWS profile `woa`, CloudWatch, DynamoDB, Budgets):
- Cost: 0.00 USD actual in December (budget `woa-cost-guard-v2`, credits excluded); credits 160 USD unused,
  expire 2027-11-19 (billing is in the management account's Billing console).
- Users: 219 linked the skill, 88 added >= 1 computer (97 computers), 247 wakes in 15 days, 0 failed sends;
  cap 88/500 users (about +8/day, cap reached around early February at this rate), 244/100000 global wakes.
- Lambda: 1361 skill + 1045 web calls in 30 days, 0 errors, 0 throttles; account concurrency limit 400.
Open work (see T-22..T-25): cold starts (43% of requests, ~3.3 s; one Discover took 8.6 s, over Alexa's 8 s limit),
privacy contact email for real third-party data (T-12), setup funnel (71% of linked users added no computer),
decide whether to raise the 500-user cap before it is reached.

## Tasks

Status: `[x]` done · `[ ]` to do · `[~]` in progress · `[!]` blocked. Owner: `user`, `agent`
(either agent) or a specific agent.

### Done
- [x] T-01 agent — Lambda backend: Discovery, AcceptGrant, deferred TurnOn + WakeUp, TurnOff error, ReportState (`src/woa/`).
- [x] T-02 agent — Setup page API (Lambda Function URL) with Login with Amazon token check.
- [x] T-03 agent — Unit tests (37) with sample Alexa directives; DynamoDB test with moto.
- [x] T-04 agent — SAM template (`template.yaml`), validated with cfn-lint.
- [x] T-05 agent — GitHub Pages site: home, setup page, privacy, terms (EN + IT), icons 108/512.
- [x] T-06 agent — Skill package: `skill.json`, account linking JSON, certification testing notes.
- [x] T-07 agent — Public repo `ccccri/woa`, GitHub Pages from `/docs` (live).
- [x] T-08 claude — Team workflow for Claude Code + OpenCode (`AGENTS.md`, `team/`, `tools/handoff.py`).

### Waiting for the user
- [x] T-09 user — `team/USER_STEPS.md` Part 1. 1.1-1.4 done 2026-11-19 (AWS project eu-north-1, profile
      `woa`; LWA profile WOA; skill created, IDs in CONTEXT). 1.5: user runs `tools/deploy.sh` (T-17).
- [x] T-11 user — (done 2026-12-03) `team/USER_STEPS.md` Part 2: skill endpoint, account linking, beta test invite for the family account (D-015).
- [ ] T-12 user — **Now needed**: real users' data (Amazon IDs, MAC addresses) is stored; add a controller name + contact email to docs/privacy.html (EN+IT). Now only GitHub issues.
- [x] T-13 user — (done 2026-12-03: "WOA - Wake on LAN", D-019) Decide: keep the name "WOA: Wake On Alexa" or use a fallback (see DECISIONS D-011).

### To do (agents)
- [ ] T-22 agent — Cold starts: raise Lambda memory 256 -> 1024 MB (free, ~1% of free tier) and lazy-load boto3; re-measure p95 (D-017 follow-up).
- [ ] T-23 agent — Improve onboarding: 156 of 219 linked users never added a computer; make "open the setup page" the first line of the store description and of the Alexa-side text; consider a hint when Discover finds no computers.
- [ ] T-24 user + agent — Raise `max_users` in DynamoDB CONFIG/SETTINGS and DynamoDB capacity 5 -> ~15 RCU/WCU (still free) before the cap is reached (~Feb 2027).
- [ ] T-21 agent + user — Handle certification feedback (email to the Amazon Developer account); fix, re-validate, resubmit.
- [ ] T-20 agent [opencode-ok] — Watch cold-start latency (TurnOn cold took 6.5 s at 128 MB; memory now 256 MB,
      D-017). If a cold TurnOn still exceeds ~4 s, move the boto3 Lambda client creation out of the
      request path or return a synchronous Response.
- [x] T-19 user + agent — (done 2026-11-19) Paid Plan upgrade + advanced features + SCP RegionFloor += eu-west-1 (D-016),
      redeploy to eu-west-1 with the cost guard, update `docs/config.js` apiUrl, push.
- [ ] T-18 user — Before publishing: reset the LWA client secret (a fragment was exposed to an agent tool on 2026-11-19), then update account linking.
- [x] T-17 agent + user — (done: Stockholm REJECTED by Alexa, see D-016) First deploy in **eu-north-1** (D-013) and check that the Alexa console
      accepts the Stockholm ARN as Europe endpoint and that a real TurnOn reaches the Lambda.
      If not: try us-east-1 (allowed by the project SCP, see CONTEXT), last resort is the
      irreversible "activate advanced features" for eu-west-1 (user decision). If the region
      changes, update `docs/privacy.html` (both languages, now says eu-north-1).
- [x] T-10 agent — (done 2026-11-19) After deploy: put LWA client ID + `ApiUrl` in `docs/config.js`, the Lambda ARN in
      `skill-package/skill.json`, commit, push (user asked for GitHub Pages), verify the setup page.
- [x] T-14 agent — (done 2026-12-03: suspend → "Alexa, accendi PC" → PC resumed 3 s later) Guide the first real test with the user's Echo Dot + PC (`team/USER_STEPS.md` Part 3);
      check CloudWatch logs with the user; fix what the real Alexa traffic reveals (see "Unverified").
- [x] T-15 agent — (SUBMITTED 2026-12-03 on the user's OK; prepared: listings renamed, validation 0 errors, Submission page ready with version message and "Certify and publish now"; waiting for the user's final OK to click Submit) Prepare certification: final listing texts, screenshots/notes, run Alexa
      "Validation" tab checks, `team/USER_STEPS.md` Part 4.
- [ ] T-16 agent (optional) — Second regional endpoint in `us-east-1` for en-US users, only if
      the region fallback (D-006) turns out to be insufficient.

## Unverified assumptions (check during the first real test, T-14)

- LWA `tokeninfo` returns `user_id`, `aud` and `exp` (seconds left) as coded in `lwa.py`.
- Alexa accepts MAC addresses with dashes `C8-7F-54-0B-30-C5` (docs example uses dashes).
- The Login with Amazon JS SDK (`sdk/na/login1.js`, default region) gives the same `user_id`
  as account linking for an Italian Amazon account.
- `NOT_SUPPORTED_IN_CURRENT_MODE` is an acceptable answer to TurnOff.
- `Alexa.EndpointHealth` version `"3"` is still accepted (newer docs show 3.1).
- AcceptGrant must use the "Alexa Skill Messaging" client credentials (not the LWA profile).
- The Alexa console accepts the Lambda ARN also as the North America endpoint (USER_STEPS 2.1).
- AWS always-free limits (Lambda 1M req, DynamoDB 25 GB/25 RCU/WCU) still apply after the
  forced upgrade to the Paid Plan (free plan ends 2027-05-19 or when credits run out).

## Known risks

- After the Paid Plan upgrade there is no hard spending cap: the cost guard (D-016) must stay in
  the stack; never remove it. Budget data lags by hours, credits cover the gap.
- Always-free Lambda/DynamoDB on the Paid Plan is confirmed only by third-party sources so far.
- Skill name containing "Alexa" may be rejected at certification (D-011).
- en-US users officially belong to the North America region (us-east-1); WOA relies on the
  gateway region fallback (D-006).
