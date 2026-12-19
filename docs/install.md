# Install Rebuild Product

[Back to the quick start](../README.md#install)

Choose **one** method below. Review [the instructions](../skills/rebuild-product/SKILL.md) and [scripts](../skills/rebuild-product/scripts) before installing. The [skill ZIP](https://github.com/VanshPatelDev/free-ai-reverse-engineering-skill/raw/refs/heads/main/downloads/rebuild-product.zip) contains one folder named `rebuild-product`. Use this small download for skill upload. The full project archive also contains the app examples and tests.

### ChatGPT

Where your workspace offers skill uploads, open **Plugins → Skills → Add → Upload from your computer**. Select the skill ZIP if accepted or the extracted skill in the format requested by the uploader. Follow the review prompts. If uploads are unavailable, you can use the instructions in the current chat or run the tools locally.

[ChatGPT skill guide](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)

### Claude

Enable code execution and file creation if your account supports them. Open **Plugins → Add → Upload plugin** and select the skill ZIP. In older layouts use **Customize → Skills → + → Create skill → Upload a skill**. Check that the skill is enabled.

[Claude skill guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

### Codex

Extract the ZIP. Put the whole `rebuild-product` folder under `.agents/skills/` in your project, or under `~/.agents/skills/` for personal use. Check that the installed path ends in `rebuild-product/SKILL.md`. Avoid nesting two copies of the same folder. Invoke it with `$rebuild-product`.

[Codex skill guide](https://developers.openai.com/codex/skills/)

### Check your setup

Ask the assistant to use Rebuild Product to compare two screenshots you own. With Python and the required packages available, expect an HTML comparison and a JSON file. Still images cannot verify interactive behavior. If you only get a written review, check whether your environment can run Python scripts and create files. Browser replay additionally needs Chromium.

For a test with no external website or AI account, [run the local benchmark](benchmark.md). To use your own pages, start with the [measurement guide](../skills/rebuild-product/references/measure.md).
