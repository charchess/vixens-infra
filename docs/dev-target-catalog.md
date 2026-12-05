# Infra development target catalog

Infra extends the Core platform; it does not recreate the substrate or shared
Core contracts. The dev root remains intentionally absent until its selected
catalog has passed rendering, dependency and ownership checks.

## Core-owned exclusions

These components are deliberately absent from `argocd/overlays/dev` because
Core owns their controller or service contract in dev:

- **Kyverno:** admission controller and universal contract policies are
  `core-kyverno` and `core-kyverno-contracts`.
- **VictoriaMetrics:** the shared metrics backend is `core-victoria-metrics`.
- **Metrics Server:** planned Core primitive; it provides the Kubernetes
  resource-metrics API for all consumers.

An Infra Application must never manage the same Kubernetes identity as one of
these Core Applications.

## Infra candidate groups

### Deferred external integrations

These are not enabled in the first Infra root because they can act outside the
cluster or require separate credential contracts:

- `external-dns-unifi` and its secrets: writes UniFi DNS;
- `renovate`: acts against GitHub;
- `snmp-exporter`: needs bounded network targets and SNMP credentials.

### Deferred optional controllers

These remain Infra-owned but require a component-specific adoption decision:

- `keda` and `keda-http-addon`;
- `reloader`;
- `vpa`;
- `descheduler`.

### Operations and reporting

These consume Core contracts and can be introduced after their explicit
preconditions are demonstrated:

- `policy-reporter` consumes Kyverno reports and the Core metrics backend;
- `trivy` provides operational security scanning;
- `whoami` is a development HTTP acceptance fixture, not a shared platform
  primitive.

## Rules for the future infra-dev-root

1. Core creates the one `infra-dev-root` Application; Terraform never points
   directly at Infra.
2. Infra owns only its child `infra-*` Applications and never declares Perso
   or Fabric roots.
3. An Application is admitted only after its CRDs, namespace, secret contract,
   network egress and storage contract have been rendered and checked.
4. One Kubernetes identity has one active Argo owner. No adoption by prune or
   recreation is permitted.
5. CI/BOM resolves component dependencies; Kyverno remains a lightweight
   runtime manifest guard, initially in Audit mode.
