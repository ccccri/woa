# Decisions

Settled decisions with their reasons. Do not silently undo one: add a new entry that
supersedes it (and mark the old one "Superseded by D-xxx"). Newest at the bottom.

Format: `## D-NNN — Title` · date · who · Decision · Why · Consequences/sources.

---

## D-001 — Smart Home skill with Alexa.WakeOnLANController
2026-11-06 · user + claude
**Decision:** Use the official `Alexa.WakeOnLANController` + `Alexa.PowerController` interfaces.
**Why:** The Echo on the same LAN sends the magic packet, so users need no extra hardware,
no app on the PC and no open ports. That is what made wolskill.com work.
**Source:** https://developer.amazon.com/en-US/docs/alexa/device-apis/alexa-wakeonlancontroller.html

## D-002 — AWS Lambda (Python) + DynamoDB in eu-west-1, deployed with SAM
**Region part superseded by D-013.**
2026-11-06 · user
**Decision:** One SAM stack (`woa`) in `eu-west-1`; Python stdlib only.
**Why:** Free tier, user's region (Italy → Europe Alexa region), one-command deploy.

## D-003 — Stay inside the AWS always-free tier
2026-11-06 · user + claude
**Decision:** Lambda Function URL instead of API Gateway (API Gateway is free only for 12 months);
DynamoDB PROVISIONED 5/5 (free 25/25) instead of on-demand; no Secrets Manager (paid): the two
skill-messaging credentials are NoEcho CloudFormation parameters stored as Lambda environment
variables (encrypted at rest); CloudWatch log retention 14 days.
**Consequences:** the only non-free item is the tiny SAM upload bucket (`--resolve-s3`, a few KB).

## D-004 — TurnOn uses DeferredResponse + async self-invocation
2026-11-06 · claude
**Decision:** The skill Lambda answers TurnOn with a synchronous `DeferredResponse`, then invokes
itself asynchronously (`{"task": "woa.wake"}`) to send `WakeUp` and the final `Response`
(or `ErrorResponse`) to the Alexa Event Gateway. If the async invoke fails, it falls back to
sending WakeUp inline and answering with a synchronous `Response`.
**Why:** It is the exact workflow in Amazon's WakeOnLANController docs.

## D-005 — MAC format in discovery: uppercase with dashes
2026-11-06 · claude
**Decision:** Normalize any input format to `AA-BB-CC-DD-EE-FF`. Reject multicast, all-zero and
broadcast addresses.
**Why:** The Amazon docs example uses dashes. (Unverified on real traffic; see STATUS.)

## D-006 — Single backend, Event Gateway region fallback
2026-11-06 · claude
**Decision:** Try the EU gateway first, then NA, then FE, moving on when the gateway answers
`403 SKILL_NEVER_ENABLED_EXCEPTION`; store the working region per user in the GRANT item.
Order configurable with the `GatewayOrder` SAM parameter.
**Why:** en-US belongs to the North America region officially, but one backend is simpler and free.
A wrong region answers 403 SKILL_NEVER_ENABLED (per the event gateway docs).
**Source:** https://developer.amazon.com/en-US/docs/alexa/smarthome/send-events-to-the-alexa-event-gateway.html

## D-007 — Identify users with LWA tokeninfo + audience check
2026-11-06 · claude
**Decision:** Every token (Alexa directives and the setup page) is resolved with
`https://api.amazon.com/auth/o2/tokeninfo`; the `aud` must equal our LWA client ID. Results are
cached in DynamoDB by SHA-256 of the token until expiry (TTL).
**Why:** Rejects tokens issued to other apps; one HTTP call; no profile data needed.

## D-008 — Power state not retrievable
2026-11-06 · claude
**Decision:** `powerState` is declared with `retrievable: false`, `proactivelyReported: false`.
ReportState returns only `EndpointHealth.connectivity = OK`. TurnOff returns
`NOT_SUPPORTED_IN_CURRENT_MODE` (currentDeviceMode OTHER).
**Why:** WOA cannot know whether a PC is on; reporting a fake state would mislead users.

## D-009 — Push discovery changes from the setup page
2026-11-06 · claude
**Decision:** Adding/removing a computer sends `AddOrUpdateReport` / `DeleteReport` (best effort);
if it fails the page tells the user to say "Alexa, discover devices".
**Why:** Better UX; no extra cost.

## D-010 — Limits
2026-11-06 · claude
**Decision:** Max 20 computers per user; friendly name 1-64 chars, letters/digits/spaces only
(Alexa forbids punctuation); request body ≤ 2 KB.

