# Atlas

**A Thinking and Learning Assistant for Suyash**

Atlas is my **thinking partner and voice assistant**. It’s a personal AI operating system that connects my Obsidian notes, decisions and tasks so I can talk through an idea, challenge an assumption and pick up where I left off.

https://github.com/user-attachments/assets/f0c9c636-d5d1-4f36-b34f-7867f8ddef25

**Morning with Atlas** · 1:21 · [English captions](docs/morning-with-atlas.vtt) · [Try the offline demo](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/watch.html) · [How it works](#how-atlas-works) · [Build a voice assistant](#building-a-voice-assistant-like-atlas)

The video and demo use fictional notes, scripted dialogue and synthetic voices. The demo runs offline without a microphone, API key or access to my Obsidian vault.

## The question that changed the experiment

> **Analyst** &nbsp; I was thinking we could just switch to the neural net on rainy days.
>
> **Atlas** &nbsp; But the vans leave at seven. How would we know it’s going to rain at eight?

Across the 24 rainy hours in the sample week, the neural network missed demand by **7 bikes per hour** on average. Lasso, the simpler model, missed by **10**. Switching models on rainy days sounds sensible until you realize the team recorded the rain *after* the vans left.

Atlas brings up the [experiment note](app/workspace.mjs#L265-L268). We revise the test to use the forecast available at seven, count false alarms and missed showers, and check whether one storm accounts for most of the advantage.

## Why I built Atlas

I was already using Obsidian to give AI assistants context. Every time I started a new chat, I had to reconstruct what I’d tried, which result I trusted and what I still needed to check. Sometimes the result and the reason I’d chosen a model lived in different notes.

I wanted to say *“Can we pick up the bike forecast?”* and spend the next minute thinking about the experiment. Atlas keeps the notes, decisions and open tasks together so I can switch assistants without rebuilding that context by hand.

## Try it yourself

Open the [standalone demo](https://github.com/suyash019/atlas-aios/releases/download/demo-v1/watch.html) in a browser. It includes a separate guided version of the bike forecast conversation.

1. **Talk through a decision.** Select **Talk with Astra** or **Talk with Opus** on Home. Open a source during the replay to pause and inspect the evidence.
2. **Follow the evidence.** In **Chat**, choose the bike forecast. Check which hours the comparison covers, then open **Test the weather rule** in the final reply.
3. **Return to the project.** Choose **Open project** and check off **Validate the bike forecast** under Priorities. The change lasts for this browser session.

| ChatGPT · Astra | Claude · Opus |
| --- | --- |
| [![Astra’s galaxy of linked notes and skills](docs/astra.svg)](docs/astra.svg) | [![Claude’s brain view of the same workspace](docs/claude.svg)](docs/claude.svg) |

Both maps show the same 80 notes and 8 skills. Drag to rotate, scroll or pinch to zoom, and select a teal circle or violet diamond to open a record.

| Voice replay | Guided chat | Project workspace |
| --- | --- | --- |
| [![Atlas asks what the driver knew at dispatch](docs/voice.svg)](docs/voice.svg) | [![Model comparison and linked sources](docs/chat.svg)](docs/chat.svg) | [![Bike demand priorities and study notes](docs/workspace.svg)](docs/workspace.svg) |

## How Atlas works

The diagram shows the personal installation. The repository includes the interface, synthetic workspace, local launcher and tests. Live assistant integrations and personal data stay separate.

![How Atlas selects project context, routes requests and returns answers with sources](docs/architecture.svg)

| Capability | Personal installation | Included here |
| --- | --- | --- |
| Project memory | Obsidian notes, decisions, tasks and an index for text and semantic search | [Linked records](app/workspace.mjs), source navigation and tab-local task state |
| Knowledge maps | Interactive 3D views of notes and skills | [Canvas renderer](app/sky.mjs) with stable positions, rotation, zoom and reduced motion |
| Assistant routing | Codex and Claude Code with an optional Jev route check | Two visual modes with the same guided questions and citations |
| Voice | Local MLX Whisper transcription and Kokoro speech synthesis | [Synchronized replay](app/voice.mjs) and [audio-reactive particles](app/orb.mjs). Puck and Fable are synthetic [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) voices. |
| Skills and automation | Reusable procedures and recurring checks | Eight inspectable skills and fictional activity charts |

[Read the engineering notes](docs/design.md) for the retrieval and routing decisions, map geometry, audio timing and isolation tests.

[Run from source](#run-from-source) · [Original guided walkthrough and captions](https://github.com/suyash019/atlas-aios/releases/tag/demo-v1)

### Building a voice assistant like Atlas

I used [Fish Audio](https://fish.audio/) for the two synthetic voices in the video. The offline demo uses prerecorded [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) speech. You can try either approach with a short fictional exchange before connecting a model or a notes index.

Start with a question, a reply and one source note. Record the start and end of each line, then use the [audio clock](app/voice.mjs) to keep the transcript, source and [animation](app/orb.mjs) in sync when someone pauses or skips ahead. For live input, add local speech recognition with [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper).

Keep API keys on the server and private notes out of hosted speech requests. Check the [provider’s terms](https://fish.audio/terms/) and permissions for the voices you choose before sharing recordings.

## Privacy

My Obsidian vault, original study materials, private conversations, credentials and personal recordings stay private. All screenshots and video use the synthetic workspace. The activity charts illustrate a fictional twelve-week period independent of GitHub contributions.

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
