#!/usr/bin/env python3
"""Render deterministic site manifests from inventory/*.yaml.

Usage:
  python scripts/render.py
  python scripts/render.py --check
"""
from pathlib import Path
import argparse, ipaddress, shutil, tempfile, yaml, sys

ROOT = Path(__file__).resolve().parents[1]

def load_inventory(path):
    with path.open() as f:
        return yaml.safe_load(f)

def safe_name(value):
    return value.lower().replace('.', '-').replace('_', '-')

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(obj, sort_keys=False, width=120), encoding='utf-8')

def validate(inv):
    errors=[]
    net=inv['network']
    vtep_net=ipaddress.ip_network(net['vtepCidr'])
    pod_net=ipaddress.ip_network(net['podCidr'])
    if len(inv.get('nodes', [])) != 6:
        errors.append(f"{inv['site']}: expected exactly 6 nodes")
    if len(inv.get('bgp', {}).get('peers', [])) < 2:
        errors.append(f"{inv['site']}: expected at least 2 BGP peers")
    seen=set()
    for node in inv['nodes']:
        ip=ipaddress.ip_address(node['vtepIp'])
        if ip not in vtep_net:
            errors.append(f"{inv['site']}: {ip} is outside {vtep_net}")
        if ip in seen:
            errors.append(f"{inv['site']}: duplicate VTEP IP {ip}")
        seen.add(ip)
    if net['hostSubnet'] <= pod_net.prefixlen:
        errors.append(f"{inv['site']}: hostSubnet must be longer than podCidr prefix")
    if not (1 <= int(net['vni']) <= 16777215):
        errors.append(f"{inv['site']}: VNI must be 1..16777215")
    return errors

def render_site(inv, out):
    site=inv['site']; net=inv['network']; bgp=inv['bgp']
    out.mkdir(parents=True, exist_ok=True)
    common_labels={'app.kubernetes.io/part-of':'openshift-evpn-two-site','telco.redhat.com/site':site}

    ns={
      'apiVersion':'v1','kind':'Namespace',
      'metadata':{'name':net['namespace'],'labels':{**common_labels,'k8s.ovn.org/primary-user-defined-network':''},
                  'annotations':{'argocd.argoproj.io/sync-wave':'-20'}}
    }
    dump(out/'00-namespace.yaml',ns)

    resources=['00-namespace.yaml']
    for i,node in enumerate(inv['nodes'], start=1):
        name=f"vtep-{safe_name(node['hostname'])}"
        nncp={
          'apiVersion':'nmstate.io/v1','kind':'NodeNetworkConfigurationPolicy',
          'metadata':{'name':name,'labels':common_labels,'annotations':{'argocd.argoproj.io/sync-wave':'-10'}},
          'spec':{
            'nodeSelector':{'kubernetes.io/hostname':node['hostname']},
            'desiredState':{'interfaces':[{
              'name':net['vtepInterface'],'description':f"EVPN unmanaged VTEP loopback for {site}",
              'type':'dummy','state':'up',
              'ipv4':{'enabled':True,'dhcp':False,'address':[{'ip':node['vtepIp'],'prefix-length':32}]},
              'ipv6':{'enabled':False}
            }]}
          }
        }
        fn=f"10-nncp-{i:02d}-{safe_name(node['hostname'])}.yaml"
        dump(out/fn,nncp); resources.append(fn)

    frr={
      'apiVersion':'frrk8s.metallb.io/v1beta1','kind':'FRRConfiguration',
      'metadata':{'name':'db-evpn-underlay','namespace':'openshift-frr-k8s',
                  'labels':{**common_labels,'fabric':'db-evpn'},'annotations':{'argocd.argoproj.io/sync-wave':'0'}},
      'spec':{'nodeSelector':{},'bgp':{'routers':[{'asn':bgp['localAsn'],'neighbors':[
        {'address':p['address'],'asn':p['asn']} for p in bgp['peers']]}]}}
    }
    dump(out/'20-frrconfiguration.yaml',frr); resources.append('20-frrconfiguration.yaml')

    vtep={
      'apiVersion':'k8s.ovn.org/v1','kind':'VTEP',
      'metadata':{'name':net['vtepName'],'labels':common_labels,'annotations':{'argocd.argoproj.io/sync-wave':'0'}},
      'spec':{'mode':'Unmanaged','cidrs':[net['vtepCidr']]}
    }
    dump(out/'21-vtep.yaml',vtep); resources.append('21-vtep.yaml')

    ra={
      'apiVersion':'k8s.ovn.org/v1','kind':'RouteAdvertisements',
      'metadata':{'name':'db-evpn-routes','labels':common_labels,'annotations':{'argocd.argoproj.io/sync-wave':'10'}},
      'spec':{
        'targetVRF':'auto','advertisements':['PodNetwork'],'nodeSelector':{},
        'frrConfigurationSelector':{'matchLabels':{'fabric':'db-evpn','telco.redhat.com/site':site}},
        'networkSelectors':[{'networkSelectionType':'ClusterUserDefinedNetworks',
          'clusterUserDefinedNetworkSelector':{'networkSelector':{'matchLabels':{'evpn.redhat.com/enabled':'true','telco.redhat.com/site':site}}}}]
      }
    }
    dump(out/'30-routeadvertisements.yaml',ra); resources.append('30-routeadvertisements.yaml')

    cudn={
      'apiVersion':'k8s.ovn.org/v1','kind':'ClusterUserDefinedNetwork',
      'metadata':{'name':net['cudnName'],
                  'labels':{**common_labels,'evpn.redhat.com/enabled':'true'},
                  'annotations':{'argocd.argoproj.io/sync-wave':'20'}},
      'spec':{
        'namespaceSelector':{'matchLabels':{'kubernetes.io/metadata.name':net['namespace']}},
        'network':{
          'topology':'Layer3',
          'layer3':{'role':'Primary','mtu':net['mtu'],'subnets':[{'cidr':net['podCidr'],'hostSubnet':net['hostSubnet']}]},
          'transport':'EVPN','evpn':{'vtep':net['vtepName'],'ipVRF':{'vni':net['vni'],'routeTarget':str(net['routeTarget'])}}
        }
      }
    }
    dump(out/'40-cudn.yaml',cudn); resources.append('40-cudn.yaml')

    k={'apiVersion':'kustomize.config.k8s.io/v1beta1','kind':'Kustomization','resources':resources,
       'commonLabels':{'gitops.telco.redhat.com/managed-by':'openshift-gitops'}}
    dump(out/'kustomization.yaml',k)

    summary=f"""# Rendered configuration: {site}\n\n- Cluster: `{inv['clusterName']}`\n- Local ASN: `{bgp['localAsn']}`\n- Peers: {', '.join(p['address'] for p in bgp['peers'])}\n- Pod CIDR: `{net['podCidr']}`\n- VTEP CIDR: `{net['vtepCidr']}`\n- VNI / route target: `{net['vni']}` / `{net['routeTarget']}`\n- Namespace: `{net['namespace']}`\n\nGenerated from `inventory/{site}.yaml`. Do not hand-edit rendered YAML.\n"""
    (out/'README.md').write_text(summary, encoding='utf-8')

