# Security considerations

- Keep the replication UDN dedicated to the database domain.
- Apply namespace and workload RBAC so application teams cannot alter cluster-scoped network objects.
- Use database-native TLS even when the DCI is encrypted.
- Use MACsec or provider IPsec when regulatory requirements demand in-flight DCI encryption; OpenShift EVPN itself uses VXLAN and does not add database-aware security.
- Restrict TCP 179 and UDP 4789 at network boundaries.
- Store BGP passwords, database credentials, and TLS material outside Git.
- Use NetworkPolicy within the CUDN to permit only required database endpoints and ports.
- Audit every route-target import/export change.
