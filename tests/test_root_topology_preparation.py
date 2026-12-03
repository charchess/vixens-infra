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

    def test_v2_retirement_is_out_of_scope_for_the_inert_root_preparation(self):
        self.assertTrue((PROD / "apps/txo-fabric-openbao-v2-phase1.yaml").exists())
        self.assertIn("apps/txo-fabric-openbao-v2-phase1.yaml", ROOT_KUSTOMIZATION.read_text())

    def test_render_does_not_activate_inert_child_roots_or_the_direct_txo_source(self):
        rendered = subprocess.run(["kustomize", "build", str(PROD)], text=True, capture_output=True, check=True).stdout
        for name in ("fabric-prod-root", "perso-prod-root", "txo-fabric"):
            self.assertNotIn(f"  name: {name}\n", rendered)

if __name__ == "__main__":
    unittest.main()
