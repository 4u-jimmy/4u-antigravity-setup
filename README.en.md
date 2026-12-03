# Antigravity Setup

[简体中文](./README.md) | **English**

An open-source Agent Skill for **Google Antigravity installation, environment checks, and sign-in troubleshooting**. It gives an AI coding agent a repeatable checklist for checking local networking, the installed desktop app, Google account region settings, and Google AI subscription status.

The agent performs the checks available through its shell and browser tools, then reports which conditions are met and which need attention. Sign-in, identity verification, region-change submissions, and payments remain user actions.

## Install

Ask your agent:

```text
Install this skill: https://github.com/jimmypeng-ai/antigravity-setup
```

Or use the Skills CLI:

```bash
npx skills add jimmypeng-ai/antigravity-setup
```

The skill itself does not require an API key. Node.js is needed only for the optional `npx` installation method. You can also copy this repository's skill files into the skills directory supported by your agent.

## When to use it

- Setting up Google Antigravity on a new machine.
- Investigating `User location is not supported` during sign-in.
- Investigating a `Verify your account` verification prompt.
- Checking network egress, TUN routing, and whether the desktop app is installed.
- Reviewing Google account region and existing Google AI subscriptions before making changes.

Example requests after installation:

```text
Check my environment before I install Google Antigravity.
```

```text
Antigravity says "User location is not supported". Help me investigate.
```

```text
Run antigravity-setup and report which setup requirements need attention.
```

## What the workflow covers

1. **Deterministic local preflight (`scripts/preflight.py`):** Python 3 standard-library script checks OS, network egress (distinguishing sandboxed DNS from unsupported regions), TUN routes, desktop app location, and available browser tooling.
2. **Dual-engine browser state machine:**
   - **With `ego-browser`:** runs `scripts/ego_probe.mjs` to inspect login, Google Terms region, Google One plan, Payments profile country, and Google Developer Program benefits in one pass.
   - **Without `ego-browser` (default for most users):** uses the host's built-in `browser` sub-agent for `policies.google.com/terms`, `one.google.com/about/google-ai-plans/`, and `me.developers.google.com/benefits`, and launches allowlisted payment/checkout URLs in the user's system browser via `scripts/open_url.py` to avoid built-in payment-domain blocks.
   - **CLI-only hosts:** runs `scripts/preflight.py` and opens each official page step-by-step via `scripts/open_url.py`.
3. **Guided subscription & developer credits closure:** navigates directly to `one.google.com/about/google-ai-plans/` (Plus / Pro / Ultra 5x / Ultra 20x), re-verifies subscription status after checkout, and walks through claiming monthly developer credits at `me.developers.google.com/benefits`.

The repository also includes account-region change guidance. Availability and eligibility are determined by Google; the skill does not guarantee account approval, access, verification outcomes, or subscription benefits.

## Requirements and validation status

| Item | Details |
| --- | --- |
| Local runtime | Python 3.10+ standard library only (`scripts/preflight.py`, `scripts/open_url.py`). Unit tests pass via `python3 -m unittest discover -s tests -v`. |
| Browser | Dual-engine: `ego-browser` (optional enhanced mode) or host built-in `browser` sub-agent + system default browser fallback via `scripts/open_url.py` (allowlisted official Google/Antigravity hosts only). |
| macOS | End-to-end verified on both `ego-browser` and non-`ego-browser` paths. |
| Windows / Linux | Cross-platform Python preflight & URL opener included; real-device validation pending. |
| Network | Local egress detection requests `ipinfo.io`; browser checks and `open_url.py` only access official Google and Antigravity domains. |
| License | [MIT](./LICENSE) |

The workflow pauses when the user needs to sign in, complete verification, submit an account-region form, or make a payment. Review [SKILL.md](./SKILL.md) and the supporting references before installation.

## Feedback

If a check fails or a Google page changes, [open an issue](https://github.com/jimmypeng-ai/antigravity-setup/issues). Include your operating system, agent, the step that failed, and a redacted error message. Do not include passwords, session cookies, payment details, or verification codes.

This is an independent community project and is not affiliated with or endorsed by Google. Google Antigravity and other product names belong to their respective owners.
