from datetime import datetime, timedelta, timezone
import unittest

from openbao_enrollment_controller.reconcile import Action, plan_reconciliation
from test_validation import PROFILE, request


NOW = datetime(2026, 12, 15, 14, 0, tzinfo=timezone.utc)


def owned_secret(*, generation="1", expires=NOW + timedelta(minutes=10), uid="request-uid"):
    return {
        "metadata": {
            "labels": {"enrollment.openbao.io/managed": "true"},
            "annotations": {
                "enrollment.openbao.io/request-uid": uid,
                "enrollment.openbao.io/rotation-generation": generation,
                "enrollment.openbao.io/expires-at": expires.isoformat().replace("+00:00", "Z"),
            },
        }
    }


class ReconcilePlanTest(unittest.TestCase):
    def setUp(self):
        self.configmap = request()
        self.configmap["metadata"]["uid"] = "request-uid"
        self.profiles = {PROFILE.name: PROFILE}

    def test_issues_only_when_target_secret_is_absent(self):
        self.assertEqual(plan_reconciliation(self.configmap, None, self.profiles, NOW).action, Action.ISSUE)

    def test_never_overwrites_unmanaged_secret(self):
        secret = {"metadata": {"labels": {}, "annotations": {}}}
        self.assertEqual(plan_reconciliation(self.configmap, secret, self.profiles, NOW).action, Action.DENY)

    def test_rotates_on_generation_or_expiry(self):
        self.assertEqual(plan_reconciliation(self.configmap, owned_secret(generation="2"), self.profiles, NOW).action, Action.ROTATE)
        near = NOW + timedelta(seconds=PROFILE.rotate_before_seconds)
        self.assertEqual(plan_reconciliation(self.configmap, owned_secret(expires=near), self.profiles, NOW).action, Action.ROTATE)

    def test_noop_for_current_owned_secret(self):
        self.assertEqual(plan_reconciliation(self.configmap, owned_secret(), self.profiles, NOW).action, Action.NOOP)

    def test_deletion_requires_revocation(self):
        self.configmap["metadata"]["deletionTimestamp"] = "2026-12-15T14:00:00Z"
        self.assertEqual(plan_reconciliation(self.configmap, owned_secret(), self.profiles, NOW).action, Action.REVOKE)


if __name__ == "__main__":
    unittest.main()
