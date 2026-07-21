#!/usr/bin/env python3
from pathlib import Path
import ipaddress, sys, yaml
ROOT=Path(__file__).resolve().parents[1]
errors=[]

def docs(path):
    try:
        with path.open() as f:
            for d in yaml.safe_load_all(f):
                if d: yield d
    except Exception as e:
        errors.append(f"{path}: YAML parse error: {e}")

for p in ROOT.rglob('*.yaml'):
    list(docs(p))

for site in ('site-a','site-b'):
    p=ROOT/'inventory'/f'{site}.yaml'
    inv=yaml.safe_load(p.read_text())
    if len(inv['nodes']) != 6: errors.append(f'{site}: not six nodes')
    vnet=ipaddress.ip_network(inv['network']['vtepCidr'])
    ips=[]
    for n in inv['nodes']:
        ip=ipaddress.ip_address(n['vtepIp']); ips.append(ip)
        if ip not in vnet: errors.append(f'{site}: {ip} outside {vnet}')
    if len(set(ips)) != len(ips): errors.append(f'{site}: duplicate VTEP addresses')

a=yaml.safe_load((ROOT/'inventory/site-a.yaml').read_text())
b=yaml.safe_load((ROOT/'inventory/site-b.yaml').read_text())
if ipaddress.ip_network(a['network']['podCidr']).overlaps(ipaddress.ip_network(b['network']['podCidr'])):
    errors.append('pod CIDRs overlap')
if a['network']['vni'] != b['network']['vni']: errors.append('tenant VNI mismatch')
if str(a['network']['routeTarget']) != str(b['network']['routeTarget']): errors.append('route target mismatch')
for rel in ['hub/kustomization.yaml','sites/site-a/kustomization.yaml','sites/site-b/kustomization.yaml']:
    p=ROOT/rel; k=yaml.safe_load(p.read_text())
    for r in k.get('resources',[]):
        if not (p.parent/r).exists(): errors.append(f'{rel}: missing resource {r}')
if errors:
    print('\n'.join('ERROR: '+e for e in errors)); sys.exit(1)
print('All repository validation checks passed.')
