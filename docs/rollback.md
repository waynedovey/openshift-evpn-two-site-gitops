# Rollback

A CUDN specification is immutable. Treat changes to subnet, transport, VNI, and route target as a migration, not an in-place edit.

## Safe rollback order

1. Stop or relocate workloads using the CUDN.
2. Verify database replication and fencing state.
3. Disable automated sync for the affected site application.
4. Remove the CUDN after all selected namespaces are empty.
5. Remove RouteAdvertisements.
6. Remove VTEP and FRRConfiguration resources.
7. Remove NNCPs only after confirming the dummy VTEP interface is no longer required.
8. Remove route-target import/export from the fabric.
9. Disable CNO capabilities only after no other workloads depend on FRR route advertisements.

Never prune the primary UDN namespace while production pods still depend on it.
