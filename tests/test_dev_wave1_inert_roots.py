from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
OVERLAY_RELATIVE = Path("argocd/overlays/dev")
APPS_RELATIVE = OVERLAY_RELATIVE / "apps"
EXPECTED_ROOTS = {
    "perso-dev-root.yaml": {
        "name": "perso-dev-root",
        "domain": "perso",
        "source": "vixens-perso",
        "repo_url": "https://github.com/charchess/vixens-perso.git",
        "wave": "30",
    },
    "fabric-dev-root.yaml": {
        "name": "fabric-dev-root",
        "domain": "fabric",
        "source": "vixens-fabric",
        "repo_url": "https://github.com/charchess/vixens-fabric.git",
        "wave": "40",
    },
}


def load_yaml(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def expected_manifest(contract: dict) -> dict:
    return {
        "apiVersion": "argoproj.io/v1alpha1",
        "kind": "Application",
        "metadata": {
            "name": contract["name"],
            "namespace": "argocd",
            "labels": {
                "vixens.io/layer": "product",
                "vixens.io/domain": contract["domain"],
                "vixens.io/owner": "infra",
                "vixens.io/declared-by": "infra",
                "vixens.io/workload-source": contract["source"],
                "vixens.io/contract-version": "v1",
            },
            "annotations": {
                "argocd.argoproj.io/sync-wave": contract["wave"],
            },
        },
        "spec": {
            "project": "default",
            "source": {
                "repoURL": contract["repo_url"],
                "targetRevision": "main",
                "path": "argocd/overlays/dev",
            },
            "destination": {
                "server": "https://kubernetes.default.svc",
                "namespace": "argocd",
            },
            "syncPolicy": {
                "automated": {
                    "enabled": True,
                    "prune": True,
                    "selfHeal": True,
                },
                "syncOptions": ["ServerSideApply=true", "ServerSideDiff=true"],
            },
        },
    }


def make_valid_fixture(temporary: str) -> Path:
    fixture = Path(temporary) / "repository"
    shutil.copytree(ROOT / "argocd", fixture / "argocd")
    applications = fixture / APPS_RELATIVE
    for filename, contract in EXPECTED_ROOTS.items():
        with (applications / filename).open("w", encoding="utf-8") as handle:
            yaml.safe_dump(expected_manifest(contract), handle, sort_keys=False)
    return fixture


def assert_inert_roots(repository: Path) -> None:
    overlay = repository / OVERLAY_RELATIVE
    applications = overlay / "apps"
    kustomization = load_yaml(overlay / "kustomization.yaml")
    resources = kustomization.get("resources", [])

    for filename, contract in EXPECTED_ROOTS.items():
        manifest_path = applications / filename
        if not manifest_path.is_file():
            raise AssertionError(f"missing required inert root: {filename}")
        if any(Path(resource).name == filename for resource in resources):
            raise AssertionError(f"inert root is selected: {filename}")

        manifest = load_yaml(manifest_path)
        if manifest.get("apiVersion") != "argoproj.io/v1alpha1":
            raise AssertionError(f"unexpected apiVersion in {filename}")
        if manifest.get("kind") != "Application":
            raise AssertionError(f"unexpected kind in {filename}")

        metadata = manifest.get("metadata", {})
        labels = metadata.get("labels", {})
        annotations = metadata.get("annotations", {})
        if metadata.get("name") != contract["name"]:
            raise AssertionError(f"unexpected Application name in {filename}")
        if metadata.get("namespace") != "argocd":
            raise AssertionError(f"unexpected namespace in {filename}")
        expected_labels = {
            "vixens.io/layer": "product",
            "vixens.io/domain": contract["domain"],
            "vixens.io/owner": "infra",
            "vixens.io/declared-by": "infra",
            "vixens.io/workload-source": contract["source"],
            "vixens.io/contract-version": "v1",
        }
        for key, expected in expected_labels.items():
            if labels.get(key) != expected:
                raise AssertionError(f"unexpected {key} in {filename}")
        if annotations.get("argocd.argoproj.io/sync-wave") != contract["wave"]:
            raise AssertionError(f"unexpected sync wave in {filename}")

        spec = manifest.get("spec", {})
        source = spec.get("source", {})
        destination = spec.get("destination", {})
        expected_source = {
            "repoURL": contract["repo_url"],
            "targetRevision": "main",
            "path": "argocd/overlays/dev",
        }
        if {key: source.get(key) for key in expected_source} != expected_source:
            raise AssertionError(f"unexpected source contract in {filename}")
        if destination != {
            "server": "https://kubernetes.default.svc",
            "namespace": "argocd",
        }:
            raise AssertionError(f"unexpected destination in {filename}")

    rendered = subprocess.run(
        ["kustomize", "build", str(overlay)],
        cwd=repository,
        text=True,
        capture_output=True,
        check=True,
    ).stdout
    rendered_documents = [
        yaml.safe_load(document)
        for document in rendered.split("---\n")
        if document.strip()
    ]
    rendered_names = {
        document.get("metadata", {}).get("name")
        for document in rendered_documents
        if document.get("kind") == "Application"
    }
    forbidden_names = {contract["name"] for contract in EXPECTED_ROOTS.values()}
    overlap = rendered_names & forbidden_names
    if overlap:
        raise AssertionError(f"inert roots rendered unexpectedly: {sorted(overlap)}")


class DevWaveOneInertRootsTest(unittest.TestCase):
    def test_repository_declares_exactly_two_inert_project_roots(self) -> None:
        assert_inert_roots(ROOT)

    def test_missing_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = make_valid_fixture(temporary)
            (fixture / APPS_RELATIVE / "perso-dev-root.yaml").unlink()
            with self.assertRaisesRegex(AssertionError, "missing required inert root"):
                assert_inert_roots(fixture)

    def test_misnamed_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = make_valid_fixture(temporary)
            applications = fixture / APPS_RELATIVE
            (applications / "fabric-dev-root.yaml").rename(applications / "fabric-root.yaml")
            with self.assertRaisesRegex(AssertionError, "missing required inert root"):
                assert_inert_roots(fixture)

    def test_selected_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fixture = make_valid_fixture(temporary)
            kustomization_path = fixture / OVERLAY_RELATIVE / "kustomization.yaml"
            kustomization = load_yaml(kustomization_path)
            kustomization["resources"].append("apps/perso-dev-root.yaml")
            with kustomization_path.open("w", encoding="utf-8") as handle:
                yaml.safe_dump(kustomization, handle, sort_keys=False)
            with self.assertRaisesRegex(AssertionError, "inert root is selected"):
                assert_inert_roots(fixture)


if __name__ == "__main__":
    unittest.main()
