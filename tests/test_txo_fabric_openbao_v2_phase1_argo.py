from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "argocd/overlays/prod/apps/txo-fabric-openbao-v2-phase1.yaml"
ROOT_KUSTOMIZATION = ROOT / "argocd/overlays/prod/kustomization.yaml"
NAME = "txo-fabric-openbao-v2-phase1"


class OpenBaoFabricV2Phase1RetirementTest(unittest.TestCase):
    def test_stale_manual_application_declaration_is_absent(self):
        self.assertFalse(APP.exists(), "the retired v2 phase1 Application must not remain declared")

    def test_production_root_does_not_select_retired_v2_phase1(self):
        root = ROOT_KUSTOMIZATION.read_text()
        self.assertNotIn("apps/txo-fabric-openbao-v2-phase1.yaml", root)
        self.assertNotIn(NAME, root)

    def test_production_render_has_no_retired_v2_phase1_authority(self):
        rendered = subprocess.run(["kustomize", "build", "argocd/overlays/prod"], cwd=ROOT, text=True, capture_output=True, check=True).stdout
        self.assertNotIn(NAME, rendered)
        self.assertNotIn("openbao-fabric-v2-phase1", rendered)


    def test_exactly_one_canonical_fabric_application_is_selected_without_enabling_automation(self):
        canonical = ROOT / "argocd/overlays/prod/apps/txo-fabric.yaml"
        source = canonical.read_text()
        root = ROOT_KUSTOMIZATION.read_text()
        self.assertEqual(root.count("apps/txo-fabric.yaml"), 1)
        self.assertEqual(source.count("repoURL: https://github.com/charchess/vixens-fabric.git"), 1)
        self.assertIn("targetRevision: prod-stable", source)
        self.assertIn("path: apps/60-services/txo-fabric/overlays/prod", source)
        self.assertIn("namespace: txo-fabric-system", source)
        self.assertNotIn("syncPolicy:", source)
        self.assertNotIn("automated:", source)
        self.assertNotIn("prune:", source)
        self.assertNotIn("selfHeal:", source)


if __name__ == "__main__":
    unittest.main()
