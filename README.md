<p align="center">
  <img src="media/header.svg" width="100%" alt="FCC Studio — your models, prompts and projects in Claude Code">
</p>

<p align="center">
  <a href="https://github.com/timurabi3/fcc/releases/latest/download/FCC-macOS-arm64.dmg"><picture><source media="(max-width: 640px)" srcset="media/mobile-mac.svg"><img src="media/download-mac.svg" width="48%" alt="Download for Mac · Apple silicon · macOS 14+ · DMG"></picture></a>&nbsp;
  <a href="https://github.com/timurabi3/fcc/releases/latest/download/FCC-Windows-x64-Setup.exe"><picture><source media="(max-width: 640px)" srcset="media/mobile-windows.svg"><img src="media/download-windows.svg" width="48%" alt="Download for Windows · Windows 11 x64 · EXE"></picture></a>
</p>

<p align="center">
  <a href="https://timurabi3.github.io/fcc/"><strong>Website</strong></a> · <a href="#get-started">Get started</a> · <a href="https://github.com/timurabi3/fcc/releases/latest">Release notes</a> · <a href="https://github.com/timurabi3/fcc/releases/latest/download/SHA256SUMS.txt">Checksums</a>
</p>

Pick a project and press **Launch**. FCC Studio opens a **real Claude Code session** in your terminal, right in that folder. Choose the model, edit the system prompt or switch between six presets from the same window.

FCC includes a local proxy that runs on your own computer. Connect a provider such as DeepSeek, Anthropic, OpenAI or Kimi with your API key, or use a local model through Ollama or LM Studio.

## Meet the Hacker preset

![FCC Studio switching between Hacker and Coder, inspecting the system prompt and opening the parameter controls](media/hacker.gif)

Choose **Presets → Hacker → Activate** before you ship. One click sets the system prompt, reasoning preferences and workspace profile for a security review. Here’s a prompt to try in Claude Code.

> Review my staged changes for exposed secrets and unsafe defaults. Show the file and line, explain the risk, then suggest a fix and a regression test.

Click **Inspect Prompt** to see the instructions. Switch to **Coder** to implement the fix, **Researcher** to check the evidence or **Writer** to draft a release note. **User** follows your personal preferences. **Raw Passthrough** keeps the original client prompt and turns off global parameter overrides.

## Make the system prompt yours

![Editing the system prompt, saving it and previewing the instructions FCC sends](media/prompt.gif)

Add a rule once, then use it across projects. **Append** keeps the existing instructions and adds yours. **Custom** lets you write your own. You can also save a different prompt for each provider or model.

| Open | What you can do |
| --- | --- |
| **Parameters** | Adjust temperature, reasoning effort and output length. Leave a setting unchecked to keep the client default. |
| **Models** | Pick a default model or route Opus, Sonnet and Haiku requests to different models. |
| **Traces** | Turn on request capture to inspect what FCC sent to the provider. Capture starts off. |

<details>
<summary><strong>See the project picker and model routing</strong></summary>

![FCC Studio project picker with Hacker active](media/studio.png)

![Choosing a default model and optional per-tier routes](media/models.png)

The screenshots and recordings show the Windows interface with sample projects and a local test endpoint. The Mac app uses native macOS controls.

</details>

## Get started

1. **Install FCC Studio.** On [Mac](https://github.com/timurabi3/fcc/releases/latest/download/FCC-macOS-arm64.dmg), open the DMG and drag FCC into Applications. On [Windows](https://github.com/timurabi3/fcc/releases/latest/download/FCC-Windows-x64-Setup.exe), run Setup and open FCC Studio from Start.
2. **Install [Claude Code](https://code.claude.com/docs/en/setup)** if you don't already have it. On Windows, choose **Setup → Install via WinGet** when available.
3. **Choose a provider.** On Windows, select the provider and enter the model ID. On Mac, use `provider/model`, for example `ollama/qwen3-coder`. Add your API key for a cloud model. For a local model, start your model server and use the exact name of a model you have installed.
4. **Open a project.** Pick a folder, select a preset and press **Launch**. Keep FCC open while you work.

The proxy starts with FCC and listens on `127.0.0.1:18082`. A cloud provider receives the requests you route to it and may charge for usage. FCC includes the proxy and its Python runtime. You supply Claude Code and model access.

<details>
<summary>System requirements, settings and installation warnings</summary>

- **Mac** requires Apple silicon and macOS 14 or later. The app is ad-hoc signed and has not been notarized.
- **Windows** targets Windows 11 x64. Setup is unsigned. FCC uses Microsoft Edge WebView2 and offers to install it if missing.
- Both platforms keep settings under `~/.config/fcc-studio` in your user profile. Windows protects newly entered provider keys using your Windows account. The Mac version and older Windows builds store keys in a local plaintext `.env` file. Uninstalling leaves your settings in place.
- To change your provider on Mac, save your changes under **Provider** and reopen FCC.
- Your OS may display a warning or block installation. The [release page](https://github.com/timurabi3/fcc/releases/latest) includes SHA-256 checksums for both installers.

</details>

<details>
<summary>How we test FCC</summary>

We test against a simulated provider on the same machine. The Windows checks use the official Claude Code CLI.

- **Mac 3.1.2** · We checked project search and selection, compact layouts, gateway status, model routing and settings in isolated windows. We also verified the Apple silicon app and its signature from the mounted disk image.
- **Windows 3.1.2** · We installed the [public download on Windows Server 2025 x64](https://github.com/timurabi3/fcc/actions/runs/52276627626). We checked shortcuts, folder selection, settings, key protection, a Claude Code request, prompts, model routing, traces, restart and uninstall.
- **Mac 3.1.1** · We ran [the smoke test](tests/smoke.py) from the mounted disk image on Apple silicon. We also verified that closing the app during startup releases the proxy port and that saved prompts and generation settings survive a restart.
- **Windows 3.1.1** · We installed the public download on [Windows Server 2025 x64](https://github.com/timurabi3/fcc/actions/runs/52255682653). The test covers shortcuts, the project picker, key protection, a Claude Code request, presets, prompts, model routing, traces, restart and uninstall. Our earlier Windows 11 Pro test used version 3.1.0 in an Arm VM with x64 emulation.

</details>

## Built on free-claude-code

**A huge thank-you to [Ali Khokhar (@Alishahryar1)](https://github.com/Alishahryar1), creator of [free-claude-code](https://github.com/Alishahryar1/free-claude-code).** His proxy made FCC Studio possible. It connects Claude Code to other model providers. FCC Studio builds on that foundation with a desktop launcher, visual controls and packaged installers.

[Visit the original project and give it a star →](https://github.com/Alishahryar1/free-claude-code)

FCC Studio is an independent project. The proxy builds on [this MIT-licensed revision](https://github.com/Alishahryar1/free-claude-code/blob/07b30aae31969dc5fccf93e3df9496696be3d7e5/LICENSE). The original license is included in both downloads.
