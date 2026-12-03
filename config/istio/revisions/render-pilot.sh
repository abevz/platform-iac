#!/bin/bash
set -euo pipefail

if [[ $# != 2 ]]; then
  printf 'Usage: %s <istioctl> <control-plane.yaml>\n' "$0" >&2
  exit 2
fi

# This mesh uses Istio Gateway resources. Keep Kubernetes Gateway API grants
# out of the installation alongside the disabled Gateway API controller.
"$1" manifest generate -f "$2" | yq '
  select(.kind != null and (.metadata.name | test("^istiod-gateway-controller-") | not))
  | (. | select(.kind == "ClusterRole") | .rules) |= map(
      select([.apiGroups[] | select(test("^(gateway[.]networking[.]|inference[.]networking[.]k8s[.]io$)"))] | length == 0)
    )
'
