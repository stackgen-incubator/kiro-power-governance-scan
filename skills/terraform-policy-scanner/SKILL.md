---
name: terraform-policy-scanner
description: Scan local Terraform configuration against StackGen workspace governance policies. Use for Terraform policy checks or StackGen governance scans configured with type tf.
---

# Terraform policy scanner

Run only when the user requests a scan. Follow the Power's instructions to select the scan and authenticate with the StackGen CLI. This scans Terraform source directly without initializing, planning, or applying infrastructure.

Check the CLI requirements in the Power's instructions before running the scan.

From the target repository, run the shared [scanner script](../../scripts/governance_scan.py). Locate `scripts/governance_scan.py` next to the installed Power’s `plugin.json` and invoke it by absolute path:

```sh
python3 "/path/to/installed/power/scripts/governance_scan.py" --workspace "<workspace-id>" -- "path/to/terraform"
```

Always pass `--workspace` explicitly. Use the selected scan's `workspace-id` from `.stackgen/governance-policy-scan.yaml` automatically. If it is absent, ask the user for the ID unless they have already provided it. Pass the selected repository-relative scan path. The runner downloads the workspace's policy bundle using the CLI and evaluates the Terraform files locally. The bundle target defaults to `resource-config`; use `--target` to request a different target.

The runner prints a JSON report and saves `report.json` and `summary.md` under `.stackgen/governance-policy-scan-runs/<run-id>/` for each completed scan. Share links to the files at the paths printed by the runner. Summarize the number of policies evaluated and resources scanned, then report each finding's severity, rule ID, resource address, attribute, and message.

- Exit `0`: no findings at high severity or above. Report any lower-severity findings.
- Exit `1`: at least one finding at high severity or above.
- Exit `3`: scan or report generation failed. Report the error rather than a policy result.
