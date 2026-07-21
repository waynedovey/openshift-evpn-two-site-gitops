# Architecture

## Design intent

The design creates one routed tenant VPN spanning two OpenShift clusters and the provider EVPN fabric. Each OpenShift site owns a different Layer 3 CUDN pod CIDR, but both use the same IP-VRF VNI and route target. The fabric imports both sets of EVPN Type 5 prefixes into the same tenant VRF.

![Solution architecture](diagrams/01-solution-architecture.svg)

## Planes

### Management plane

The RHACM hub and Argo CD are outside the database data path. RHACM supplies cluster selection, policy enforcement, and fleet visibility. Argo CD reconciles the desired Kubernetes resources.

### EVPN control plane

Each participating node runs FRR-K8s and peers to two local fabric routers. The `RouteAdvertisements` resource associates those fabric-facing sessions with the labeled CUDN. Layer 3 CUDN per-node prefixes are advertised as EVPN Type 5 routes.

### VXLAN data plane

The OpenShift EVPN implementation uses VXLAN. Each node has a stable unmanaged VTEP address configured on a dummy interface. The DCI must route VTEP addresses and permit UDP 4789 end to end.

### Database plane

The database uses its native replication protocol over pod or service endpoints on the dedicated CUDN. The network does not select the primary database, replicate storage, or prevent split brain.

## Why separate pod CIDRs

Site A and Site B import routes into the same tenant IP-VRF. Their pod networks therefore must not overlap. The reference uses `10.60.0.0/16` and `10.61.0.0/16`.

## Why the same VNI and route target

The shared VNI and route target identify a common tenant VPN across the fabric. If the customer requires hard separation between environments or database domains, use a different VNI and route target per domain.

## Six-node topology

The examples configure VTEPs and BGP on all six nodes. A customer may choose a smaller node selector, but pod-network advertisements are supported from all nodes selected for the CUDN design. Test the exact worker/control-plane participation model with Red Hat and the fabric vendor.

## Failure domains

- Two local leafs per site provide redundant eBGP paths.
- The DCI must preserve route-target propagation and VTEP reachability during a single-device failure.
- RHACM is not used for database quorum.
- Database promotion requires explicit fencing and replication-state validation.
