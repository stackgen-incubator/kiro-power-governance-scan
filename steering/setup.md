# Set up the StackGen governance scan Power

To install a local copy, open Kiro’s **Powers** panel, choose **Add Custom Power** → **Import power from a folder**, and select the Power’s root directory.

## Check the tools

Check that `stackgen`, `stackgen360guard`, `python3`, and `git` are on `PATH`. If a StackGen binary is missing and Homebrew is available, offer the applicable install command and run it with the user’s approval. Otherwise, tell the user which tools to install.

```sh
brew install stackgenhq/stackgen/stackgen
brew install stackgenhq/stackgen/stackgen360guard
```

For Helm chart scans, also check for `helm` on `PATH`. If it’s missing, offer `brew install helm` where Homebrew is available. Kubernetes YAML can be scanned without Helm.

## Sign in to StackGen

Check the CLI session with `stackgen whoami`. If sign-in is needed, use the server URL already configured in the CLI or ask the user for it. Login fails when no server URL is available, so always pass `--url` explicitly:

```sh
stackgen login --url "https://<your-stackgen-host>"
```

Ask the user to complete the browser sign-in if prompted, then verify the session again with `stackgen whoami`. Use the CLI session for bundle downloads; don’t ask the user to paste a token into chat.
