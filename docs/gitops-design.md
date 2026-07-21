# GitOps and RHACM design

![GitOps control flow](diagrams/02-gitops-control-flow.svg)

## Cluster selection

The hub expects these labels on RHACM `ManagedCluster` objects:

```text
telco.redhat.com/dr-group=db-evpn
telco.redhat.com/site=site-a | site-b
```

Three `Placement` resources are used:

- `evpn-two-site`: selects both clusters for common policies and GitOps registration.
- `evpn-site-a`: selects exactly one Site A cluster.
- `evpn-site-b`: selects exactly one Site B cluster.

## GitOpsCluster

`GitOpsCluster` registers the clusters selected by `evpn-two-site` with the OpenShift GitOps instance on the hub. This repository uses the centralized push model: the hub Argo CD controller reads Git and applies manifests directly to registered managed clusters.

## ApplicationSets

Two ApplicationSets use the ACM `clusterDecisionResource` generator:

- Site A points to `sites/site-a`.
- Site B points to `sites/site-b`.

Using two ApplicationSets makes site-specific values explicit and avoids hidden templating based on cluster name.

## Governance policies

Common, partial configuration of existing singleton/operator resources is handled through RHACM `ConfigurationPolicy` objects:

- install and instantiate Kubernetes NMState;
- enable FRR route advertisements, local gateway routing, and global forwarding in the CNO `Network` object.

This avoids having Argo CD own the complete singleton `Network` specification and preserves unrelated installation-specific fields.

## Change control

1. Change inventory.
2. Render manifests.
3. Run repository validation.
4. Review route impact and rollback plan.
5. Merge.
6. Argo CD reconciles automatically.

For production, protect `main`, require signed commits, require CODEOWNERS approval, and run `make check` in CI.
