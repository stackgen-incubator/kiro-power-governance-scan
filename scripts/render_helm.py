"""Lint local Helm charts and render Kubernetes manifests without a cluster."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys


def find_charts(source):
    if (source / "Chart.yaml").is_file():
        return [source]
    return sorted(chart.parent for chart in source.glob("*/Chart.yaml") if chart.is_file())


def render_charts(charts, source, output):
    if not charts:
        raise ValueError(f"No Helm charts found in {source}.")
    if not shutil.which("helm"):
        raise ValueError("Helm is required to lint and render charts.")
    output.mkdir()
    for chart in charts:
        chart_file = (chart / "Chart.yaml").resolve()
        if source not in chart_file.parents:
            raise ValueError(f"Chart path escapes the Helm directory: {chart}")
        subprocess.run(["helm", "lint", "--strict", str(chart)], check=True, stdout=sys.stderr, timeout=60)
        subprocess.run(
            [
                "helm", "template", chart.name, str(chart), "--namespace", "governance-demo",
                "--include-crds", "--output-dir", str(output / chart.name),
            ],
            check=True,
            stdout=sys.stderr,
            timeout=60,
        )
    if not any(output.rglob("*.yaml")) and not any(output.rglob("*.yml")):
        raise ValueError("Helm produced no Kubernetes manifests.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Helm chart or directory containing Helm charts")
    parser.add_argument("output", type=Path, help="New directory for rendered manifests")
    args = parser.parse_args()
    source = args.source.resolve()
    try:
        render_charts(find_charts(source), source, args.output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(3, f"Helm rendering failed: {error}\n")


if __name__ == "__main__":
    main()
