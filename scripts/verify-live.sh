#!/usr/bin/env bash
set -euo pipefail
: "${KUBECONTEXT:?Set KUBECONTEXT to the target cluster context}"
OC=${OC:-oc}
run() { echo "+ $*"; "$@"; }
run "$OC" --context "$KUBECONTEXT" get network.operator.openshift.io cluster -o jsonpath='{.spec.additionalRoutingCapabilities.providers}{"\n"}{.spec.defaultNetwork.ovnKubernetesConfig.routeAdvertisements}{"\n"}{.spec.defaultNetwork.ovnKubernetesConfig.gatewayConfig}{"\n"}'
run "$OC" --context "$KUBECONTEXT" get nncp
run "$OC" --context "$KUBECONTEXT" get vtep
run "$OC" --context "$KUBECONTEXT" get routeadvertisements
run "$OC" --context "$KUBECONTEXT" get clusteruserdefinednetwork
run "$OC" --context "$KUBECONTEXT" get pods -n openshift-frr-k8s -o wide
