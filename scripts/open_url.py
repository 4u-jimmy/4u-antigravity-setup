#!/usr/bin/env python3
"""Open an allowlisted official Antigravity/Google URL in the user's default browser.

Used as a safe fallback for payment/checkout pages when ego-browser is unavailable
and the host's built-in browser blocks payment domains, or on CLI-only hosts.
"""

from __future__ import annotations

import argparse
import sys
import webbrowser
from urllib.parse import urlparse

PRESET_URLS: dict[str, str] = {
    "download": "https://antigravity.google",
    "terms": "https://policies.google.com/terms",
    "country_form": "https://policies.google.com/country-association-form",
    "one_home": "https://one.google.com",
    "ai_plans": "https://one.google.com/about/google-ai-plans/",
    "payments_settings": "https://payments.google.com/gp/w/home/settings",
    "payments_home": "https://payments.google.com",
    "connections": "https://myaccount.google.com/connections",
    "cloud_console": "https://console.cloud.google.com",
    "dev_join": "https://me.developers.google.com/u/me",
    "dev_benefits": "https://me.developers.google.com/benefits",
    "billing_redeem": "https://console.cloud.google.com/billing/redeem",
}

ALLOWED_HOSTS = {
    "antigravity.google",
    "policies.google.com",
    "one.google.com",
    "payments.google.com",
    "myaccount.google.com",
    "console.cloud.google.com",
    "developers.google.com",
    "me.developers.google.com",
    "accounts.google.com",
}


def resolve_target(target: str) -> str:
    if target in PRESET_URLS:
        return PRESET_URLS[target]
    parsed = urlparse(target)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(
            f"Target must be a preset key ({', '.join(sorted(PRESET_URLS))}) "
            f"or an HTTPS URL on an official Google/Antigravity host."
        )
    return target


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Open an allowlisted official Antigravity/Google URL in the system browser."
    )
    parser.add_argument(
        "target",
        help=f"Preset key ({', '.join(sorted(PRESET_URLS))}) or allowlisted HTTPS URL.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve and validate the URL without opening a browser.",
    )
    args = parser.parse_args()

    try:
        url = resolve_target(args.target)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    if args.dry_run:
        print(url)
        return 0

    opened = webbrowser.open(url, new=2)
    print(f"OPENED={opened} URL={url}")
    return 0 if opened else 1


if __name__ == "__main__":
    sys.exit(main())
