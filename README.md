# MAGI Control Centre

**[Download for Windows 11 x64](https://github.com/averywsc/MAGI-control-centre/releases/latest/download/MAGI-Control-Centre.exe)** · [Release notes and checksum](https://github.com/averywsc/MAGI-control-centre/releases/latest) · [Voice commands](#what-to-say-or-type) · [Privacy](#voice-and-screen-privacy) · [Build from source](#build-on-windows)

MAGI brings file search, app cleanup and voice controls into one Windows dashboard inspired by *Neon Genesis Evangelion*. Ask Rei to explain an error on screen, find a document by what it’s about or start a focus timer without leaving your current app. Speech, screen analysis and file search run on your PC.

![Tokyo Glass dashboard with file search, cleanup shortcuts, live usage and a command bar](docs/overview.png)

## Get started

You’ll need **Windows 11 x64**, an AVX2-capable CPU, about **5 GB free**, .NET Framework 4.8 and the [WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/). No dedicated GPU, account, API key or administrator access is required to use MAGI.

1. Install [Python 3.12 for Windows x64](https://www.python.org/downloads/release/python-31210/#files) in its default per-user or Program Files location. Both search and Rei look for the `Python312` folder there.
2. Download **MAGI-Control-Centre.exe** from [Releases](https://github.com/averywsc/MAGI-control-centre/releases/latest). The executable is unsigned. To check your copy, run `Get-FileHash .\MAGI-Control-Centre.exe -Algorithm SHA256` in PowerShell from the download folder and compare the result with the release notes.
3. Open the executable and stay online for first setup. MAGI unpacks file search and downloads about **2 GB of models** for Rei. The bottom bar shows progress. You can already search files, check system usage and review caches.
4. When **Ask Rei…** appears, type **help** or tap **Alt+Space** once. Wait for **Listening…** and try “Open Downloads and then start a 25 minute timer.” Tap the shortcut again to stop. The first reply takes longer while the models load.

> **Screen context starts on.** For general questions, Rei reads a fresh image of the display under your pointer. Click the eye beside the input to turn this off and clear the conversation. [How voice and screen data are handled](#voice-and-screen-privacy).

<details>
<summary>First launch or setup taking too long?</summary>

Rei creates a private Python environment and verifies its [model downloads](src/rei/models.json) with SHA-256. After setup you can use Rei offline. If setup fails, check that Python is in the default location and that PyPI, GitHub and Hugging Face are reachable. Click the command field to retry.

For details, open `%LOCALAPPDATA%\MAGI Control Centre\Rei-v1\setup.log`. Removing `ready.txt` from that folder while MAGI is closed forces a fresh check at the next launch. If the microphone is unavailable, check desktop microphone access in Windows Settings.

</details>

## Choose a layout

Switch themes with the half-shaded circle or choose one under **Settings → Appearance**. Your search results, settings and timer carry over between layouts.

### Liquid Glass

Liquid Glass opens as a pinned 388 × 258 panel in the bottom-right corner at 100% zoom. Search, six shortcuts, three usage readings and Rei stay together. Drag the grip at the top left to another corner or choose **Settings → Glass corner**. The app remembers your choice. Use the pin to let other windows cover it. The diagonal arrows toggle a larger panel. File results, cleanup, tools and settings expand from the same corner. Returning home shrinks the panel again. Leaving Liquid Glass restores your previous window layout.

**Blur behind** works even with Windows transparency effects turned off. MAGI samples only the area under the panel, immediately reduces it to a small texture in memory and blurs it. The panel uses neutral highlights. The colours come from the underlying app, and the controls switch between dark and light for contrast. This local visual effect is separate from Rei’s screen context. It saves no images and sends no samples to the language model.

While background blur is active, Windows excludes the MAGI window from compatible screenshots and screen sharing so the backdrop never contains a copy of itself. To show MAGI in a screen share or stop backdrop sampling, use **Settings → Liquid Glass effect → See through**. This mode supports 50–96% opacity. If Windows cannot exclude the window, MAGI uses see-through mode automatically.

![Corner panel over a synthetic grey background](docs/liquid.png)

### Tokyo Glass and NERV Tactical

**Tokyo Glass** pairs a twilight skyline with a full dashboard. Dock it on the right to keep shortcuts and readings beside your work.

**NERV Tactical** uses compressed Japanese type, a honeycomb grid and amber readouts. The three-core sequence represents one operation. Melchior identifies the request, Balthasar shows it can proceed and Casper reports the outcome. The animation visualises the command flow, with one local language model. Close it with the × to see the underlying task.

![NERV Tactical dashboard](docs/tactical.png)

## Getting around

| Control | What it does |
| --- | --- |
| Ctrl and +, − or 0 | Zoom in, out or reset. Ctrl+wheel and the top bar controls also work. Zoom is saved from 70% to 130%. |
| Ctrl+K | Search the chosen folders. Choose a result to reveal it in File Explorer. The MAGI diagram also opens file search. |
| Ctrl+J | Type a command or question. Typed requests have no spoken reply. |
| Alt+Space | Tap once to talk from any app. No need to hold it. Tap again to stop. This takes over the Windows system-menu shortcut. Other apps that bind it may conflict. Alt+Tab is unchanged. |
| Side panel | Dock on the right. Pin to stay above other apps or use the expand icon to return. |
| F11 / Esc | Toggle full screen / dismiss a result or return home. |
| Routines | Review Focus, Gaming or Night options, or restore the last settings. The sliders icon opens these in the side panel. |
| Performance | See processor, memory and storage use. Open Task Manager or Windows settings. App memory estimates can overlap. |
| My tools | Change any of six shortcuts, write notes, manage tasks or set a timer. Keep MAGI running for timer alerts. |
| Settings | Edit your name, film texture, audio, spoken replies, battery and usage alerts, or search folders. |

**Alt+Space** opens a floating voice window when MAGI is minimised or another app covers the large dashboard. Liquid Glass uses the existing corner panel while it is visible. Click its text to expand. It tucks away after the reply. File results, requested pages, cleanup and approvals bring the main window forward. The optional sound switch controls clicks, the wake chime and confirmation sounds. Spoken replies have their own switch.

![Floating voice window](docs/voice.png)

## What to say or type

“Hey Rei” is optional after activation. There is no always-on microphone. Combine up to six actions with “then” or “and then”, for example “open Downloads and then start a 25 minute timer”. For file queries use “and then” to separate a new action from the search words. A failed or cancelled step stops later steps. Already completed changes remain.

| Task | Examples |
| --- | --- |
| Appearance | Switch to Evangelion mode · Use NERV Tactical · Switch to clean mode · Switch to Tokyo Glass · Switch to Liquid Glass |
| Volume | Set volume to 40% · Lower volume · Raise volume by 10 · Mute audio · Unmute |
| App volume | Turn down Chrome · Set Spotify volume to 30% · Mute Edge · Unmute Discord. Use an app with an active audio session. |
| Playback | Play music · Pause music · Resume · Stop playback · Next track · Skip track · Previous song · What song is playing? |
| Display | Set brightness to 50% · Dim the screen · Raise brightness by 10 · Switch Windows to dark mode · Use light mode · Toggle Windows theme |
| Apps | Open Apple Music · Choose a program · Open File Explorer · Open Spotify · Launch Chrome · Open Notepad · Open Calculator · Open Task Manager · Open Settings. Rei checks open windows, your My tools shortcuts, Windows apps, Start menu shortcuts and registered executable paths. It recognises aliases and asks you to pick uncertain matches. Only apps available on your PC can open. |
| Windows locations | Open Downloads · Documents · Desktop · Pictures · Music · Videos · Recycle Bin · Startup apps · Storage settings · Power settings. Say “open” first. |
| Files | Find travel budget · Search my files for receipts · Search my files for what I just copied · Find large files |
| Laptop | Check battery · Show memory usage · Check CPU · Check storage · Open performance · Clear temp cache · Clear Discord cache · Free up space |
| Workspace | Snap window left · Snap window right · Clear my screen · Minimise everything · Show desktop · What apps are open? · Close Discord · Close heavy background apps · Free up memory · Lock my PC |
| MAGI pages | Open home · Open file search · Open my tools · Open tasks · Open notes · Open focus timer · Open MAGI settings · Open admin tools · Open Device Manager · Open services · Open Resource Monitor |
| Timer | Start a 15 minute timer · Pause timer · Resume timer · Stop timer · Reset timer. Use 1–99 minutes. |
| Routines | Focus mode · Gaming mode · Performance mode · Night mode · Restore settings · Undo last routine |
| Screen | Read my screen · What’s this error on my screen? · Summarise what I’m looking at · Describe my screen · Where should I click? · What colour is this? |
| Offline questions | What is a CPU? · Explain the difference between memory and disk space. Small models can get facts wrong. |

Direct commands use local rules. Unmatched questions go to Qwen. The model generates text only. Its answers, clipboard contents and on-screen instructions cannot run commands. To snap the intended app, leave it active and use Alt+Space. Typed snapping tries the previous visible window. Players must support Windows media controls. Brightness targets the first supported display and has a 5% minimum. Some external panels and elevated windows cannot be controlled.

## Administrator access

Ask **“Do you have admin access?”** or type **admin status** to check the current session. MAGI answers from the Windows access level it detected at launch. There is no separate Rei account.

**Settings → Administrator tools → Ask for admin on launch** saves a preference on this PC. When enabled, MAGI requests elevation through Windows on each normal launch. Decline the prompt to continue with standard access for that session. Turn the setting off and reopen MAGI to stop requesting elevation. The setting does not change Windows security settings or start MAGI at sign-in.

Say **“Choose a program”** to pick a Windows executable in the file browser. This also works for programs missing from the Start menu. If a name sounds unclear, Rei offers possible matches. An elevated launch asks you to review the selected program before it runs.

**Settings → Administrator tools** opens shortcuts to Device Manager, Services and Resource Monitor. **Restart as administrator** asks for confirmation and then uses the standard Windows elevation prompt. If you approve, MAGI and its local workers run elevated until you close them. A shield in the title bar indicates this state. The launch preference defaults to off on a new installation.

Only use this with a trusted copy and trusted local packages. Elevated programs, including shortcuts launched by them, can affect your whole PC. Rei asks you to review elevated launch and control requests. Voice commands use a fixed set of tools. The model cannot run arbitrary shell scripts.

## Routines and alerts

* **Focus** starts a timer, dims the display and tries to enable Do not disturb using the named Windows 11 notification control. The default is 25 minutes and a 10-point reduction. Choose distractions to close before starting. If Windows uses another language or does not expose that control, Rei asks you to use Notifications.
* **Gaming** releases Rei’s cached models, requests the High performance power plan or Best performance mode if available, asks selected windows to close and scans temporary files. Windows or the laptop manufacturer may restrict power changes. Review the scan and confirm any removal. Memory released depends on the apps that actually close.
* **Night** caps brightness at 20% and volume at 15% by default and selects Windows dark colours. Lower existing values stay low. Custom limits, focus time and dimming persist.
* **Restore settings** restores values captured before the most recent routine. It cannot reopen closed windows, restore recycled files or rewind timers. A later routine replaces the restore point.
* **App review and lock** require confirmation. No app is preselected. MAGI sends a normal close request to the selected window after rechecking its identity. Save work first. It never force-kills background processes or services.
* An in-app alert offers to review apps if processor or memory use exceeds 90% for 30 seconds, or dim the screen below 15% battery while unplugged. Alerts have a ten-minute cooldown per condition. They wait while a dialog or request is active.

## Voice and screen privacy

The shortcut filters for Alt+Space without logging keystrokes. Tap it or click the microphone. Silero waits about eight seconds for speech and detects a pause after roughly half a second. Each recording is limited to 30 seconds. With **Listen for follow-ups** enabled, the microphone reopens after playback. Ask the next question without pressing anything. Say **stop listening**, click Stop, tap Alt+Space again or let the listening window expire. The microphone stays closed while idle. With speakers on, other people near the microphone may be heard during a follow-up.

Faster Whisper transcribes in English. Kokoro uses the af_heart voice at 1.45× by default. Set voice speed between 0.9× and 1.9×. Spoken text appears as each sentence begins playing. Spoken replies are capped at 550 characters. The rest is visible in the app.

**Screen context is on by default.** Each general question and follow-up uses a fresh frame of the monitor under your pointer. MAGI asks Windows to exclude the panel from the capture without hiding, moving or reopening it. Windows OCR reads text. For visual questions, [SmolVLM-500M](https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF) also estimates colours, objects and layouts locally with llama.cpp. Direct commands like changing volume skip screen analysis. Rei does not record a continuous video. Click the eye next to the command input to stop using the screen and forget the current conversation. Screen interpretation can be wrong, especially for small or obscured controls.

Audio, frames and conversation history are not written to disk by the assistant. Replies can include sensitive information and may be spoken aloud. Up to four recent question/answer pairs are used as context. Voice context clears when the session ends. Typed context expires on the next request after two minutes of inactivity. Clipboard search places up to 180 characters in the visible search field.

## Search coverage and privacy

The search worker uses [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) on the CPU through [ONNX Runtime](https://onnxruntime.ai/). It ranks related results and exact matches locally. The executable includes the model, tokenizer and Python packages. Search needs no account, external API or separate model server.

* **Find files → Folders** controls the folders to scan. The defaults are Desktop, Documents, Downloads, Pictures, Music and Videos when present. Add local folders for other locations. Refresh after making file changes.
* Name search covers up to 160,000 files. MAGI skips links, hidden and system files, online-only files, common dependency directories and several temporary file types. Results show the top 150 matches.
* Related searches use up to the 5,000 most recently modified files. With **Search inside documents** enabled, MAGI can read the beginning of eligible TXT, Markdown, CSV, DOCX and PDF files among the newest 1,200. The file limit is 8 MiB. PDFs use page one. Image contents and scanned text are outside the search scope.
* The worker builds its search index in memory on each launch and refresh. File names become available first. Related results fill in as the low-priority worker runs. Initial indexing can take several minutes on a busy machine.
* Preferences, shortcut paths, tasks and notes are saved in plain text under `%LOCALAPPDATA%\MAGI Control Centre`. Use **Settings → Saved notes and settings → Open folder** to open that folder. On first use, MAGI can import a previous installation's saved preferences. Changes made later in the two apps are separate.

## How cleanup works

**Clean up** groups cache files by app. Type a name to filter the results, use **Clear** on one row or **Select visible** to review several apps together. By default, both creation and modification dates must be over seven days old. **Include recent app cache** or a command like “clear Discord cache” includes newer cache entries for review. Scanning never removes anything.

MAGI looks for recognised Chromium cache file names in Cache/Cache_Data, Code Cache/js and Code Cache/wasm. It checks Chrome, Edge, Brave, Vivaldi, Opera and compatible app folders directly under local or roaming AppData. Examples include Discord, VS Code and GitHub Desktop. Only supported layouts with eligible files are listed. Temporary files are restricted to old .tmp files at the top level of Local Temp. The scanner excludes links, hidden, read-only, offline and system files, directories, empty files and files at least 500 MiB in size. It leaves cookies, saved passwords, personal downloads and app databases alone.

Close the relevant apps first. MAGI rechecks file locations and skips locked or changed entries. Windows asks for confirmation before moving files to the Recycle Bin. Check any extra prompts, especially when the bin is disabled or full. Empty the bin to reclaim the space.

## Build on Windows

Use x64 Windows 11, x64 Python 3.12 with the Python launcher, .NET Framework 4.8 and the Microsoft Edge WebView2 Runtime. The search worker looks under the standard per-user or Program Files Python312 installation directories. The build uses the bundled .NET Framework C# compiler.

From the repository root, run the following in PowerShell.

```powershell
.\build.ps1
```

The build produces `dist\MAGI Control Centre.exe`. The release asset uses hyphens in the filename. The first build downloads the pinned WebView2 SDK, tokenizer, model and Python wheels into an isolated build directory. The SDK and model downloads are checked against fixed SHA-256 digests. The `.build` cache and `dist` binary stay outside Git. Rebuild after changing the source or art. Recreate the build cache after changing package versions.

To use a specific 64-bit Python 3.12 interpreter, pass `-PythonExe` with the path to `python.exe`. The [release workflow](.github/workflows/release.yml) builds on Windows when [VERSION](VERSION) changes on `main`. It publishes the executable and its SHA-256 checksum under the matching version tag.

### Tests

For the built-in smoke test, run the following.

```powershell
.\build.ps1 -TestBuild
```

The test build uses synthetic files and a separate profile. It disables the global hotkey, microphone and recycling. It exercises search through Rei, cache eligibility, theme switching, alerts, confirmations and window layouts. Look in `.build` for captures and `qa.log`. The assistant tests below use a generated speech sample and a fixed error message. They briefly register a keyboard listener, use real local models and mock settings changes, app closures and speaker playback. The desktop tests compare moving coloured stripes and a neutral grey field behind the panel, check the compact geometry and verify that a screen read does not hide or replace the window. No personal screen capture is saved.

```powershell
& "$env:LOCALAPPDATA\MAGI Control Centre\Rei-v1\venv\Scripts\python.exe" -I -B -X utf8 tests/test_rei.py
```

The desktop host and search live in `src/magi.cs`, `src/services.cs` and `src/engine.py`. The assistant bridge is `src/assistant.cs`. The native desktop overlay is in `src/glass.cs`. See `src/rei/` for model setup, intent parsing, Windows controls, audio and reasoning. The dashboard and command surfaces are local HTML, CSS, JS and SVG under `src/`.

## Art direction and credits

This is an unofficial fan project inspired by the control-room displays in *Neon Genesis Evangelion*. [Peiran Tan's study of the typography](https://www.thetype.com/en/2019/12/29733/) describes the compressed Japanese display type and capitalised Latin lettering used in NERV interfaces. [The Fontworks interview](https://route2015.evastore.jp/interview/01/2/) discusses the original choice of Matisse EB.

This project uses [Shippori Mincho ExtraBold](https://github.com/fontdasu/ShipporiMincho) under the [SIL Open Font License](assets/OFL.txt). The Japanese heading 総合管制室 means “central control room”. The independent cityscape in [assets/sunset.png](assets/sunset.png) was generated with the built-in OpenAI image tool using [this prompt](docs/art-prompt.txt). The diagram, scanlines, brackets and hexagonal overlays are implemented in SVG and CSS.

The MiniLM model is distributed under the [Apache 2.0 licence](assets/MiniLM-LICENSE.txt). The app includes the WebView2 SDK notices, the font licence and the packages' bundled metadata and licence files. The local data folder contains these alongside the extracted components.

[DM Sans](assets/dm-sans-OFL.txt) and [Newsreader](assets/newsreader-OFL.txt) are local, variable Latin fonts from Fontsource under the SIL Open Font License.

### Reference implementations

| Project and inspected revision | Use in MAGI |
| --- | --- |
| [Handy](https://github.com/cjpais/Handy/tree/da0efb5e43273ce8bd5901362079726b9843d62d) | Python adaptation of the Rust smoothed speech detector, with a rolling lead-in, minimum onset and pause timer. The shortcut uses a single activation path. [MIT notice](docs/licenses/Handy.txt). |
| [OpenJarvis](https://github.com/open-jarvis/OpenJarvis/tree/2bc027f03841aa826acdfe744d896a57f007cd35) | Adapted the executor’s start/end events and bounded tool results for a single local worker. [Apache 2.0](docs/licenses/OpenJarvis.txt). |
| [J.A.R.V.I.S.2.0](https://github.com/ganeshnikhil/J.A.R.V.I.S.2.0/tree/fec1d59e3f7fbf59b2bffdaa4a82e1b399a702b9) | Design reference for named desktop actions and arguments. MAGI implements its own restricted dispatcher. |
| [MAGI-System](https://github.com/hirakujira/MAGI-System/tree/b895eb6be5fd496ae896c578343fbb4b46147382) | Visual reference for the triangular arrangement, warm palette, grid, staged voting and result colours. The inspected revision had no published code licence. MAGI’s SVG, CSS and behaviour were written independently. [View the result](docs/deliberation.png). |
| [screenpipe](https://github.com/screenpipe/screenpipe/tree/001ff61f988bb553f3c6954656ab6f1b50f89157) | OCR worker reference. MAGI uses [MSS](https://github.com/BoboTiG/python-mss) and Windows OCR for one requested frame. |
| [Kokoro](https://github.com/hexgrad/kokoro/tree/dfb907a02bba8152ca444717ca5d78747ccb4bec) | Local speech synthesis through [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) with the int8 Kokoro v1 weights. [Apache 2.0](docs/licenses/kokoro.txt). |

### Models and dependencies

Rei runs [Qwen2.5-1.5B-Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) through [llama-cpp-python](https://github.com/abetlen/llama-cpp-python). The small CPU model keeps memory available for other apps. [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) supplies [Silero VAD](https://github.com/snakers4/silero-vad) and uses [base.en](https://huggingface.co/Systran/faster-whisper-base.en) for transcription. See [model locations and checksums](src/rei/models.json) and [package versions](src/rei/requirements.txt).

The Windows bridge uses pynput, pywin32, pycaw, pyperclip, psutil, screen-brightness-control, uiautomation, Python/WinRT and sounddevice. Windows, its OCR engine and the existing Microsoft WebView2 runtime are platform dependencies. No paid service is used.
