import json
import unittest

from openbao_enrollment_controller.validation import EnrollmentProfile, ValidationError, validate_request


PROFILE = EnrollmentProfile(
    name="app-example",
    request_namespace="app-example",
    request_name="openbao-enrollment-example",
    service_account_name="app-example",
    secret_name="openbao-credentials",
    token_role="enroll-app-example",
    token_ttl_seconds=900,
    rotate_before_seconds=180,
)


def request(**overrides):
    body = {
        "apiVersion": "enrollment.openbao.io/v1",
        "kind": "OpenBaoEnrollmentRequest",
        "profile": "app-example",
        "target": {"serviceAccountName": "app-example", "secretName": "openbao-credentials"},
        "rotation": {"generation": 1},
    }
    body.update(overrides)
    return {
        "metadata": {
            "namespace": "app-example", "name": "openbao-enrollment-example",
            "labels": {"enrollment.openbao.io/request": "true", "enrollment.openbao.io/version": "v1"},
        },
        "data": {"request.json": json.dumps(body)},
    }


class ValidationTest(unittest.TestCase):
    def test_accepts_exact_protected_mapping(self):
        result = validate_request(request(), {PROFILE.name: PROFILE})
        self.assertEqual(result.rotation_generation, 1)

    def test_rejects_arbitrary_token_role_and_secret_target(self):
        bad = request(target={"serviceAccountName": "app-example", "secretName": "admin-token"})
        with self.assertRaises(ValidationError):
            validate_request(bad, {PROFILE.name: PROFILE})

    def test_rejects_extra_request_fields(self):
        bad = request()
        parsed = json.loads(bad["data"]["request.json"])
        parsed["tokenRole"] = "root"
        bad["data"]["request.json"] = json.dumps(parsed)
        with self.assertRaises(ValidationError):
            validate_request(bad, {PROFILE.name: PROFILE})

    def test_rejects_non_monotonic_shape(self):
        with self.assertRaises(ValidationError):
            validate_request(request(rotation={"generation": False}), {PROFILE.name: PROFILE})


if __name__ == "__main__":
    unittest.main()
