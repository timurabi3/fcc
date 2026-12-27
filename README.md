# FCC Studio

Choose a project, route Claude Code requests to a model provider, and manage prompts and generation settings from your desktop. FCC runs its bundled proxy on your computer.

## Downloads

| Platform | Installer |
| --- | --- |
| macOS 14+ · Apple silicon | [Download FCC Studio for Mac (.dmg)](https://github.com/timurabi3/fcc/releases/latest/download/FCC-macOS-arm64.dmg) |
| Windows 11 · x64 | [Download FCC Studio for Windows (.exe)](https://github.com/timurabi3/fcc/releases/latest/download/FCC-Windows-x64-Setup.exe) |

[Release notes](https://github.com/timurabi3/fcc/releases/latest) · [SHA-256 checksums](https://github.com/timurabi3/fcc/releases/latest/download/SHA256SUMS.txt)

## First launch

1. On Mac, open the disk image and drag FCC to Applications. On Windows, run Setup and open FCC Studio from Start. macOS uses an ad-hoc signature without notarization. Windows Setup is unsigned. Your OS may display a warning or block launch.
2. Enter a provider/model pair such as `deepseek/deepseek-v4-pro` and your provider key. For local inference, enter `ollama/` followed by a model installed on your running Ollama server.
3. Choose a project folder. FCC starts [Claude Code](https://code.claude.com/docs/en/setup) in a terminal. The CLI is installed separately. FCC opens its setup page if the executable is missing. Keep FCC open while using the proxy.

The installer includes Python, proxy dependencies and the workspace. Model access and local model servers are separate. Requests go to the provider you select. Provider keys are stored in a local plaintext file at `~/.config/fcc-studio/.env` in your user profile. Uninstalling leaves your settings in place.

## Platform features

- **Mac** includes the SwiftUI project picker, role presets, prompt and sampling editors, model routing and workspace.
- **Windows** includes a folder launcher, provider setup, JSON editors for prompts and generation settings, and links to the local workspace and dashboard.
- Both use `127.0.0.1:18082`. To switch providers on Mac, save your changes under **Provider** and reopen FCC.

## Verification and credits

The [integration test](smoke.py) uses a temporary profile and a simulated local model to check startup, routing, prompt injection, token counting and streaming. The [Windows installation test](https://github.com/timurabi3/fcc/actions/runs/52125685211) ran on Windows Server 2025.

The proxy includes modifications to [free-claude-code](https://github.com/Alishahryar1/free-claude-code) by Ali Khokhar. Its MIT license is included in each package. FCC Studio is an independent project.