## D-011 — Skill name "WOA: Wake On Alexa" (at risk)
2026-11-06 · user (name) / claude (risk)
**Decision:** Keep the user's chosen name for development. Fallback if certification objects:
"WOA - Wake on LAN".
**Why:** Amazon trademark guidelines discourage combining a third-party name with "Alexa".
**Source:** https://developer.amazon.com/en-US/alexa/branding/echo-guidelines/trademark-guidelines

## D-012 — Team workflow: Claude Code and OpenCode alternate
2026-11-19 · user + claude
**Decision:** Shared memory lives in the repo (`AGENTS.md`, `team/`). Each turn starts with
`tools/handoff.py start` and ends with a `team/LOG.md` entry, `STATUS.md` update and
`tools/handoff.py end`. Agents commit locally each turn; push only when the user asks.
**Why:** The user alternates requests between Claude Code and OpenCode; neither can read the
other's private memory or chat.

## D-013 — Deploy region: eu-north-1 (Stockholm) instead of eu-west-1 (to verify)
**Superseded by D-016:** the Alexa console rejected the Stockholm ARN.
2026-11-19 · claude (proposed, pending the T-17 test)
**Decision:** Deploy the stack in the user's AWS project Region **eu-north-1**. The code and
template are region-independent; only the `--region` flag and docs change.
**Why:** The user's AWS account is a "new AWS experience" project. Projects are assigned one
Region by contact country (Europe → eu-north-1) and a managed SCP (`RegionFloor`) denies other
Regions except us-east-1 and us-west-2. eu-west-1 is reachable only by upgrading to the Paid Plan
and activating advanced features, both irreversible (and it removes the spend limit).
Alexa docs map the Europe endpoint to Ireland but say a matching region only "reduces latency",
so a Stockholm Lambda should work; to be confirmed in T-17.
**Fallbacks, in order:** us-east-1 (allowed by the SCP; canonical North America region),
then advanced features + eu-west-1 (user's decision only).
**Sources:** https://docs.aws.amazon.com/accounts/latest/reference/project-regions.md ·
https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html ·
https://docs.aws.amazon.com/accounts/latest/reference/activate-advanced-features.md ·
https://developer.amazon.com/en-US/docs/alexaplus/smarthome/implement-your-addon.html

## D-014 — AWS access via `aws login` and the AWS Agent Toolkit
2026-11-19 · user
**Decision:** The AWS CLI uses profile `woa`, authenticated with `aws login` (browser, 12 h
credentials renewable for 90 days; no access keys). The AWS Agent Toolkit is installed for both
Claude Code and OpenCode (25 AWS skills, `aws-mcp` MCP server pointed at profile `woa`), with
automatic skill updates **off**. AWS rules from the toolkit are **not** added to this repo.
**Why:** The user chose it; `aws login` avoids long-lived IAM keys (supersedes the IAM user +
access key steps first written in USER_STEPS 1.1).
**Consequences:** Agents can act on the user's AWS project. Agents still ask before creating,
changing or deleting AWS resources, and never enter secrets on the user's behalf.

## D-015 — Developer account personal, family account as beta tester
2026-11-19 · user
**Decision:** The Amazon Developer account (skill owner and public author) is the user's personal
Amazon account, like AWS. The Echo devices are on the family Amazon account, which is invited as a
**beta tester** to use WOA before publication.
**Why:** Keeps the skill under the user's own name; unpublished skills only work for the developer
account and beta testers.
**Consequences:** Account linking and the setup page are used with the family account.

## D-016 — Unlock eu-west-1 with advanced features, protected by a cost guard
2026-11-19 · user (choice) + claude (guard design)
**Facts:** The Alexa console rejects a Lambda ARN in eu-north-1 ("not valid for any of the supported
regions"). The new-experience project's SCP denies Lambda/DynamoDB even read calls in us-east-1,
us-west-2 and eu-west-1. Alexa Smart Home needs Lambda in one of those.
**Decision:** The user upgrades the AWS project to the Paid Plan and activates advanced features
(both irreversible), then the RegionFloor SCP is extended to eu-west-1 and WOA is deployed there.
The user does not want to spend any money, so the stack includes a **cost guard**: an AWS Budget
(credits excluded) emails at the first cent and at forecast > 1 USD, and at `StopAtUsd` (0.5 USD)
publishes to SNS → `woa-killswitch` sets reserved concurrency 0 on `woa-skill` and `woa-web`.
`tools/deploy.sh` also deleted the SAM build artifacts after each deploy (stopped 2026-12-03: it
broke a CloudFormation rollback, see LOG; artifacts are now kept).
**Why:** The free plan would end on 2027-05-19 anyway; always-free Lambda/DynamoDB limits stay on
the Paid Plan; USD 100 credits absorb any cost first. No hard spending cap exists on the Paid Plan,
so the guard makes a card charge practically, not absolutely, impossible (budget data lags hours).
**Done:** Stockholm stack, retained table and SAM bucket deleted (2026-11-19).

## D-017 — Lambda memory 256 MB
2026-12-03 · claude
**Decision:** `MemorySize: 256` (was 128) for all functions; applied live with
`update-function-configuration` and in `template.yaml`.
**Why:** A cold TurnOn took 6.5 s at 128 MB (Alexa's limit is 8 s); Lambda CPU scales with memory.
Still far inside the always-free 400,000 GB-s/month.

## D-018 — Smart Home invoke permission
2026-12-03 · claude (fix made 2026-11-19)
**Decision:** The skill Lambda permission uses principal `alexa-connectedhome.amazon.com` with
`EventSourceToken = SkillId` (explicit `AWS::Lambda::Permission`), not SAM's `AlexaSkill` event.
**Why:** SAM's event grants `alexa-appkit.amazon.com` (custom skills); the console rejected the ARN
with "Please make sure that Alexa Smart Home is selected for the event source type".

## D-019 — Store name "WOA - Wake on LAN"
2026-12-03 · user
**Decision:** The public skill name in all three listings is **WOA - Wake on LAN** (supersedes
the name part of D-011). The project/repo keep the name "WOA: Wake On Alexa" internally;
the website, privacy policy and terms use the store name.
**Why:** Avoid a certification rejection for combining "Alexa" with a third-party name.

## D-020 — Owner reservation and usage limits for the public skill
2026-12-03 · user (requirement) + claude (design)
**Decision:** Before going public: the owner (family account) is never limited and keeps working
when costs rise; the first cost threshold (0.5 USD) switches WOA to owner-only mode instead of
stopping it, a second threshold (5 USD) stops everything. Non-owners: max 500 users, 300 wakes
per user per month, 100000 wakes per month in total (about a third of the always-free Lambda
allowance). Settings in DynamoDB `CONFIG/SETTINGS`; owner id never in the repo.
**Why:** The user asked for a guaranteed margin of about 100 wakes per month for their own
account, while everybody else's usage counts against the same AWS free tier.

## D-021 — Automatic data retention (daily job)
2026-12-18 · user (request) + claude
**Decision:** `woa-retention` (EventBridge cron 03:30 UTC) deletes (a) the Alexa authorization of users who enabled the skill
but added no computer within **30 days** of linking (`GRANT.linked_at`, reset on every AcceptGrant), and (b) accounts with
computers but no authorization for **90 days** (since the last computer was added). Owners are exempt. Grants created before
the job existed have no `linked_at`: the first run starts their clock, so nothing is deleted on day one.
**Why:** The owner asked for an automatic clean-up of users who never configure anything; it also implements GDPR data
minimisation. **Limit:** Alexa offers no API for a skill to disable itself on a user's account, so the skill stays enabled in
their Alexa app but holds no data; the setup page tells them to disable and re-enable it to link again.
**Dry run:** invoke the function with `{"dry_run": true}` to see counts without deleting.

## D-022 — Faster cold starts and more headroom
2026-12-18 · claude
**Decision:** Lambda memory 256 -> **1024 MB** (killswitch 256, retention 512); heavy imports and service construction moved
to the init phase (`prime()` at import; the Lambda client is created on the first TurnOn); DynamoDB capacity 5/5 -> **15/15**
(free tier allows 25/25); `max_users` 500 -> **2000** (DynamoDB `CONFIG/SETTINGS`, no redeploy).
**Why:** 43% of requests were cold starts taking ~3.3 s and one Discover took 8.6 s (Alexa's limit is 8 s). More memory means more
CPU. Free-tier impact: Lambda GB-seconds stay around 1-2% of 400,000 even with 50x the users.

## D-023 — "Turn off" is explained instead of faked
2026-12-18 · user + claude
**Decision:** TurnOff keeps returning NOT_SUPPORTED_IN_CURRENT_MODE (never pretend the PC was switched off). The limit is stated first
in the store description (EN/IT), on the home and setup pages, in the terms and in the Alexa device description
("Wake on LAN: turns the computer ON only ... Solo accensione.").
**Why:** 78 TurnOff commands (24% of all on/off commands) in 15 days got an error and users were confused.
