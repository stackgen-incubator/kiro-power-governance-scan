"""Shared runner for StackGen governance scan skills."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlencode

from render_helm import find_charts, render_charts


BUNDLE_ENDPOINT = "/iac-gen/v1/policy-bundle"
RUNS_DIRECTORY = Path(".stackgen") / "governance-policy-scan-runs"
DEFAULT_HELM_RESOURCE_TYPE = "k8s/apps/v1/Deployment"


def download_bundle(destination, workspace, target):
    query = urlencode({"target": target, "format": "opa-bundle"})
    command = ["stackgen", "api", f"--workspace={workspace}", f"{BUNDLE_ENDPOINT}?{query}"]
    with destination.open("wb") as bundle:
        result = subprocess.run(command, stdout=bundle, timeout=60)
    if result.returncode:
        raise ValueError("Could not download the workspace policy bundle. Check the CLI session and workspace access.")
    with tarfile.open(destination, "r:gz") as bundle:
        if bundle.next() is None:
            raise ValueError("StackGen returned an empty policy bundle.")


def validate_kubernetes_bundle(bundle_path, required_types):
    with tarfile.open(bundle_path, "r:gz") as archive:
        try:
            member = archive.getmember("data.json")
            if not member.isfile() or member.size > 16 << 20:
                raise ValueError("Invalid policy bundle metadata file.")
            with archive.extractfile(member) as data:
                policies = json.load(data)["stackgen"]["resource_config"]["metadata"]["policies"]
            resource_types = {policy["resourceType"] for policy in policies}
        except (KeyError, TypeError) as error:
            raise ValueError("The bundle is missing Kubernetes policy metadata.") from error
    if not any(resource_type.startswith("k8s/") for resource_type in resource_types):
        raise ValueError("The workspace bundle contains no Kubernetes policies.")
    missing = required_types - resource_types
    if missing:
        raise ValueError("No exported policies for: " + ", ".join(sorted(missing)))


def scan_policies(source, input_type, scratch):
    report_file = scratch / "scan.json"
    result = subprocess.run(
        [
            "stackgen360guard", "scan", "--offline",
            "--input", str(source), "--input-type", input_type,
            "--bundle", str(scratch / "bundle.tar.gz"),
            "--fail-on", "high", "--unknown-values", "fail", "--max-evidence-size", "0",
            "--output", str(report_file),
        ],
        cwd=scratch,
        stdout=sys.stderr,
        timeout=180,
    )
    if result.returncode not in (0, 1) or not report_file.is_file():
        raise ValueError(f"Scanner did not produce a usable report (exit {result.returncode}).")
    report = json.loads(report_file.read_text(encoding="utf-8"))
    summary = report.get("summary", {})
    if not summary.get("policies_evaluated") or not summary.get("resources_scanned"):
        raise ValueError("No policies or resources were evaluated.")
    return result.returncode, report


def markdown_text(value):
    return re.sub(r"([\\`*_\[\]<>])", r"\\\1", " ".join(str(value).splitlines()))


def render_summary(report, scan_type, source, workspace, exit_code):
    summary = report["summary"]
    status = "Findings at high severity or above" if exit_code else "No findings at high severity or above"
    lines = [
        "# StackGen governance scan",
        "",
        f"- Scan type: {markdown_text(scan_type)}",
        f"- Scan path: {markdown_text(source)}",
        f"- Workspace: {markdown_text(workspace)}",
        f"- Result: {status}",
        f"- Policies evaluated: {summary['policies_evaluated']}",
        f"- Resources scanned: {summary['resources_scanned']}",
        f"- Violations: {summary['violations']}",
        "",
        "## Findings",
        "",
    ]
    findings_by_severity = {}
    for finding in report.get("violations", []):
        severity = finding.get("severity", "unknown")
        findings_by_severity.setdefault(severity, []).append(finding)
    if not findings_by_severity:
        lines.append("No violations found.")
    severity_order = ("critical", "high", "medium", "low", "info")
    for severity in sorted(
        findings_by_severity, key=lambda value: severity_order.index(value) if value in severity_order else len(severity_order)
    ):
        lines.extend([f"### {markdown_text(severity.title())}", ""])
        for finding in findings_by_severity[severity]:
            rule = markdown_text(finding.get("rule_id", "Unknown rule"))
            address = markdown_text(finding.get("address", ""))
            attribute = markdown_text(finding.get("attribute", ""))
            message = markdown_text(finding.get("message", ""))
            location = " / ".join(part for part in (address, attribute) if part)
            label = f"{rule} ({location})" if location else rule
            lines.append(f"- **{label}**: {message}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def save_reports(root, scratch, summary):
    runs = root / RUNS_DIRECTORY
    if runs.resolve() != runs:
        raise ValueError(f"The {RUNS_DIRECTORY} directory must not resolve through a symlink.")
    runs.mkdir(parents=True, exist_ok=True)

    # Publish a complete ignore file without replacing one the user already has.
    ignore_file = runs / ".gitignore"
    if not ignore_file.exists():
        with tempfile.TemporaryDirectory(prefix=".setup-", dir=runs) as setup:
            candidate = Path(setup) / "gitignore"
            candidate.write_text("# Local StackGen scan reports\n*\n", encoding="utf-8")
            try:
                os.link(candidate, ignore_file)
            except FileExistsError:
                pass

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    while True:
        run = runs / f"{timestamp}-{secrets.randbelow(1_000_000):06d}"
        try:
            run.mkdir(mode=0o700)
        except FileExistsError:
            continue
        break

    try:
        ignored = subprocess.run(["git", "check-ignore", "--quiet", "--", f"{run.relative_to(root)}/"], cwd=root)
        if ignored.returncode:
            raise ValueError(f"Git is not ignoring {run.relative_to(root)}/. Exclude {RUNS_DIRECTORY}/ before scanning.")
        shutil.copyfile(scratch / "scan.json", run / "report.json")
        (run / "summary.md").write_text(summary, encoding="utf-8")
    except (OSError, ValueError, KeyboardInterrupt):
        shutil.rmtree(run)
        raise
    return run.relative_to(root)


def main():
    parser = argparse.ArgumentParser(description="Scan IaC with StackGen workspace governance policies.")
    parser.add_argument("--workspace", required=True, help="StackGen workspace ID to scan against")
    parser.add_argument("--target", help="Override the policy bundle target (defaults: resource-config for tf, kubernetes-manifest for k8s)")
    parser.add_argument("--type", choices=("tf", "k8s"), default="tf", help="Scan type (default: %(default)s)")
    parser.add_argument(
        "--required-resource-types",
        help=f"Comma-separated Kubernetes resource types that must have policies (Helm default: {DEFAULT_HELM_RESOURCE_TYPE})",
    )
    parser.add_argument("path", type=Path, help="Scan path relative to the repository root")
    args = parser.parse_args()
    try:
        workspace = args.workspace.strip()
        if not workspace:
            raise ValueError("The workspace ID must not be empty.")
        missing = [tool for tool in ("git", "stackgen", "stackgen360guard") if not shutil.which(tool)]
        if missing:
            raise ValueError(f"Missing tools: {', '.join(missing)}.")
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).rstrip("\n")).resolve()
        source = (root / args.path).resolve()
        if args.path.is_absolute() or (source != root and root not in source.parents):
            raise ValueError("The scan path must be inside the repository.")
        manifest_file = args.type == "k8s" and source.is_file() and source.suffix.lower() in (".yaml", ".yml")
        if not source.is_dir() and not manifest_file:
            raise ValueError("Choose a directory, or a YAML file for a Kubernetes scan.")

        with tempfile.TemporaryDirectory(prefix="stackgen-governance-") as directory:
            scratch = Path(directory)
            bundle_path = scratch / "bundle.tar.gz"
            target = args.target
            if target is None:
                target = "kubernetes-manifest" if args.type == "k8s" else "resource-config"
            scan_source = source
            input_type = "terraform-hcl"
            scan_type = "Terraform (.tf files)"
            if args.type == "k8s":
                input_type = "k8s"
                scan_type = "Kubernetes (YAML manifests)"
                charts = find_charts(source) if source.is_dir() else []
                if charts:
                    scan_type = "Helm (rendered Kubernetes manifests)"
                    scan_source = scratch / "rendered"
                    render_charts(charts, source, scan_source)
                required_types = set()
                if args.required_resource_types is not None:
                    required_types = {value.strip() for value in args.required_resource_types.split(",") if value.strip()}
                    if not required_types:
                        raise ValueError("Specify at least one required Kubernetes resource type.")
                elif charts:
                    required_types = {DEFAULT_HELM_RESOURCE_TYPE}
            download_bundle(bundle_path, workspace, target)
            if args.type == "k8s":
                validate_kubernetes_bundle(bundle_path, required_types)
            exit_code, report = scan_policies(scan_source, input_type, scratch)
            summary = render_summary(report, scan_type, source.relative_to(root), workspace, exit_code)
            run = save_reports(root, scratch, summary)
            print(json.dumps(report, indent=2))
            print(f"JSON report: {run / 'report.json'}", file=sys.stderr)
            print(f"Markdown summary: {run / 'summary.md'}", file=sys.stderr)
            return exit_code
    except tarfile.TarError:
        print("Governance scan failed: StackGen did not return a gzip policy bundle.", file=sys.stderr)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Governance scan failed: {error}", file=sys.stderr)
    except KeyboardInterrupt:
        print("Governance scan interrupted.", file=sys.stderr)
    return 3


if __name__ == "__main__":
    sys.exit(main())
