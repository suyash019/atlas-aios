# Atlas

**A Thinking and Learning Assistant for Suyash** · Personal AI operating system

I built Atlas so I could switch assistants without losing the thread of a project. It connects the notes I study, the decisions I make and the work I still need to do.

[Watch the 83-second walkthrough](#watch-the-walkthrough) · [Run the demo](#run-the-demo) · [Explore the architecture](#how-atlas-works) · [Read the engineering notes](docs/design.md) · [Verify the build](#verification)

![Codex · Astra showing the galaxy, sample priorities, activity and project skills](docs/astra.svg)

> **Synthetic demo.** All notes, projects, tasks, skills and activity shown here are fictional. Guided Chat uses prewritten replies with working citations. The demo runs without accounts, API keys or an Obsidian vault.

## Watch the walkthrough

**“Hey Atlas, let’s pick up the bike demand project. Where did we leave off?”**

Start on Home and watch the same notes take shape in Astra’s galaxy and Claude’s brain. Open Bike demand and follow a model comparison from a weekly average to a question about rainy commutes. The conversation ends back in Workspace with a test to run.

[![Atlas questioning whether the forecast was available at dispatch](docs/voice.svg)](app/watch.html)

Select **Voice demo** on Home or in Chat to play the conversation yourself. The orbit responds to each speaker. Pause, skip an exchange or open the source under a reply to check the evidence. The demo never requests microphone access.

The walkthrough uses interface captures and the same particle renderer as the app. Both voices are synthetic, generated locally with [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M). Puck plays the analyst and Fable plays Atlas.

[Download the standalone video player](app/watch.html) using **Download raw file** on GitHub, then open the saved HTML in a browser. The file includes the video, English captions and a transcript. If you have the repository, open `app/watch.html` directly or select **Watch the walkthrough** on Home or in Chat.

## Why I built it

I was already using Obsidian to give AI assistants context. The slow part was figuring out which pieces to bring into each conversation. A project might have a study note explaining a method, a later experiment that changed my mind and a task to check an assumption. If I pasted only the study note, the assistant missed the decision.

Atlas keeps that context with the project. I can open a source, see how it connects to other notes and pick up the next task from the same workspace. The model can change while the evidence stays accessible.

## Run the demo

Download and extract the repository or clone it. From the repository root, run this command with Python 3.9 or later.

```sh
python3 demo.py
```

The launcher opens a browser on a random loopback port. If you prefer to open the printed address yourself, use `python3 demo.py --no-browser`. The demo uses the Python standard library and browser APIs. No package install is required.

### Follow one decision in a minute

1. **Home** · Switch from **Codex · Astra** to **Claude · Opus**. Rotate the map and open a bright point. Both layouts contain the same 80 notes and 8 skills.
2. **Chat** · Choose the first prompt about picking up the bike demand project. Follow **Continue the conversation** and open the two sources for each reply. In the third exchange, check which hours the data covers.
3. **Workspace** · In the final reply, read **Test the weather rule** and select **Open project**. Find **Validate the bike forecast** under Priorities. Check it off and return Home to see the updated status.

Choose **Synthetic demo → Reset sample workspace** to start over. Stop the server with Ctrl+C. A fresh launch starts a new session.

## Two views of one workspace

![Claude · Opus displaying the same synthetic workspace as a three-dimensional brain](docs/claude.svg)

Teal circles open notes. Violet diamonds open reusable skills. The surrounding particles give the map shape. Drag to rotate, scroll or pinch to zoom, and double-click to reset. Keyboard users can focus the map and use the arrow keys, +, − and Home. Every record is also available in Workspace.

| From a question to its sources | From a source to a project |
| --- | --- |
| [![Guided Chat recalling the project decision and linking to two notes](docs/chat.svg)](docs/chat.svg) | [![Bike demand workspace with priorities and linked study notes](docs/workspace.svg)](docs/workspace.svg) |
| Try a worked backpropagation example, diagnose overfitting or plan a small product pilot. | Inspect the evidence, follow related concepts and update a task. |

## How Atlas works

![Personal system architecture showing project memory, context selection, routing, voice and reviewed actions](docs/architecture.svg)

The diagram describes my personal installation. This repository contains the interactive showcase and selected implementation code. The table separates the two.

| Capability | Personal installation | Runnable demo |
| --- | --- | --- |
| Project memory | Obsidian notes, decisions, tasks and an index for text and semantic search | A fixed set of [linked records](app/workspace.mjs) and tab-local task state |
| Knowledge maps | Notes and skills projected onto two interactive 3D layouts | The [Atlas renderer](app/sky.mjs) operating on synthetic records |
| Assistant routing | Codex and Claude Code with an optional Jev route check | Two visual modes with the same guided questions |
| Voice | Local MLX Whisper transcription and Kokoro speech synthesis | [Documented voice path](docs/design.md#voice-and-routing) |
| Skills and automation | Reusable procedures and recurring checks | Eight inspectable skill examples and synthetic activity charts |

## Privacy

The personal Obsidian vault, original study materials, private history, account settings and voice recordings are excluded. All screenshots come from the synthetic demo. The activity charts illustrate a fictional twelve-week period and are independent of GitHub contributions.

The [local server](demo.py) serves ten named assets. It has no upload route, provider credentials or connection to a notes directory. The browser keeps task changes in session storage. [See the isolation checks](docs/design.md#isolation-and-failure-cases).

## Verification

Run the standard-library Python tests and the JavaScript data and geometry tests with Node.js 20 or later.

```sh
python3 -B -m unittest discover -s tests
node --test tests/data.test.mjs
```

For the optional browser walkthrough, install Playwright in a development environment.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 -B tests/browser.py
```

The walkthrough starts the launcher with a temporary home, blocks external page requests, tries every question in both views and checks the citations, task state and layout at six widths.
