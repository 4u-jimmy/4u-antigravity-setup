#!/usr/bin/env python3
"""Unit tests for scripts/preflight.py and scripts/open_url.py."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent


def load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


preflight = load_module("preflight", "scripts/preflight.py")
open_url = load_module("open_url", "scripts/open_url.py")


class PreflightTests(unittest.TestCase):
    def test_parse_tun_routes_unix_detects_utun(self) -> None:
        sample = """
Destination        Gateway            Flags               Netif Expire
default            192.168.1.1        UGScg                 en0
0/1                198.18.0.1         UGSc                utun4
128.0/1            198.18.0.1         UGSc                utun4
"""
        routes = preflight.parse_tun_routes_unix(sample)
        self.assertEqual(len(routes), 2)
        self.assertTrue(any("utun4" in r for r in routes))

    def test_parse_tun_routes_unix_ignores_regular_en0_only(self) -> None:
        sample = """
Destination        Gateway            Flags               Netif Expire
default            192.168.1.1        UGScg                 en0
127.0.0.1          127.0.0.1          UH                    lo0
"""
        self.assertEqual(preflight.parse_tun_routes_unix(sample), [])

    def test_check_antigravity_app_darwin_desktop_warns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            desktop_app = fake_home / "Desktop" / "Antigravity.app"
            desktop_app.mkdir(parents=True)
            with mock.patch.object(Path, "exists", autospec=True) as mock_exists:
                mock_exists.side_effect = lambda p: p == desktop_app
                result = preflight.check_antigravity_app(system="Darwin", home=fake_home)
                self.assertEqual(result["status"], "warn")
                self.assertEqual(result["action"], "move_to_applications")

    def test_check_browser_engine_fallback_without_ego(self) -> None:
        with mock.patch("shutil.which", return_value=None):
            result = preflight.check_browser_engine(system="Darwin")
            self.assertEqual(result["engine"], "builtin-browser-or-system")
            self.assertFalse(result["supports_payments_page"])

    def test_check_browser_engine_detects_ego(self) -> None:
        with mock.patch("shutil.which", return_value="/usr/local/bin/ego-browser"):
            result = preflight.check_browser_engine(system="Darwin")
            self.assertEqual(result["engine"], "ego-browser")
            self.assertTrue(result["supports_payments_page"])

    def test_check_egress_ip_flags_sandbox_dns_separately(self) -> None:
        err = preflight.urllib.error.URLError("nodename nor servname provided, or not known")
        with mock.patch("urllib.request.urlopen", side_effect=err):
            result = preflight.check_egress_ip()
            self.assertEqual(result["status"], "unknown_sandbox_or_offline")


class OpenUrlTests(unittest.TestCase):
    def test_resolve_preset_key(self) -> None:
        self.assertEqual(
            open_url.resolve_target("ai_plans"),
            "https://one.google.com/about/google-ai-plans/",
        )
        self.assertEqual(
            open_url.resolve_target("dev_benefits"),
            "https://me.developers.google.com/benefits",
        )

    def test_rejects_unlisted_host_or_http(self) -> None:
        with self.assertRaises(ValueError):
            open_url.resolve_target("https://evil.example.com/phish")
        with self.assertRaises(ValueError):
            open_url.resolve_target("http://one.google.com")


if __name__ == "__main__":
    unittest.main()
