# Measurement guide

Use Python 3.10+ in an isolated environment. Set S to the absolute folder containing SKILL.md. Install missing dependencies only when needed. Use an existing compatible Chromium by setting CHROME_PATH to its executable, or install Chromium with Playwright. Keep outputs separate from the skill directory.

```sh
python -m pip install -r "$S/scripts/requirements.txt"
python -m playwright install chromium
python "$S/scripts/probe.py" http://127.0.0.1:8000 path.json reference
python "$S/scripts/probe.py" http://127.0.0.1:8001 path.json build --map selectors.json
python "$S/scripts/compare.py" reference build report
```

Use fresh output paths. Omit --map when locators match. To discover screens start with just one named step, no checks and empty targets. Inspect run.json for accessible names, motion events and errors, each PNG for full-page visuals and each matching JSON for element positions and styles. The inventory samples up to 350 rendered elements in the first 4,000. Inspect nested scrolling, frames, pseudo-elements, dynamic assets and offscreen behavior separately. Keep artifacts private, as visible labels and screenshots may contain sensitive details.

## Example path

```json
{
 "title":"Reading list",
 "views":[[390,844],[1280,840]],
 "targets":{"item":{"role":"button","name":"Save article"},"count":"#saved-count"},
 "steps":[
  {"name":"Open","check":[["count","text","0"]]},
  {"name":"Save","do":[["click","item"]],"check":[["count","text","1"]]},
  {"name":"Reopen","do":[["reload"]],"check":[["count","text","1"]]}
 ]
}
```

Use unique step names and target keys. Each action is an array. CSS selectors, exact role/name pairs, {"label":"Email"} or {"text":"Done"} identify targets. Use a flat JSON object like {"count":"#total"} for selector overrides. A step can include "track" with a list of keys to measure, defaulting to all. Set settle in milliseconds at plan or step level for motion. Use "reduced":true at plan level to compare reduced motion separately.

- Actions with a target key: click, tap, hover, focus, check, uncheck. Supply a third string for fill, press and select_option. Use ["key","Tab"], ["scroll",600], ["reload"], ["dragTo","card","lane"] or ["drag","slider",[0.5,0.5],[0.8,0.5]] for other actions. Drag points are fractions of the target box.
- Checks start with a target key. Use text, contains, name, value or count with one expected value, attr with name and value, or visible, hidden, focused, enabled, disabled, checked with no value.
- Use trusted, isolated test apps. The recorder blocks third-party requests, sockets, service workers and non-read methods by default. Add --asset-origin https://assets.example.org for a reviewed dependency. Allow --local-writes only for a disposable loopback fixture. This filtering is not a security sandbox. Avoid real side effects even on GET. Review blocked request counts before trusting a result.
- Use the same plan for both sides. A failed assertion is retained. An action failure blocks later states at that width. Capture exits nonzero on errors. Compare always inspectable artifacts when possible. Keep the originals untouched.

## Layout, motion and image comparison

Run `python "$S/scripts/sweep.py" http://127.0.0.1:8000 article aside widths.json` with two unique CSS selectors. The output includes sampled boxes, overflow and pairs of adjacent widths where their relative position or visibility changed. Repeat on the build. Add the boundary widths to your path. A sweep resizes a single reduced-motion page at 900px height, so verify fresh loads. Same-endpoint changes inside an interval can be missed. Use --step 16 for a finer scan.

For two PNGs or JPEGs use `python "$S/scripts/compare.py" source.png rebuild.png report`. For a recording, locate the click or first visible change in each timeline, then use `ffmpeg -i input.mp4 -ss 1.230 -frames:v 1 frame.png` at matching offsets relative to the event. Sample onset, midpoint, overshoot and rest. Track positions using the same anchor. Report sampling precision. Do not infer timing from stills.

Open report.html locally. Inspect metrics.json for the counts and differences. Keep reports private unless cleared for sharing. The comparison flags RGB changes beyond 8 intensity levels in any channel over 1% of any screen by default. Set --tolerance and --limit before first capture. Use zero for both on deterministic, exact fixtures. Different sizes always flag review. Pixels beyond the common rectangle count as changed. The comparison exits 1 for any flagged state and rejects mismatched plans. Always review motion logs, blocked requests, visible text, drift, and accessibility snapshots separately. Passing checks alone cannot establish completeness.
