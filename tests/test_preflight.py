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

    def test_check_ipv6_egress_detects_unsupported_region_leak(self) -> None:
        ipv4 = {"status": "pass", "country": "US"}
        payload = {"ip": "240e:3b7:1234::1", "country": "CN", "city": "Shanghai", "region": "Shanghai"}
        with mock.patch.object(preflight, "_fetch_ipinfo", return_value=(payload, None, False)):
            result = preflight.check_ipv6_egress(ipv4_report=ipv4)
            self.assertEqual(result["status"], "fail")
            self.assertTrue(result["country_mismatch"])
            self.assertEqual(result["country"], "CN")

    def test_check_ipv6_egress_warns_on_supported_country_mismatch(self) -> None:
        ipv4 = {"status": "pass", "country": "US"}
        payload = {"ip": "2406:da14:1d4a::1", "country": "JP", "city": "Tokyo", "region": "Tokyo"}
        with mock.patch.object(preflight, "_fetch_ipinfo", return_value=(payload, None, False)):
            result = preflight.check_ipv6_egress(ipv4_report=ipv4)
            self.assertEqual(result["status"], "warn")
            self.assertTrue(result["country_mismatch"])

    def test_check_ipv6_egress_handles_unavailable_gracefully(self) -> None:
        ipv4 = {"status": "pass", "country": "US"}
        with mock.patch.object(preflight, "_fetch_ipinfo", return_value=(None, "timed out", False)):
            result = preflight.check_ipv6_egress(ipv4_report=ipv4)
            self.assertEqual(result["status"], "unavailable")

    def test_check_ipv6_egress_ignores_non_ipv6_response(self) -> None:
        ipv4 = {"status": "pass", "country": "US"}
        payload = {"ip": "1.2.3.4", "country": "US"}
        with mock.patch.object(preflight, "_fetch_ipinfo", return_value=(payload, None, False)):
            result = preflight.check_ipv6_egress(ipv4_report=ipv4)
            self.assertEqual(result["status"], "unavailable")

    def test_check_env_overrides_warns_and_redacts_proxy_credentials(self) -> None:
        fake_env = {
            "ANTIGRAVITY_ENDPOINT": "https://custom.internal/v1",
            "HTTPS_PROXY": "http://alice:supersecret@127.0.0.1:7890",
        }
        result = preflight.check_env_overrides(environ=fake_env)
        self.assertEqual(result["status"], "warn")
        self.assertIn("ANTIGRAVITY_ENDPOINT", result["endpoint_overrides"])
        self.assertEqual(result["proxy_vars"]["HTTPS_PROXY"], "http://***@127.0.0.1:7890")
        self.assertNotIn("supersecret", result["proxy_vars"]["HTTPS_PROXY"])

    def test_check_local_caches_detects_existing_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake_home = Path(tmp)
            gemini_dir = fake_home / ".gemini"
            gemini_dir.mkdir()
            result = preflight.check_local_caches(system="Linux", home=fake_home)
            self.assertEqual(result["existing_paths"], [str(gemini_dir)])

    def test_redact_report_masks_ips_and_home_paths(self) -> None:
        sample = {
            "version": "0.3.0",
            "os": {"system": "Darwin", "release": "24.5.0", "machine": "arm64"},
            "egress_ip": {"status": "pass", "country": "US", "ip": "203.0.113.42"},
            "egress_ipv6": {"status": "warn", "country": "JP", "ip": "2001:db8:abcd:1234::1"},
            "antigravity_app": {"status": "pass", "path": "/Users/alice/Applications/Antigravity.app"},
            "browser": {"engine": "ego-browser", "ego_browser_path": "/Users/alice/.local/bin/ego-browser"},
            "local_caches": {
                "existing_paths": ["/Users/alice/.gemini"],
                "checked_paths": ["/Users/alice/.gemini"],
            },
        }
        redacted = preflight.redact_report(sample, home_str="/Users/alice")
        self.assertEqual(redacted["egress_ip"]["ip"], "203.0.*.*")
        self.assertEqual(redacted["egress_ipv6"]["ip"], "2001:0db8::*")
        self.assertEqual(redacted["antigravity_app"]["path"], "~/Applications/Antigravity.app")
        self.assertEqual(redacted["browser"]["ego_browser_path"], "~/.local/bin/ego-browser")
        self.assertEqual(redacted["local_caches"]["existing_paths"], ["~/.gemini"])

    def test_format_markdown_supports_zh_and_en(self) -> None:
        report = {
            "version": "0.3.0",
            "os": {"system": "Linux", "release": "6.8", "machine": "x86_64"},
            "egress_ip": {"status": "pass", "country": "US", "city": "Los Angeles", "region": "California"},
            "egress_ipv6": {"status": "fail", "country": "CN", "city": "Shanghai", "region": "Shanghai"},
            "tun": {"status": "fail", "routes": []},
            "antigravity_app": {"status": "fail", "path": None},
            "env_overrides": {
                "status": "warn",
                "endpoint_overrides": {"CLOUDCODE_API_ENDPOINT": "https://old.example"},
                "proxy_vars": {"HTTPS_PROXY": "http://127.0.0.1:7890"},
            },
            "local_caches": {"existing_paths": ["~/.gemini"]},
            "browser": {"engine": "builtin-browser-or-system", "ego_browser_path": None},
        }
        zh_md = preflight.format_markdown(report, lang="zh")
        en_md = preflight.format_markdown(report, lang="en")
        self.assertIn("FAILED_PRECONDITION", zh_md)
        self.assertIn("CLOUDCODE_API_ENDPOINT", zh_md)
        self.assertIn("Local Preflight Report", en_md)
        self.assertIn("FAILED_PRECONDITION", en_md)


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