def build(target_root):
    errors=[]; inventories=[]
    for p in sorted((ROOT/'inventory').glob('site-*.yaml')):
        inv=load_inventory(p); inventories.append(inv); errors += validate(inv)
    if len(inventories) == 2:
        a,b=inventories
        if ipaddress.ip_network(a['network']['podCidr']).overlaps(ipaddress.ip_network(b['network']['podCidr'])):
            errors.append('site pod CIDRs overlap')
        if ipaddress.ip_network(a['network']['vtepCidr']).overlaps(ipaddress.ip_network(b['network']['vtepCidr'])):
            errors.append('site VTEP CIDRs overlap')
        if a['network']['vni'] != b['network']['vni']:
            errors.append('both sites must use the same tenant VNI for this design')
        if str(a['network']['routeTarget']) != str(b['network']['routeTarget']):
            errors.append('both sites must use the same route target for this design')
    if errors:
        print('\n'.join(f'ERROR: {e}' for e in errors), file=sys.stderr); return 1
    for inv in inventories:
        render_site(inv, target_root/inv['site'])
    return 0

def compare_dirs(a,b):
    files_a={p.relative_to(a):p.read_bytes() for p in a.rglob('*') if p.is_file()}
    files_b={p.relative_to(b):p.read_bytes() for p in b.rglob('*') if p.is_file()}
    return files_a == files_b

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); args=ap.parse_args()
    sites=ROOT/'sites'
    if args.check:
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'sites'
            rc=build(out)
            if rc: return rc
            if not compare_dirs(out,sites):
                print('Rendered manifests are stale. Run: python scripts/render.py', file=sys.stderr); return 2
            print('Render check passed.')
            return 0
    if sites.exists(): shutil.rmtree(sites)
    rc=build(sites)
    if rc==0: print('Rendered site manifests.')
    return rc

if __name__ == '__main__':
    raise SystemExit(main())
