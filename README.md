# Atlas

**A Thinking and Learning Assistant for Suyash**

Atlas is the **thinking partner and voice assistant** I built for myself. It’s a personal AI operating system that connects my Obsidian notes, decisions and tasks so I can talk through an idea, challenge an assumption and pick up where I left off.

I’m sharing a demo with synthetic notes and projects so you can explore how Atlas works. My own Atlas began as a private Mac app and now works inside Claude Code and Codex. It looks up what I said and decided before. It stays private because my Obsidian vault includes personal writing and notes on proprietary projects.

**[Try Atlas in your browser](https://suyash019.github.io/atlas-aios/)** · [Test the forecast](https://suyash019.github.io/atlas-aios/#forecast) · [How it works](#how-atlas-works)

https://github.com/user-attachments/assets/f0c9c636-d5d1-4f36-b34f-7867f8ddef25

**Morning with Atlas** · 1:21 · [English captions](docs/morning-with-atlas.vtt) · [Build a voice assistant](#building-a-voice-assistant-like-atlas)

You can explore the workspace and replay the conversation in your browser without a download, microphone or API key.

## The question that changed the experiment

> **Analyst** &nbsp; I was thinking we could just switch to the neural net on rainy days.
>
> **Atlas** &nbsp; But the vans leave at seven. How would we know it’s going to rain at eight?

Across the 24 rainy hours in the sample week, the neural network missed demand by **7 bikes per hour** on average. Lasso, the simpler model, missed by **10**. Switching models on rainy days sounds sensible until you realize the team recorded the rain *after* the vans left.

Atlas brings up the [experiment note](app/workspace.mjs#L265-L268). We revise the test to use the forecast available at seven, count false alarms and missed showers, and check whether one storm accounts for most of the advantage.

## Why I built Atlas

I liked how Tony Stark could walk back into his workshop and pick up a conversation with JARVIS in the middle of a problem. That was the inspiration for Atlas. I wanted to say *“Can we pick up the bike forecast?”* and spend the next minute thinking about the experiment.

I was already using Obsidian to give AI assistants context. The result of an experiment might be in one note, the reason I chose a model in another, and the next test on a task list. Atlas keeps those pieces connected so I can switch assistants without rebuilding the context by hand.

## Try it yourself

1. **[Test the forecast](https://suyash019.github.io/atlas-aios/#forecast).** Leave missed showers at six. Raise false alarms from 12 to 64 and see when Lasso takes the lead. Open the test note to check the proposed experiment.
2. **[Talk through a decision](https://suyash019.github.io/atlas-aios/).** Select **Talk with Astra** or **Talk with Opus** on Home. Open a source during the replay to pause and inspect the evidence.
3. **[Follow the evidence](https://suyash019.github.io/atlas-aios/#chat).** Choose the bike forecast in guided chat. Open **Test the weather rule** in the final reply, choose **Open project**, then check off **Validate the bike forecast** under Priorities.

For offline use, [download the original walkthrough](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/watch.html) or [run the latest version locally](#run-from-source).

| ChatGPT · Astra | Claude · Opus |
| --- | --- |
| [![Astra’s galaxy of linked notes and skills](docs/astra.svg)](docs/astra.svg) | [![Claude’s brain view of the same workspace](docs/claude.svg)](docs/claude.svg) |

Both maps show the same 80 notes and 8 skills. Drag to rotate, scroll or pinch to zoom, and select a teal circle or violet diamond to open a record.

| Voice replay | Guided chat | Project workspace |
| --- | --- | --- |
| [![Atlas asks what the driver knew at dispatch](docs/voice.svg)](docs/voice.svg) | [![Model comparison and linked sources](docs/chat.svg)](docs/chat.svg) | [![Bike demand priorities and study notes](docs/workspace.svg)](docs/workspace.svg) |

## How Atlas works

The diagram shows my original app. The repository includes the interface, synthetic workspace, local launcher and tests. Live assistant integrations and personal data stay separate.

![How Atlas selects project context, routes requests and returns answers with sources](docs/architecture.svg)

| Capability | My original app | Included here |
| --- | --- | --- |
| Project memory | Obsidian notes, decisions, tasks and an index for text and semantic search | [Linked records](app/workspace.mjs), source navigation and tab-local task state |
| Knowledge maps | Interactive 3D views of notes and skills | [Canvas renderer](app/sky.mjs) with stable positions, rotation, zoom and reduced motion |
| Assistant routing | Codex and Claude Code with an optional Jev route check | Two visual modes with the same guided questions and citations |
| Voice | Local MLX Whisper transcription and Kokoro speech synthesis | [Synchronized replay](app/voice.mjs) and [audio-reactive particles](app/orb.mjs). Puck and Fable are synthetic [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) voices. |
| Skills and automation | Reusable procedures and recurring checks | Eight inspectable skills and fictional activity charts |

[Read the engineering notes](docs/design.md) for the retrieval and routing decisions, map geometry, audio timing and isolation tests.

The [Python workspace](docs/workspace.md) answers questions from the same fictional notes and cites them. It also brings a decision back when its date arrives or the evidence behind it changes.

[Run from source](#run-from-source) · [Original guided walkthrough and captions](https://github.com/suyash019/atlas-aios/releases/tag/demo-v1)

### Building a voice assistant like Atlas

You can try [Fish Audio](https://fish.audio/) or run [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) locally, as I did for the offline demo. The hosted recording is separate from the source code.

Start with a question, a reply and one source note. Record the start and end of each line, then use the [audio clock](app/voice.mjs) to keep the transcript, source and [animation](app/orb.mjs) in sync when someone pauses or skips ahead. For live input, add local speech recognition with [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper).

Keep API keys on the server and private notes out of hosted speech requests. Check the [provider’s terms](https://fish.audio/terms/) and permissions for the voices you choose before sharing recordings.

## Privacy

My Obsidian vault, original study materials, private conversations, credentials and personal recordings stay private. All screenshots and video use the synthetic workspace. The activity charts illustrate a fictional twelve-week period independent of GitHub contributions.

The [launcher](demo.py) serves a fixed list of files on the loopback interface. It has no upload route or connection to a notes directory. The browser preview keeps changes in memory until you reload. The local launcher keeps them in the current tab for the session. Choose **Synthetic demo → Reset sample workspace** to start over.

## Run from source

With Python 3.9 or later, run the following from the repository root.

```sh
python3 demo.py
```

The launcher opens the demo in your browser. Use `python3 demo.py --no-browser` to print the local address instead. Stop the server with Ctrl+C. The demo uses the Python standard library and browser APIs.

In the local voice replay, expand **Read the conversation** and select a timestamped line to jump to it. Pause first to inspect the linked note at your own pace.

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

<sub>Atlas is a personal, non-commercial project. The video and interactive browser demo use prerecorded AI voices generated with [Fish Audio](https://fish.audio/). The conversations are scripted and all workspace data is synthetic.</sub>
