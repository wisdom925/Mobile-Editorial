# Editorial Publisher 2.2

[繁體中文](README.md) · **English**

Publish offline mobile HTML, phone PDF, interactive desktop HTML and A4 PDF from a single source. The skill ID remains `mobile-editorial`. Existing mobile prompts, paths and filenames still work. Default language is Traditional Chinese (Taiwan). Specify another language in your request.

## Reader controls in 2.2

Open the bottom-right reader menu in either HTML edition. Existing mep, dep and aep prompts still work.

- Keep the original design or switch to Paper, Minimal, Blueprint, Financial or Magazine. Choose system, light or dark mode and 85–160% type. Tap the percentage to reset.
- Track reading progress, activate highlighting, select text within one paragraph and save. Tap a highlight to remove it. Settings and selection offsets stay in local browser storage when available. They do not sync across devices.
- PNG captures the expanded, filtered article without reader controls or private highlights. For very long pages or incompatible browsers use PDF. Printing restores full content and original styling. Open in a browser if your previewer disables scripts.
- Automatic section numbers and six labeled note types are documented in the [editing guide](references/editing.md). Assets are embedded in the output. Regenerate older HTML to get the new controls.

## 2.1.1 font hotfix

Based on the macOS results in [Issue #2](https://github.com/wisdom925/Mobile-Editorial/issues/2), the sans stack prefers Noto Sans CJK TC, Noto Sans TC, Heiti TC, then PingFang TC. The [Issue #1](https://github.com/wisdom925/Mobile-Editorial/issues/1) fixture, control title and technical variant must pass Chromium on the first render with no errors, warnings or `first_attempt`. Tests check the page bounds of all non-whitespace characters. Normal publishing retains the font retry.

## 2.1 readability and QA

[Issue #1](https://github.com/wisdom925/Mobile-Editorial/issues/1) now has an [original fixture](assets/issue-1.json) and control tests. Mobile tables adapt to measured density and switch to per-record comparisons when necessary. Desktop keeps wide tables. Source headings stay with the first citation and long lists can paginate.

Print prefers installed Noto Traditional Chinese fonts. On text extraction or glyph errors, Chromium retries once with alternate print fonts for headings and quotes. Review errors, warnings, info and first_attempt in qa/report.json. Run the tests on the target device because macOS and Linux may resolve fonts differently.

Run the Issue #1 tests and the complete suite from the checkout after setup. The optional WeasyPrint test skips when unavailable.

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/test_issue_1.py
"$PY" -m unittest discover -s scripts -p 'test_*.py' -v
```

## Quick start

> Use mobile-editorial in aep mode. Check sources and deliver English mobile and desktop editions of this material as four files.

| Shortcut | Output |
|---|---|
| mep | Mobile HTML and 100 × 178 mm PDF (default) |
| dep | Desktop HTML and A4 PDF with automatic layout |
| depx / depr | Executive / research |
| dept / depe | Technical / editorial |
| aep | All four files |

Shortcuts are interpreted by the agent. Include the skill ID if needed for discovery. Desktop HTML includes navigation, collapsible sections and sortable, filterable tables with reset. Interactivity needs JavaScript. Printing includes all rows. Narrow editions split wide tables and repeat the key column. Seven or more columns trigger landscape A4. See the [desktop guide](references/desktop.md) and [synthetic dataset](assets/desktop-example.json).

After setup run these commands from the checkout. Override paper orientation with `--orientation portrait` or `--orientation landscape`. Read filenames from editions.mobile and editions.desktop in `build-all/qa/report.json`. Desktop checks cover 1024, 1280 and 1440 px.

```sh
PY="$HOME/.local/share/mobile-editorial/venv/bin/python"
"$PY" scripts/publish.py assets/desktop-example.json --mode aep --out build-all
"$PY" scripts/test_editions.py
```

## Changes in 1.1

Topic-based filenames include a date when supplied. Read the actual html and pdf names from `build/qa/report.json`. Tables use content-aware column widths and PDFs include page numbers. Set `kind` to select a layout and optionally choose an indigo or ink `palette`. [Grouped lists](references/editing.md) validate counts and roles. Supply verified original names in `terms` to detect missing spellings.

Existing keyboard expansions still work. Once loaded, the agent can interpret mep (auto), mepb (brief), mepe (feature), mept (technical), mepm (magazine), mepi (investment) and mepj (Japanese) with your source. If discovery fails, name mobile-editorial explicitly.

**Upgrading** Back up the installed copy and reinstall as described below. Pulling the repository alone leaves installed copies unchanged. Update scripts to read the html and pdf fields from the report.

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

Open the files named by the html and pdf fields under build. Review errors, warnings and overflow at 360, 390 and 430 px in `build/qa/report.json`. Inspect each page image in that directory. Share the generated PDF for consistent sizing because manual printing may override the page dimensions.

Use `--html-only` for web output. If Chromium cannot launch, use `--static` with WeasyPrint 70.0 (included on Linux, requires a separate installation and Pango elsewhere). This mode simulates mobile layout. Check typography, page breaks and image clarity visually.

To update, run `git pull --ff-only` in the source checkout, move the previous installed directory outside the skill search path as a backup and rerun setup. To uninstall, move the relevant skill directory out of the search path. Remove the shared runtime only after all hosts have stopped using it.

## Acknowledgements

[Answer me with HTML](https://github.com/QingYunA/answer-me-with-html) inspired the theme controls, reading adjustments and document navigation. The reader interface, styles and publishing code were independently implemented. No code or assets were copied from that project.
