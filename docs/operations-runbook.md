# Operations runbook

## Daily signals

- Argo CD application health and sync state.
- RHACM policy compliance.
- BGP session count per node.
- EVPN Type 5 route count per site.
- VTEP reachability and VXLAN drop counters.
- Database replication lag, WAL/binlog backlog, and apply rate.

## Change windows

For any fabric or OpenShift networking change:

1. Freeze database role changes.
2. Confirm the secondary is current.
3. Drain or isolate the affected path where possible.
4. Apply one failure-domain change at a time.
5. Verify route count, VTEP reachability, and database lag before proceeding.

## Incident triage order

1. Is the database primary/standby state safe?
2. Are both site pod CIDRs present in the tenant VRF?
3. Are all VTEP next hops reachable?
4. Are BGP sessions established?
5. Are CUDN, RouteAdvertisements, VTEP, and NNCP resources accepted?
6. Is Argo CD attempting to reconcile a bad change?

Pause Argo CD automated sync only after capturing the application and resource state.
