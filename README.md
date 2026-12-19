# Rebuild Product

**A free AI reverse engineering skill for web apps.** Give your coding assistant a screenshot, a recording or a website you’re allowed to test. Ask it to rebuild a feature, try the same actions on both versions and show you what changed.

[Download the skill ZIP](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/raw/refs/heads/main/downloads/rebuild-product.zip) · [Try the interactive report](#-can-you-spot-a-one-cent-error) · [Run the tests](docs/benchmark.md)

## Install

Copy this into ChatGPT, Claude or Codex if your assistant can install skills from GitHub.

```text
https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill

install skill
```

If your assistant can’t install from a link, use the [manual steps](docs/install.md). Check that **rebuild-product** appears in your skills before starting. The local tools run without an API key. Your AI provider’s normal limits apply.

## 🛠️ Make your first rebuild

1. **Pick one task.** Try a filter, a booking form or a calculator.
2. **Share the screen.** Attach a clean screenshot or recording, or give the assistant a test site with sample data.
3. **Say what should happen.** Mention the result you expect, including what should happen when something goes wrong.
4. **Compare the versions.** Open the report, drag its divider and click **Difference** to see changed pixels. Review the failed checks before accepting a fix.

Here’s a request you can adapt.

> Use Rebuild Product to rebuild my booking form. Check that a visitor can choose a date, change it and recover from an unavailable slot. Test phone and desktop layouts. Show me the working form and the comparison report.

A screenshot tells the assistant what was visible. To verify clicks, saved data or calculations, provide a runnable test page or describe the expected results. Automated browser checks need Python and Chromium.

## 🔎 Can you spot a one-cent error?

We changed a bill from **$99.38 to $99.39** in a test copy of Split Check. Less than half a percent of the screen changed. The image comparison alone would have let it through. Two checks caught the wrong total and the wrong share per person.

**[Download the interactive one-cent report](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/raw/refs/heads/main/downloads/one-cent.html)** and open it in your browser. Switch between **Reference** and **Build**. The two red checks are intentional.

<details>
<summary>See the working calculator pass the tip slider test</summary>

![Split Check comparison after dragging the tip to 20 percent, with both the rate and the total verified](docs/compare.png)

The screenshot shows the first 38 checks. The second test covers keyboard controls, invalid bills and the layout change between 760 and 761 pixels.

</details>

### Results from the independent rebuild

| Split Check test | Local result |
| --- | ---: |
| Actions and expected outcomes | 71 of 71 checks passed |
| Screen states compared | 37 across 5 widths |
| Matching accessibility snapshots | 37 of 37 |
| Largest share of pixels changed in any state | 0.0921% |

These figures describe one calculator in Chromium. They measure the supplied tasks. They don’t predict accuracy on other apps or certify accessibility. [See the measurements and reproduce the results](docs/benchmark.md).

**One improvement you can try** — [download the improved calculator](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/raw/refs/heads/main/examples/improved.html), open it and paste `$1,240.50`. The original rejected that format. The improved version calculates the tip and still rejects `12,40.50`.

## ⚙️ How it works

The assistant writes an independent implementation. The included Python tools measure the reference, replay the same tasks in fresh browser sessions and compare the results.

| Tool | What it checks |
| --- | --- |
| [Browser replay](skills/rebuild-product/scripts/probe.py) | Clicks, taps, drags, typing, keyboard focus, values and reloads |
| [Layout scan](skills/rebuild-product/scripts/sweep.py) | Where two sections move, stack or disappear as the screen changes size |
| [Visual comparison](skills/rebuild-product/scripts/compare.py) | Screenshots, element positions, styles, accessibility snapshots and expected outcomes |

Use your own app or a reference you have permission to reproduce. Keep passwords, customer records and private screenshots out of shared reports. The tools can’t recover private source code or hidden backend logic.

[Read the skill](skills/rebuild-product/SKILL.md) · [Write a test path](skills/rebuild-product/references/measure.md) · [Report an issue](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/issues)
