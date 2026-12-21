# Inside Atlas

[Back to the tour](../README.md) · [Run the Python workspace](workspace.md) · [Try local generation](assistant.md)

## Why keep memory with the project?

A single chat mixes observations, suggestions and decisions. A suggestion can be useful without ever being adopted. In my personal installation, Atlas stores project records with a source and a type so that a later conversation can distinguish a proposed change from an accepted decision.

Take the fictional bike forecast. “Try a neural network” is an experiment. “Use Lasso for the pilot” is a decision. “Compare errors on rainy days” is an open task. All three can be true at the same time. Keeping them separate makes it possible to revisit the experiment without losing track of what the team chose.

## From a question to a source

The [standalone Python engine](retrieval.md) searches the same fictional notes independently of the browser. [Run a query](../atlas_core/USAGE.md) or inspect the [retrieval results](../evaluation/RESULTS.md).

In the personal system, a project sets the scope for retrieval. The local index supports text matching and can add semantic matches when embeddings are available. Atlas uses selected passages and project records to assemble context. The source remains available for checking the answer. A connected assistant can receive the selected text, so running the index locally does not make all reasoning local.

The demo takes a shorter path that can be inspected end to end.

1. [The sample dataset](../app/workspace.mjs) gives every note and skill a stable ID. A question holds a response and a list of source IDs.
2. [The interface](../app/app.mjs) resolves each citation through the same ID map that powers Workspace and the graph. The first conversation pairs each of seven exchanges with two sources. One turn calls out a missing morning breakdown. Another asks which inputs were available at dispatch. The selected assistant changes the visual presentation. Both views show the same authored explanation.
3. A priority points back to its source. Marking it complete updates the task list for that browser tab. Changing views or refreshing keeps the selection during the current run.

A citation in the demo is an explicit link. The visual tour does not measure retrieval quality, model accuracy or performance on real data.

## Testing the decision in the browser

The forecast experiment uses 24 rainy hours and 144 dry hours. A correctly predicted rainy hour saves 3 bikes of absolute error compared with always using Lasso. A false alarm costs 0.85 bikes. For six missed showers, the estimated weekly benefit is 18 × 3 − 0.85 × false alarms. It changes sign between 63 and 64 false alarms.

The [calculator](../app/workspace.mjs) applies each weather group’s average error to every hour in that group. The result is a sensitivity analysis. Measuring the actual benefit requires matching each dispatch forecast to the errors for that hour on a held-out week.

## Mapping the same records twice

The [map renderer](../app/sky.mjs) seeds a position from the view, record type and ID. This keeps positions stable within a view when records are reordered. The galaxy samples a spiral with depth. The brain samples a volume bounded by anatomical contours. A perspective projection turns the rotated coordinates into canvas positions.

The renderer draws the decorative field separately from the interactive records. It groups projected records into screen regions so pointer selection checks nearby points. It draws each note relationship once. The note list provides a second way to open small or overlapping points. Both layouts support reduced motion.

## Voice and routing

In the personal installation, MLX Whisper turns speech into text locally. The chosen assistant processes the text, and Kokoro can speak the reply using a preset voice. Fable is one of the available voices. The main hands-free path supports Astra and on-device processing. The demo uses prerecorded speech. The launcher blocks microphone and camera access through Permissions Policy.

The offline [replay](../app/voice.mjs) reads the same seven exchanges as Guided Chat. A separately hosted recording can provide a different transcript, cue timings, source IDs and volume envelope. The browser preview uses the dialogue from the video. The audio clock selects the active line and its source, even after a seek. A 30 Hz volume envelope drives the [particle mesh](../app/orb.mjs). Gaps between questions and replies show the thinking state. Opening a note pauses playback. Reduced motion keeps the mesh still while captions and status continue to update.

The routing layer can suggest how to handle a request. Jev is an optional paid check on that suggestion. An opinion about a route does not execute a task. The demonstration makes no routing requests and has no provider integrations.

## Skills and automation

A skill describes a repeatable procedure. For example, **Check for leakage** asks when each feature becomes available. The project already records that the forecast is made one hour ahead, so the procedure has a concrete test. A current-hour count that is still accumulating cannot be used as if it were final.

The personal system can run recurring checks and bring their results back into the workspace. In the demo, **Prepare a digest** and **Review a pipeline** expose the reasoning behind those workflows. No background jobs run against the visitor’s accounts.

## Standalone walkthrough

Use `python3 bundle.py` after changing the interface or narration. The script packages the same modules, CSS, icon and voice recording into `app/watch.html`. This lets the browser render the interface directly, including on high-density screens. The launcher restricts inline JavaScript and CSS to the hashes of the packaged content.

The first 6.6 seconds of the audio are silent. **Play walkthrough** uses that interval for the two maps. The Home conversation button skips straight to the first line. Both paths use the same timeline for captions, source links and particle motion.

### Navigating the transcript

In the local app and standalone walkthrough, expand **Read the conversation** and select any line with a click or with Tab and Enter. Playback continues from that line if it was playing and stays paused if you were reading. The highlighted line, speaker and source all follow the audio position.

The timestamps show whole seconds relative to the first spoken line. Selecting a line uses its exact start time from the [cue list](../app/narration.mjs). The player adds the map introduction only when seeking in the audio file, so a rounded timestamp never sends you back to the previous speaker.

## Isolation and failure cases

The [launcher](../demo.py) reads an explicit set of bundled files before opening a local port. An absent sample module or a symbolic link stops startup. A browser request cannot select a filesystem path. The page policy disables outbound connections and the demo has no API for changing files.

| Failure to catch | Check |
| --- | --- |
| A citation or map point refers to a missing note | [Data tests](../tests/data.test.mjs) resolve every link and compare both layouts. |
| An unrelated note becomes available to the demo | [Server tests](../tests/test_server.py) place a marker outside the app folder, monitor file opens and reject redirected or missing fixtures. |
| A request reaches an unintended service | The server rejects unexpected paths and Host headers. The [browser test](../tests/browser.py) rejects page requests outside the temporary server. |
| A control looks active but leads nowhere | The browser test opens records on both maps, follows every guided citation and checks completion, reload and reset. |

These checks cover the packaged demo. They do not audit the separate personal installation.
