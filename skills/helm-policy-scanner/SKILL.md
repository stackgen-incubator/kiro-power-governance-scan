---
name: helm-policy-scanner
description: Scan Helm charts and Kubernetes YAML against StackGen workspace governance policies. Use for Helm or Kubernetes policy checks, including configured scans of type k8s.
---

# Helm and Kubernetes policy scanner

Run only when the user requests a scan. Follow the Power’s instructions to select the scan and authenticate with the StackGen CLI. Use the configured `workspace-id` automatically; if it’s missing, ask for the ID unless the user already supplied it.

From the target repository, invoke the [shared runner](../../scripts/governance_scan.py) by its absolute path in the installed Power:

```sh
python3 "/path/to/installed/power/scripts/governance_scan.py" --type k8s --workspace "<workspace-id>" -- "path/to/helm-or-manifests"
```

For a Helm chart or a directory containing immediate child charts, the runner uses [the Helm renderer](../../scripts/render_helm.py) to lint the charts and render them locally. Helm must be on `PATH` for this step. A plain Kubernetes YAML file or a directory of manifests is scanned directly. Use separate scan entries if you want to scan both charts and loose manifests in the same repository.

Both inputs use Kubernetes policies from the workspace’s `resource-config` bundle. For charts, the bundle must include a policy for `k8s/apps/v1/Deployment` by default. Use `--required-resource-types` with a comma-separated list when the scan requires policies for other Kubernetes resource types. The runner fails if the bundle contains no Kubernetes policies or is missing a required type.

Share `report.json` and `summary.md` from the printed `.stackgen/governance-policy-scan-runs/<run-id>/` directory. Report lower-severity findings even when the exit code is `0`. Exit `1` means at least one high-or-higher finding; exit `3` means the scan or report generation failed.
