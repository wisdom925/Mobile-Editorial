# Mobile Editorial

[繁體中文](README.md) · **English**

Turn X threads, screenshots and articles into a self-contained HTML page and a 100 × 178 mm portrait PDF for phones. The default language is Traditional Chinese (Taiwan). Ask for English or another language in your prompt.

## Paste this into your agent

> Install mobile-editorial from https://github.com/wisdom925/Mobile-Editorial for your own user account. Read README.en.md and install.py first. Choose claude, muse or hermes for your host. Use the isolated runtime and preserve any different existing installation. Render the included example as HTML and PDF. Report the install path, rendering engine, page count, overflow at all three widths and any warnings. Tell me if you cannot confirm skill discovery.

## Manual installation

Use macOS or Linux with Git, Python 3.11 or 3.12 including pip and venv, a Traditional Chinese font (PingFang TC or Noto CJK) and network access for dependencies. Minimal Linux systems may need additional Chromium libraries.

```sh
git clone https://github.com/wisdom925/Mobile-Editorial.git
cd Mobile-Editorial
python3 install.py claude
```

Choose the last command for your host. Add `--dry-run` to preview the destination.

| Host documentation | Command | Default user directory |
|---|---|---|
| [Claude Code](https://code.claude.com/docs/en/skills) | `python3 install.py claude` | `~/.claude/skills/mobile-editorial` |
| [Meta Muse Code](https://dev.meta.ai/docs/muse-code/extending) | `python3 install.py muse` | `~/.agents/skills/mobile-editorial` |
| [Hermes Agent](https://hermesagent.com/docs/user-guide/features/skills) | `python3 install.py hermes` | `~/.hermes/skills/mobile-editorial` |

- Run `python3 install.py all` for all three on one machine. Set `HERMES_HOME` for a custom profile. Muse Code may already discover Claude skills, so skip a duplicate install if the skill is visible.
- The installer creates a shared isolated environment at `~/.local/share/mobile-editorial/venv`, installs dependencies, downloads Chromium and runs a sample before copying files. To use an existing Chromium executable, set `CHROMIUM_PATH` to its absolute path for both installation and subsequent runs.
- Use `--files-only` to skip runtime setup and testing if you manage dependencies yourself. For other compatible agents, copy [SKILL.md](SKILL.md), agents, assets, references and scripts together into a directory named `mobile-editorial`.

## Use

Start a new session and check that the skill is discoverable. In Claude Code, run `/mobile-editorial` with your material. In other hosts, ask by name.

> Use mobile-editorial to turn this thread and its images into an English technical feature for readers new to co-packaged optics. Keep specifications and sources, and distinguish confirmed facts from the author's interpretation.

Choose `editorial` for features, `technical` for explainers, `brief` for research notes or `magazine` for interviews. The agent can choose automatically. Web access, image interpretation and verification depend on the host. Provide screenshots or text for inaccessible posts. Check image rights and privacy before sharing.

## Verify and maintain

From the repository root, try the [sample JSON](assets/example.json). The [editing guide](references/editing.md) describes blocks and source references in Traditional Chinese.

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/publish.py assets/example.json --out build
"$PY" scripts/test_publish.py
```

Open `build/article.html` and `build/article.pdf`. Review errors, warnings and overflow at 360, 390 and 430 px in `build/qa/report.json`. Inspect each page image in that directory. Share the generated PDF for consistent sizing because manual printing may override the page dimensions.

Use `--html-only` for web output. If Chromium cannot launch, use `--static` with WeasyPrint 70.0 (included on Linux, requires a separate installation and Pango elsewhere). This mode simulates mobile layout. Check typography, page breaks and image clarity visually.

To update, run `git pull --ff-only` in the source checkout, move the previous installed directory outside the skill search path as a backup and rerun setup. To uninstall, move the relevant skill directory out of the search path. Remove the shared runtime only after all hosts have stopped using it.
