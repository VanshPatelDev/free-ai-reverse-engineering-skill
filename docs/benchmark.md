# Reproduce the Split Check benchmark

This test compares a [reference bill calculator](../examples/reference.html) with an [independent implementation](../examples/rebuilt.html). The rebuild started from screen captures, measured styles, accessible labels and observed behavior. Both implementations are included for inspection. The benchmark replays them without calling an AI service.

## Run locally

Use Python 3.10 or later. Download and extract the [full repository](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/archive/refs/heads/main.zip). Open a terminal in the folder containing README.md. A fresh virtual environment keeps packages separate.

```sh
python -m venv .venv
```

Activate it with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell. Use `python3` or `py` to create the environment if necessary.

```sh
python -m pip install -r skills/rebuild-product/scripts/requirements.txt
python -m playwright install chromium
python tools/package_skill.py --check
python -m unittest discover -s tests -v
python tools/benchmark.py
```

The runner starts a temporary server on the loopback interface and shuts it down after the checks. It refuses to overwrite previous runs. For another run, use `python tools/benchmark.py out/second`. If Chromium needs system libraries on Linux, see the [Playwright setup guide](https://playwright.dev/python/docs/browsers).

## Inspect the reports

Open the HTML files directly in a browser. All report images are embedded. Drag the divider, change the screen size or step, and choose **Difference** for a pink overlay. The button labeled **Build** shows the rebuilt screen.

| Under `out/benchmark/` | What to inspect |
| --- | --- |
| `path/report.html` | Change party size, drag the tip, round up, save, reload, clear and recover. Eight states at 390 and 1280 px yield 38 checks. |
| `extra/report.html` | Try a one-cent bill, the maximum, invalid amounts and keyboard controls. Seven states at 760, 761 and 1024 px yield 33 checks. |
| `one-cent/report.html` | Inspect the two intentional failures. The runner injects a one-cent fault in memory. |
| `summary.json` | Check totals and the largest screen difference. |
| `reference-widths.json` and `rebuilt-widths.json` | Compare the detected transition from stacked to side-by-side panels. |

The currency test separately checks that the [improved calculator](../examples/improved.html) accepts a properly grouped dollar amount and rejects a misplaced comma. Expect the original to reject the formatted input. The runner checks for these expected failures and finishes with **Benchmark passed** only when the outcomes match.

## Interpret the numbers

The [published measurement](benchmark.json) uses Chromium 143 on Linux at one device pixel per CSS pixel. A check counts once per width and must pass on both versions. A state is one captured step at one width. The runner counts a pixel as changed when any RGB channel differs by more than eight levels out of 255. Extra canvas area counts as changed. The threshold is 1% per state. The reported maximum is the largest single-screen difference across the two normal paths. The intentional error and enhancement are separate experiments.

A failed assertion still flags the state even if the screenshot looks right. Missing evidence and unexpected canvas size changes also need review. Accessibility snapshots are structural evidence. They do not test screen-reader usability. Animation events indicate CSS timing, while screenshots capture settled frames. Fonts and browser versions can affect results. Compare both versions in the same environment.

For other projects, adapt [the main path](../examples/path.json) and [the edge cases](../examples/extra.json). Use [the measurement guide](../skills/rebuild-product/references/measure.md) for selectors, replay options and image-only comparisons. Keep generated reports private when they contain real data.

[Back to Rebuild Product](../README.md)
