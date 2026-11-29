from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROD = ROOT / "argocd/overlays/prod"
ROOT_KUSTOMIZATION = PROD / "kustomization.yaml"
INERT_ROOTS = {
    "fabric-prod-root.yaml": "https://github.com/charchess/vixens-fabric.git",
    "perso-prod-root.yaml": "https://github.com/charchess/vixens-perso.git",
}

class InfraRootTopologyPreparationTest(unittest.TestCase):
    def test_inert_child_roots_match_the_live_root_identities_but_are_not_selected(self):
        root = ROOT_KUSTOMIZATION.read_text()
        for filename, repo in INERT_ROOTS.items():
            source = (PROD / "apps" / filename).read_text()
            self.assertIn(f"name: {filename.removesuffix('.yaml')}", source)
            self.assertIn(f"repoURL: {repo}", source)
            self.assertIn("targetRevision: prod-stable", source)
            self.assertIn("path: argocd/overlays/prod", source)
            self.assertIn("namespace: argocd", source)
            self.assertNotIn(f"apps/{filename}", root)

    def test_legacy_and_direct_fabric_child_sources_are_absent_from_the_infra_root(self):
        self.assertFalse((PROD / "apps/txo-fabric-openbao-v2-phase1.yaml").exists())
        self.assertFalse((PROD / "apps/txo-fabric.yaml").exists())
        root = ROOT_KUSTOMIZATION.read_text()
        self.assertNotIn("txo-fabric-openbao-v2-phase1", root)
        self.assertNotIn("apps/txo-fabric.yaml", root)

    def test_render_does_not_activate_inert_child_roots_or_legacy_v2(self):
        rendered = subprocess.run(["kustomize", "build", str(PROD)], text=True, capture_output=True, check=True).stdout
        for name in ("fabric-prod-root", "perso-prod-root", "txo-fabric-openbao-v2-phase1", "txo-fabric"):
            self.assertNotIn(f"name: {name}", rendered)

if __name__ == "__main__":
    unittest.main()
