# OpenBao enrollment controller — source preparation

This component is a generic, fail-closed issuer core for Kubernetes workloads that need a narrowly scoped OpenBao token. It is deliberately **not deployed** from this repository: `vixens-infra` has no independent Argo deployment authority.

## Current scope

The implemented core validates a token-free `ConfigMap` request against controller-only profiles. The profile fixes the request identity, target ServiceAccount, target Secret, dedicated OpenBao token role, TTL, and rotation window. Request content can never choose an OpenBao policy, token role, endpoint, path, output namespace, or output Secret.

The follow-up reconciliation adapter must not be activated until all of these exist:

1. Admission and RBAC proving that only the dedicated requester can change an enrolled request;
2. a controller-only bootstrap credential scoped to exact dedicated token-role endpoints and exact revoke prefixes;
3. a dedicated OpenBao token role per profile, with no shared role;
4. encrypted Kubernetes Secret storage and explicit consumer Secret RBAC;
5. a reviewed Argo/orchestrator handoff.

`ConfigMap` labels are not proof of author identity. The controller must fail closed until the protected mapping and admission controls are installed.

## Local validation

```bash
PYTHONPATH=src python3 -m unittest discover -v -s tests
PYTHONPATH=src python3 -m compileall -q src
```

The Dockerfile pins its Python base image by digest and runs as an unprivileged numeric user. CI builds the image; no registry publishing is enabled in this source-preparation phase.
