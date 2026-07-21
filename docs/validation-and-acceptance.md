# Validation and acceptance

## RHACM and Argo CD

```bash
oc --context rhacm-hub get placement,placementdecision -n openshift-gitops
oc --context rhacm-hub get gitopscluster evpn-two-site -n openshift-gitops -o yaml
oc --context rhacm-hub get applicationset,application -n openshift-gitops
oc --context rhacm-hub get policy -n openshift-gitops
```

## Managed-cluster resources

```bash
KUBECONTEXT=ocp-site-a ./scripts/verify-live.sh
KUBECONTEXT=ocp-site-b ./scripts/verify-live.sh
```

Healthy objects should show:

- NNCP enactments successful on all six nodes.
- `VTEP` accepted.
- `RouteAdvertisements` accepted.
- CUDN accepted with reason `EVPNTransportAccepted`.

## FRR inspection

Select an FRR-K8s pod and inspect the generated configuration and EVPN table:

```bash
oc -n openshift-frr-k8s get pods -o wide
oc -n openshift-frr-k8s exec <frr-pod> -c frr -- vtysh -c 'show bgp summary'
oc -n openshift-frr-k8s exec <frr-pod> -c frr -- vtysh -c 'show bgp l2vpn evpn route type 5'
oc -n openshift-frr-k8s exec <frr-pod> -c frr -- vtysh -c 'show evpn vni'
```

## Fabric checks

- Both local BGP sessions established from every participating node.
- Site A pod prefixes visible in Site B's tenant VRF.
- Site B pod prefixes visible in Site A's tenant VRF.
- VTEP next hops resolvable through the DCI.
- No leaked tenant prefixes in the global table.

## Data-plane tests

Use representative database pods or approved network-test pods attached to the CUDN.

Measure:

- TCP throughput with multiple parallel streams;
- latency and jitter at peak utilisation;
- packet loss and retransmissions;
- path MTU without fragmentation;
- replication lag while saturating the intended transaction rate;
- failover convergence after leaf, link, and node failure.

## Acceptance gates

1. No overlapping addresses.
2. No single leaf dependency.
3. MTU test passes at the configured value.
4. Sustained throughput has at least 30% engineered headroom.
5. Database replication lag remains inside the agreed RPO.
6. Failure tests do not create database split brain.
