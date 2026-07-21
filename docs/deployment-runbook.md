# Deployment runbook

## Phase 0 — design approval

- Confirm OpenShift 4.22 supportability and bare-metal platform status.
- Confirm the pod CIDRs, VTEP CIDRs, ASNs, VNI, route target, and MTU.
- Confirm the DCI failure model and encryption requirement.
- Confirm the database RPO/RTO and native replication mode.

## Phase 1 — prepare RHACM

1. Import both managed clusters.
2. Confirm membership in the `global` ManagedClusterSet.
3. Apply the required cluster labels.
4. Install OpenShift GitOps on the hub.
5. Update this repository's URL placeholders.

## Phase 2 — prepare Git

1. Edit inventory.
2. Run `make render`.
3. Run `make check`.
4. Review the generated manifests in `sites/`.
5. Commit and push.

## Phase 3 — bootstrap

Apply `bootstrap/root-application.yaml` to the hub. Confirm the root application becomes healthy and synced.

## Phase 4 — common policies

Confirm these RHACM policies are compliant on both clusters:

```bash
oc get policy -n openshift-gitops
```

On each managed cluster confirm:

```bash
oc get subscription -n openshift-nmstate
oc get nmstate nmstate
oc get pods -n openshift-nmstate
oc get network.operator.openshift.io cluster -o yaml
oc get pods -n openshift-frr-k8s
```

## Phase 5 — site applications

Confirm one Argo CD application exists for each site and is targeted at the expected cluster. Verify no application targets `local-cluster` by mistake.

## Phase 6 — network acceptance

Follow `validation-and-acceptance.md`. Do not deploy the production database until the EVPN route table, MTU, failure convergence, and throughput tests pass.
