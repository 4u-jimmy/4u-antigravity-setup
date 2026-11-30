# 4u Antigravity Setup

[简体中文](./README.md) | **English**

An open-source Agent Skill for **Google Antigravity installation, environment checks, and sign-in troubleshooting**. It gives an AI coding agent a repeatable checklist for checking local networking, the installed desktop app, Google account region settings, and Google AI subscription status.

The agent performs the checks available through its shell and browser tools, then reports which conditions are met and which need attention. Sign-in, identity verification, region-change submissions, and payments remain user actions.

## Install

Ask your agent:

```text
Install this skill: https://github.com/4u-jimmy/4u-antigravity-setup
```

Or use the Skills CLI:

```bash
npx skills add 4u-jimmy/4u-antigravity-setup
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

1. **Local checks:** operating system, network egress, TUN routes, app location, and available browser tooling.
2. **Account checks:** Google Terms region, subscription status, and payment-profile checks where the host's browser permits them.
3. **A consolidated report:** the checks that passed, the checks that need attention, and the relevant next action.
4. **Guided follow-up:** installation, sign-in troubleshooting, account-region review, and subscription guidance.

The repository also includes account-region change guidance. Availability and eligibility are determined by Google; the skill does not guarantee account approval, access, verification outcomes, or subscription benefits.

## Requirements and validation status

| Item | Details |
| --- | --- |
| Host agent | Must support Agent Skills, shell commands, and suitable browser tools. Support for the skill format alone is not enough to run every check. |
| Browser | The bundled instructions target `ego-browser` or Antigravity's built-in `browser` sub-agent. Other hosts require adaptation and validation. Login state and payment-page access depend on the host. |
| macOS | End-to-end testing is reported in the project documentation. |
| Windows | Diagnostic commands are included; validation on real devices is pending. |
| Linux | Experimental: some commands and app paths still need adaptation. A complete Linux setup workflow has not been validated. |
| Network | Local egress detection requests `ipinfo.io`; account checks use the Google pages documented in the skill. |
| License | [MIT](./LICENSE) |

The workflow pauses when the user needs to sign in, complete verification, submit an account-region form, or make a payment. Review [SKILL.md](./SKILL.md) and the supporting references before installation.

## Feedback

If a check fails or a Google page changes, [open an issue](https://github.com/4u-jimmy/4u-antigravity-setup/issues). Include your operating system, agent, the step that failed, and a redacted error message. Do not include passwords, session cookies, payment details, or verification codes.

This is an independent community project and is not affiliated with or endorsed by Google. Google Antigravity and other product names belong to their respective owners.
