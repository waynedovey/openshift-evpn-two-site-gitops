# OpenShift 4.22 Two-Site EVPN-BGP GitOps Reference

A production-oriented reference repository for deploying a dedicated **Layer 3 primary ClusterUserDefinedNetwork** over **BGP EVPN** to two six-node OpenShift 4.22 clusters. The design uses **RHACM Placement + GitOpsCluster** to select and register the two managed clusters, **OpenShift GitOps / Argo CD ApplicationSets** to apply site-specific resources, and **RHACM Governance policies** to install Kubernetes NMState and enable the Cluster Network Operator prerequisites.

> **Important:** This is an implementation scaffold, not a substitute for a Red Hat supportability review or a fabric-vendor low-level design. Replace all example hostnames, addresses, ASNs, repository URLs, and route targets. Validate the resulting manifests in a non-production environment before rollout.

![Two-site architecture](docs/diagrams/01-solution-architecture.svg)

## What this repository deploys

- A dedicated `db-replication` namespace at each site, created with the primary UDN label.
- Six unmanaged VTEP loopbacks per site through Kubernetes NMState NNCPs.
- FRR-K8s BGP peering from all selected nodes to two local fabric peers.
- A `VTEP` resource, `RouteAdvertisements`, and Layer 3 EVPN `ClusterUserDefinedNetwork`.
- The same tenant VNI and route target at both sites, with different non-overlapping pod CIDRs.
- RHACM placements for Site A, Site B, and the two-site DR group.
- Central Argo CD push-model deployment from the RHACM hub.

## Repository structure

```text
bootstrap/                  One-time hub root Application
hub/                        RHACM, governance, AppProject, ApplicationSets
inventory/                  Human-edited site values
sites/                      Generated, GitOps-consumed manifests
scripts/                    Rendering, validation, and live verification
docs/                       Architecture, deployment, operations, security
docs/diagrams/              SVG and PNG diagrams plus Graphviz sources
```

## Control flow

![GitOps control flow](docs/diagrams/02-gitops-control-flow.svg)

1. An engineer edits `inventory/site-a.yaml` or `inventory/site-b.yaml`.
2. `make render` regenerates deterministic manifests under `sites/`.
3. A pull request is reviewed by platform and network-fabric owners.
4. Argo CD on the RHACM hub applies the hub resources.
5. RHACM `Placement` selects managed clusters from labels.
6. `GitOpsCluster` registers those clusters with hub Argo CD.
7. Site-specific `ApplicationSet` resources create one Argo CD application per selected cluster.
8. RHACM policies install NMState and enable CNO EVPN prerequisites; Argo CD applies the site-specific EVPN objects.

## Prerequisites

- Two bare-metal OpenShift Container Platform 4.22 managed clusters, each with six nodes.
- A third OpenShift cluster running RHACM 2.17 and Red Hat OpenShift GitOps.
- Both managed clusters imported into RHACM and members of the `global` ManagedClusterSet.
- Underlay reachability from every participating node to both local BGP peers.
- End-to-end VTEP reachability across the DCI and UDP 4789 permitted.
- An EVPN fabric that imports and exports the tenant route target at both sites.
- A Git repository reachable from the RHACM hub.

## Quick start

### 1. Fork or create the GitHub repository

```bash
git clone <this-repository>
cd openshift-evpn-two-site-gitops
./scripts/set-repo-url.sh https://github.com/YOUR-COMPANY/openshift-evpn-two-site-gitops.git
```

### 2. Replace the example inventory

Edit:

- `inventory/site-a.yaml`
- `inventory/site-b.yaml`

Use the actual RHACM managed-cluster names, node hostnames, VTEP addresses, BGP peer addresses, ASNs, pod CIDRs, MTU, VNI, and route target.

### 3. Render and validate

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make render
make check
```

### 4. Label the managed clusters on the RHACM hub

```bash
oc label managedcluster ocp-site-a   telco.redhat.com/site=site-a   telco.redhat.com/dr-group=db-evpn --overwrite

oc label managedcluster ocp-site-b   telco.redhat.com/site=site-b   telco.redhat.com/dr-group=db-evpn --overwrite
```

### 5. Commit and push

```bash
git add .
git commit -m "Configure two-site OpenShift EVPN network"
git push origin main
```

### 6. Bootstrap the hub

```bash
oc --context rhacm-hub apply -f bootstrap/root-application.yaml
```

Then monitor:

```bash
oc --context rhacm-hub get placements -n openshift-gitops
oc --context rhacm-hub get placementdecisions -n openshift-gitops
oc --context rhacm-hub get gitopscluster -n openshift-gitops
oc --context rhacm-hub get applicationsets,applications -n openshift-gitops
oc --context rhacm-hub get policies -n openshift-gitops
```

## Site data model

| Item | Site A | Site B |
|---|---:|---:|
| Cluster ASN | 65101 | 65102 |
| Fabric ASN | 65000 | 65000 |
| Pod CIDR | 10.60.0.0/16 | 10.61.0.0/16 |
| VTEP CIDR | 10.255.1.0/24 | 10.255.2.0/24 |
| Tenant VNI | 10600 | 10600 |
| Route target | 65000:10600 | 65000:10600 |
| Namespace | db-replication | db-replication |

## Deployment order

![Deployment sequence](docs/diagrams/04-deployment-sequence.svg)

The repository uses Argo CD sync waves, but the design is intentionally convergent rather than timing-dependent:

1. RHACM installs NMState and configures the CNO.
2. OpenShift deploys FRR-K8s and the required CRDs/controllers.
3. Argo CD creates VTEP loopbacks through NNCPs.
4. Argo CD establishes BGP peers and creates the `VTEP` object.
5. `RouteAdvertisements` associates the FRR configuration with the labeled CUDN.
6. The CUDN creates the Layer 3 tenant network and advertises per-node prefixes with EVPN Type 5 routes.

Argo CD retry/backoff is enabled because operator-provided APIs can become available asynchronously.

## Database replication guidance

This repository provides transport, not database role management. Use database-native replication and fencing. The recommended flow is:

- local storage and local HA at each site;
- asynchronous database transaction-log replication over the EVPN UDN;
- a third failure domain for management or database quorum where required;
- separate service discovery and promotion automation;
- no assumption that BGP reachability means the database is safe to promote.

![Database replication path](docs/diagrams/05-database-replication-path.svg)

## Acceptance criteria

- All six NNCPs at each site report successful enactment.
- `VTEP` reports accepted.
- `RouteAdvertisements` reports `Accepted=True`.
- `ClusterUserDefinedNetwork` reports `Accepted=True` with `EVPNTransportAccepted`.
- Two BGP sessions per participating node are established.
- Site A routes are visible in Site B's tenant VRF and vice versa.
- Pod-to-pod TCP throughput, latency, packet loss, and MTU meet database requirements.
- Failure of either local leaf does not remove all paths.
- Split-brain and database fencing tests pass before production enablement.

See `docs/validation-and-acceptance.md` and `docs/rollback.md`.

## Authoritative references

The implementation follows the OpenShift 4.22 BGP EVPN for primary CUDN workflow, OpenShift 4.22 Kubernetes NMState installation guidance, and RHACM 2.17 GitOps integration patterns. Links are collected in `docs/references.md`.
