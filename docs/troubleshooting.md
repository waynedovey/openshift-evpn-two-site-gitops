# Troubleshooting

## Placement selects no clusters

Check managed-cluster labels and the `ManagedClusterSetBinding` in `openshift-gitops`.

## GitOpsCluster is not ready

Inspect status conditions and confirm the Argo CD cluster is named `local-cluster`. If your RHACM hub uses a different managed-cluster name, update `hub/acm/gitopscluster.yaml`.

## FRRConfiguration CRD is missing

Confirm the `enable-evpn-cno` policy is compliant and the `openshift-frr-k8s` pods exist. Argo CD retries are configured; do not repeatedly force sync before the operator converges.

## VTEP is not accepted

Confirm each participating node has one primary IPv4 address inside the VTEP CIDR on `evpn-vtep0`, and inspect NNCP enactments.

## RouteAdvertisements is not accepted

Confirm label selectors match both the `FRRConfiguration` and CUDN labels and that the FRR configuration contains a default-VRF router with neighbors.

## Remote pod CIDR is absent

Inspect the local FRR EVPN table, then the leaf EVPN table, route-target import policy, DCI route reflectors, and remote VTEP reachability in that order.

## TCP throughput is poor

Check MTU, fragmentation, packet loss, ECMP hashing, QoS policing, CPU saturation in FRR/OVN paths, database encryption overhead, and database replication window sizing.
