# StackGen governance scan

Scan infrastructure as code against StackGen governance policies to catch potential violations and adhere to your organization's IaC standards. This Power scans Terraform configuration, Helm charts, and Kubernetes manifests.

## 1. Ask Kiro to scan your repository

Open the repository you want to check in Kiro and ask, “Run a StackGen governance scan.”

Kiro first looks for `.stackgen/governance-policy-scan.yaml` at the repository root. If it exists, Kiro uses the scan types and directories defined there. Ask for a specific scan by ID, or let Kiro run all supported entries. Kiro explains any invalid configuration and identifies any unsupported entries it skips.

If there’s no configuration file, tell Kiro what to scan and where, for example, “Run a Terraform policy scan on `infra/terraform`.” Kiro asks for any missing details.

For each selected scan, Kiro uses its configured `workspace-id` automatically, with no confirmation needed. If the entry has no workspace ID or there is no configuration file, Kiro asks for the workspace ID unless you’ve already provided it. Kiro does not fall back to the StackGen CLI’s default workspace.

## 2. Set up the tools on your first run

Kiro checks for `stackgen`, `stackgen360guard`, `python3`, and `git` on `PATH`. On a machine with Homebrew, Kiro offers to install either missing StackGen binary with your approval:

```sh
brew install stackgenhq/stackgen/stackgen
brew install stackgenhq/stackgen/stackgen360guard
```

If Homebrew isn’t available, Kiro tells you which binaries to install.

Helm chart scans also require `helm`. On systems with Homebrew, Kiro can offer to install it with `brew install helm`. Scanning Kubernetes YAML directly does not require Helm.

## 3. Sign in to StackGen

Kiro checks your CLI session with `stackgen whoami`. If you need to sign in, Kiro must have a StackGen server URL: `stackgen login` fails if it has no URL to connect to. Kiro uses the URL already configured in the CLI or asks you for it, then always passes it explicitly with `--url`:

```sh
stackgen login --url "https://<your-stackgen-host>"
```

Complete the browser sign-in if prompted. Kiro checks the session again with `stackgen whoami`. No token needs to be pasted into chat.

## 4. Read the scan results

Kiro uses `terraform-policy-scanner` for `tf` scans and `helm-policy-scanner` for `k8s` scans. Both download the selected workspace’s policy bundle through the CLI and scan locally. Kiro summarizes the policies evaluated, resources scanned, and violations found. Any failed or skipped scans are reported separately.

Each completed scan saves a JSON report and a Markdown summary under `.stackgen/governance-policy-scan-runs/<run-id>/`, where the ID is a UTC timestamp followed by a six-digit number. The summary identifies the scan type. Kiro links to both files, whether or not the scan found violations. The reports are local and ignored by Git.
