# EVPN fabric contract

![EVPN Type 5 route flow](diagrams/03-evpn-type5-route-flow.svg)

The OpenShift repository and the network-fabric configuration are two halves of the solution. The fabric team must provide the following contract.

## Underlay

- Every participating OpenShift node can establish eBGP to both local peer addresses.
- The node underlay remains reachable during a single leaf, link, or peer failure.
- The DCI routes every Site A and Site B VTEP address.
- No NAT is applied to VTEP addresses or CUDN pod prefixes.

## Overlay

- AFI/SAFI L2VPN EVPN is enabled end to end.
- Tenant IP-VRF L3 VNI: `10600`.
- Import/export route target: `65000:10600`.
- EVPN Type 5 prefixes from both sites are propagated into the tenant VRF.
- UDP 4789 is permitted between all participating VTEPs.

## MTU

The reference CUDN MTU is 8900 and assumes a 9000-byte underlay that accommodates encapsulation. Validate the fabric's real effective MTU. For a 1500-byte underlay, select a lower CUDN MTU after testing rather than copying the example.

## Routing policy

- Apply maximum-prefix limits sized for all per-node pod subnets plus growth.
- Use explicit import/export policy for the tenant route target.
- Prevent accidental redistribution into the global routing table.
- Use BGP authentication only through an approved secret-delivery mechanism; never commit passwords to Git.
- Confirm ECMP behavior and resilient hashing expectations with the switch vendor.

## Vendor configuration

This repository intentionally does not include Cisco, Nokia, Arista, Juniper, or SONiC switch syntax. Build a vendor-specific low-level design that implements the contract above and has an independent rollback plan.
