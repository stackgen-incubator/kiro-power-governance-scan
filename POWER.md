---
name: "stackgen-governance-scan"
displayName: "StackGen Governance Scan"
description: "Scan infrastructure as code against StackGen governance policies to catch potential violations and adhere to your organization's IaC standards."
keywords: ["governance scan", "policy scan", "IaC scan", "Terraform policy", "Helm policy", "StackGen governance"]
author: "StackGen"
version: "0.1.0"
---

# StackGen governance scan

Scan infrastructure as code against StackGen governance policies to catch potential violations and adhere to your organization’s IaC standards. The Power supports Terraform, Helm charts, and Kubernetes manifests.

Open the target repository in Kiro and ask, “Run a StackGen governance scan.” The Power uses the repository’s `.stackgen/governance-policy-scan.yaml` when available. It retrieves the selected workspace’s policy bundle through the StackGen CLI, evaluates the IaC locally, and saves JSON and Markdown reports.

## Steering guides

- [Set up the Power](steering/setup.md): install the CLI tools and sign in to StackGen.
- [Run a scan and read the results](steering/scan-workflow.md): select scans, run the scanner, and interpret the reports.
