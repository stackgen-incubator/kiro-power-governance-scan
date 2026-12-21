# Run a scan and read the results

## Choose what to scan

Run a scan only when the user asks for one. Read `.stackgen/governance-policy-scan.yaml` at the target repository root. Run the entries the user selects by ID, or all supported entries if they don’t select any. Use each entry’s repository-relative `path` and `workspace-id` automatically. Explain invalid configuration and report unsupported scan types as skipped. Use `tf` for Terraform and `k8s` for Helm charts or Kubernetes manifests.

If the file is absent, ask what to scan and which directory to use unless the user already specified both. If a selected scan has no configured `workspace-id`, ask for it unless the user already supplied it. Do not fall back to the CLI’s default workspace.

## Run the scanner

Check the tools and CLI session using the [setup guide](setup.md). From the target repository, invoke the [bundled runner](../scripts/governance_scan.py) by its absolute path in the installed Power:

```sh
python3 "/path/to/installed/power/scripts/governance_scan.py" --workspace "<workspace-id>" -- "path/to/terraform"
python3 "/path/to/installed/power/scripts/governance_scan.py" --type k8s --workspace "<workspace-id>" -- "path/to/helm-or-manifests"
```

The runner downloads the workspace’s policy bundle through the CLI. The default API target is `resource-config` for Terraform and `kubernetes-manifest` for Helm and Kubernetes manifests. Terraform scans evaluate source files. Helm scans lint and render charts locally before scanning the resulting manifests. A plain Kubernetes YAML file or directory of manifests is scanned directly. For Helm, the runner requires a `k8s/apps/v1/Deployment` policy by default; use `--required-resource-types` to specify other required types.

## Read and share the results

- **Exit `0`:** No findings at high severity or above. Include any lower-severity findings.
- **Exit `1`:** At least one finding at high severity or above.
- **Exit `3`:** The scan or report generation failed. Share the error separately from policy findings.

For completed scans, summarize the number of policies evaluated, resources scanned, and violations found. Link to `report.json` and `summary.md` at the paths printed under `.stackgen/governance-policy-scan-runs/<run-id>/`.
