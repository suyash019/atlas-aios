# Atlas

**A Thinking and Learning Assistant for Suyash**

Atlas is a personal AI operating system for learning and project work. It connects my Obsidian notes, decisions and next steps so I can switch assistants and pick up a project where I left off.

**[Download the 1080p video](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/Atlas.mp4)** · **[Try the offline demo](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/watch.html)** · [How it works](#how-atlas-works) · [Engineering notes](docs/design.md)

[![Atlas Home with Astra’s 3D galaxy, linked notes, project priorities and a voice chat button](docs/astra.svg)](https://github.com/suyash019/atlas-aios/releases/tag/demo-v1)

> **Synthetic demo.** The notes, projects and activity are fictional. Voice and chat follow a scripted conversation with clickable sources. The demo runs offline without an account, microphone, API key or access to my personal vault.

## A conversation that changes the experiment

> **Analyst** &nbsp; So why don’t we just switch to the network whenever it rains?
>
> **Atlas** &nbsp; The van leaves at seven. How would the driver know it’s going to rain at eight?

In the sample bike rental project, Lasso makes the smallest error across the week. During the 24 rainy hours, the neural network does better. Switching models based on observed rain looks promising until you ask what the dispatcher knew at the time.

Atlas brings the conversation back to the source note. The revised experiment uses the forecast available at seven, tests the rule on a held-out week and scores the morning commute separately.

[![Voice replay showing Atlas questioning the weather assumption and linking to the dispatch note](docs/voice.svg)](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/Atlas.mp4)

| Choose a format | What you get |
| --- | --- |
| [Original MP4](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/Atlas.mp4) · [English captions](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/Atlas.vtt) | 72 seconds at 1920 × 1080 and 30 fps. Save both files together for players that support WebVTT. |
| [Interactive walkthrough](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/watch.html) | Open the downloaded HTML file in a browser. Select **Play walkthrough** for both maps or **Talk with Astra** to jump into the conversation. |
| [Run from source](#run-from-source) | Explore the project files, run the tests and rebuild the standalone demo. |

## Why I built Atlas

I was already using Obsidian to give AI assistants context. The hard part was deciding what to bring into each conversation. A study note might explain a method, a later experiment might change my mind, and a task might record what I still needed to check. Copying just the study note left out the decision.

I built Atlas to keep those pieces together. A question starts in a project, the answer links back to evidence, and the next task stays with the decision that prompted it. That makes it easier to question an earlier assumption, even when I switch assistants.

## Explore the workspace

Switch between **ChatGPT · Astra** and **Claude · Opus** on Home. The galaxy and brain show the same 80 notes and 8 skills. Drag to rotate, scroll or pinch to zoom, and select a teal circle or violet diamond to open a record. In Workspace, filter the same records by project, notes or skills.

![Claude’s brain view of the same synthetic workspace](docs/claude.svg)

| Follow a question to its sources | Follow a source to a task |
| --- | --- |
| [![Guided Chat with the weekly model comparison and two source notes](docs/chat.svg)](docs/chat.svg) | [![Bike demand workspace with priorities and linked study notes](docs/workspace.svg)](docs/workspace.svg) |
| In **Chat**, pick the bike forecast. On the third exchange, check whether the evidence covers rainy mornings. | In the final reply, open **Test the weather rule** and choose **Open project**. Check off **Validate the bike forecast** under Priorities. |

## How Atlas works

The diagram shows the personal installation. This repository includes the interactive interface, synthetic workspace, local launcher and tests. The live assistant integrations and personal data stay separate.

![How Atlas selects project context, routes requests and returns answers with sources](docs/architecture.svg)

| Capability | Personal installation | Included here |
| --- | --- | --- |
| Project memory | Obsidian notes, decisions, tasks and an index for text and semantic search | [Linked records](app/workspace.mjs), source navigation and tab-local task state |
| Knowledge maps | Interactive 3D views of notes and skills | [Canvas renderer](app/sky.mjs) with stable positions, rotation, zoom and reduced motion |
| Assistant routing | Codex and Claude Code with an optional Jev route check | Two visual modes with the same guided questions and citations |
| Voice | Local MLX Whisper transcription and Kokoro speech synthesis | [Synchronized replay](app/voice.mjs) and [audio-reactive particles](app/orb.mjs). Puck and Fable are synthetic [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) voices. |
| Skills and automation | Reusable procedures and recurring checks | Eight inspectable skills and fictional activity charts |

[Read the engineering notes](docs/design.md) for the retrieval and routing decisions, map geometry, audio timing and isolation tests.

## Privacy

The personal Obsidian vault, original study materials, private conversations, credentials and voice recordings are excluded. All screenshots and video use the synthetic workspace. The activity charts illustrate a fictional twelve-week period independent of GitHub contributions.

The [launcher](demo.py) serves a fixed list of files on the loopback interface. It has no upload route or connection to a notes directory. Task changes last for the current browser session. Choose **Synthetic demo → Reset sample workspace** to start over.

## Run from source

With Python 3.9 or later, run the following from the repository root.

```sh
python3 demo.py
```

The launcher opens the demo in your browser. Use `python3 demo.py --no-browser` to print the local address instead. Stop the server with Ctrl+C. The demo uses the Python standard library and browser APIs.

After changing the interface or narration, run `python3 bundle.py` to rebuild [the standalone HTML](app/watch.html).

### Verification

Run the Python tests and the JavaScript tests with Node.js 20 or later.

```sh
python3 -B -m unittest discover -s tests
node --test tests/*.mjs
```

For browser checks, install Playwright in a development environment.

```sh
python3 -m pip install playwright
python3 -m playwright install chromium
python3 -B tests/browser.py
```

The browser suite uses a temporary home directory, rejects external requests and checks both maps, guided conversations, citations, task state and voice playback across six screen widths.
