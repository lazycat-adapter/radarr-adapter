"""Contract tests for radarr-adapter (cloud.lazycat.app.radarr)."""

from pathlib import Path
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]


class AdapterContractTest(unittest.TestCase):
    def test_required_files_exist(self) -> None:
        required = ['package.yml', 'lzc-manifest.yml', 'lzc-build.yml', 'lazycat-action.yml', 'icon.png']
        for rel in required:
            self.assertTrue((ROOT / rel).is_file(), f"missing {rel}")

    def test_package_and_action_config(self) -> None:
        pkg = yaml.safe_load((ROOT / "package.yml").read_text(encoding="utf-8"))
        self.assertEqual(pkg.get("package"), 'cloud.lazycat.app.radarr')
        self.assertTrue(pkg.get("version"))

        cfg = yaml.safe_load((ROOT / "lazycat-action.yml").read_text(encoding="utf-8"))
        self.assertEqual(cfg.get("version"), 2)
        self.assertEqual(cfg["build"]["compat_check"], "strict")
        self.assertEqual(cfg["images"][0]["service"], 'server')
        self.assertEqual(cfg["images"][0]["delivery"]["mode"], "lazycat")
        self.assertFalse(cfg["stores"]["official"]["create_if_missing"])

    def test_manifest_upgrade_compatibility(self) -> None:
        cfg = yaml.safe_load((ROOT / "lazycat-action.yml").read_text(encoding="utf-8"))
        mf = yaml.safe_load((ROOT / "lzc-manifest.yml").read_text(encoding="utf-8"))
        app = mf.get("application", {})
        self.assertEqual(app.get("subdomain"), 'radarr')
        self.assertEqual(bool(app.get("multi_instance", False)), False)
        self.assertNotIn("routes", app)
        upstreams = app.get("upstreams") or []
        self.assertTrue(
            any(
                u.get("location") == "/"
                and u.get("backend") == "http://server:7878"
                and u.get("disable_trim_location") is True
                and u.get("use_backend_host") is False
                for u in upstreams
            ),
            f"expected upstream preserving Host header, got {upstreams!r}",
        )
        svc = mf.get("services", {}).get('server')
        self.assertIsNotNone(svc, "expected service server")
        self.assertEqual(svc.get("binds") or [], ['/lzcapp/run/mnt/home:/data', '/lzcapp/var/conf:/config'])
        self.assertIn(
            "RADARR__SERVER__ALLOWEDHOSTS={{ .S.AppDomain }},*.{{ .S.BoxDomain }},server,*.lzcapp",
            svc.get("environment") or [],
        )
        self.assertTrue(mf.get("ext_config", {}).get("enable_document_access") is True)


if __name__ == "__main__":
    unittest.main()
