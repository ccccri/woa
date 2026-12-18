# Compliance notes (privacy, accessibility, Amazon policy)

Self-assessment by the maintainer's agent, 2026-12-18. Not legal advice. Re-check when data or features change.
The public texts are `docs/privacy.html`, `docs/terms.html`, `docs/accessibility.html` (EN + IT).

## 1. Personal data (GDPR) — record of processing

WOA is live with real, unknown users (EU, mostly Italy), so GDPR applies. Controller: the developer
(GitHub user `ccccri`), an individual acting outside a company. Processors: Amazon Web Services (hosting,
eu-west-1 Ireland), Amazon (Alexa / Login with Amazon, own role as controller of its own processing).

| Data | Purpose | Legal basis | Where | Retention |
| --- | --- | --- | --- | --- |
| Amazon user ID (`profile:user_id`, pseudonymous) | identify the account | art. 6.1.b | DynamoDB | until deletion; unlinked accounts 90 days |
| Computer name, MAC address | wake the computer | 6.1.b | DynamoDB | same |
| Alexa grant tokens (access/refresh) | send wake events, update devices | 6.1.b | DynamoDB | until deletion or skill disabled; linked-without-computer 30 days |
| Monthly wake counters, total user count | fair use / free-tier limits | 6.1.f | DynamoDB | TTL ~70 days |
| Token cache (SHA-256 of token -> user ID) | avoid repeated Amazon calls | 6.1.f | DynamoDB | TTL a few hours |
| Server logs (no tokens/MAC/user IDs) | operations, security | 6.1.f | CloudWatch | 14 days |

- No special categories, no profiling, no sale or sharing, no analytics/ads/cookies/external fonts.
- Data stays in the EU (Ireland). Amazon's own processing for Alexa/LWA may be outside the EU (stated in the policy).
- Rights: access/portability = "Download my data" (setup page); erasure = "Delete all my data"; rectification = remove and re-add;
  objection/restriction/complaint (Garante) described in the policy. Requests arrive as GitHub issues ("privacy request").
- Retention job (`src/woa/retention.py`, daily 03:30 UTC): see D-021.
- DPIA: not required (small scale, no systematic monitoring, no special data). Breach: notify the Garante within 72 h if
  there is a risk, and affected users via the setup page/GitHub.
- Security: DynamoDB encrypted at rest, HTTPS everywhere, least-privilege IAM, tokens never logged, owner-only AWS access.

### Known gaps (owner decision needed)
- The policy names the controller by GitHub handle only. Art. 13 expects the **name and a contact email**. Publishing a real
  name/email is the owner's choice (it becomes public): when decided, add it to the "Who is responsible" section (EN + IT).
- Amazon's own privacy notice governs the data Amazon handles; the policy links to the behaviour, not to a DPA (AWS DPA applies automatically).

## 2. Cookies / ePrivacy
No cookies. `sessionStorage` (sign-in token, cleared with the tab) and `localStorage` (language) are strictly functional.
The setup page loads Amazon's Login with Amazon script (disclosed). No consent banner needed. GitHub Pages sees visitor IPs (disclosed).

## 3. Accessibility
- Target: WCAG 2.1 AA (also checked against the 2.2 AA tag set). The EU Accessibility Act (in force since 2025-06-28, Italy: D.Lgs. 82/2022)
  covers specific services and exempts microenterprises; Legge Stanca covers public bodies. A free hobby skill is outside both, but
  the site follows AA anyway and publishes `docs/accessibility.html`.
- Checked 2026-12-18: axe-core 4.10 (tags wcag2a/2aa/21a/21aa/22aa/best-practice) on all 5 pages in EN and IT: 0 violations;
  contrast ratios computed for both themes (all text >= 4.5:1, controls >= 3:1); keyboard operable, skip link, focus outline,
  aria-live messages, labelled forms, `lang` declared, rem units, 44 px targets, dark/light via `prefers-color-scheme`,
  reduced-motion respected, no external fonts.
- Re-run the audit after UI changes (see CONTEXT "Accessibility audit").

## 4. Amazon Alexa policy
- Privacy policy and terms URLs set on every locale. "Collects personal information" declared **Yes** (user ID, MAC addresses).
- Not child-directed, no purchases, no ads; export compliance ticked.
- Skill name avoids combining a third-party name with the Alexa mark; trademark disclaimer is in the terms.
- Smart Home requirements: Discovery, AcceptGrant, ReportState implemented; TurnOff returns NOT_SUPPORTED_IN_CURRENT_MODE and the
  listing, site and device description say "turn on only".
- A skill cannot disable itself on a user's account (no Alexa API for that). Retention removes only WOA's own data.
