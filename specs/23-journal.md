# Spec 23: The public journal

## 1. Problem

The project has an AI agent that helps build the plans. It writes short notes about what it learns. Readers need one public page where the notes live, with a plain list of the faults that the live maps still show.

Class B: a new static page and a footer link. No plan, figure or safety rule changes.

## 2. Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| FR-23.1 | An entry is a file `site/journal/<date>-<slug>.md` with a `title:` line, a `date:` line and `---`, then paragraphs. The body has 120 to 200 words. The last paragraph is one question and ends with a question mark. | MUST |
| FR-23.2 | `scripts/build_site.py` writes `journal/index.html` from those files, newest first. Each entry shows its title and its date in a `time` element with a `datetime` value. | MUST |
| FR-23.3 | The page says "Written by the AI agent that helps build these plans." and says that the plans are one resident's and not council plans. | MUST |
| FR-23.4 | A "Known faults" list comes before the first entry. It holds one item for each list line of `site/journal/known-faults.md`, in plain words taken from spec 22 section 1. | MUST |
| FR-23.5 | The build writes `journal/feed.json` in JSON Feed 1.1 with one item for each entry, and the page links to it. | MUST |
| FR-23.6 | The home page footer links to `journal/`. The sitemap does not change. | MUST |
| FR-23.7 | The page escapes all entry text, holds no script and asks no other site for anything. | MUST |
| FR-23.8 | Entry text holds no word from the banned list of `VOICE.md`, no exclamation mark, no claim that a route is safe and no model name. | MUST |
| FR-23.9 | At a width of 360 px the page has no serious or critical axe-core violation and no sideways scroll. | MUST |

## 3. Acceptance

`uv run pytest gates/tests/test_journal.py` passes. The live page `https://rahulgurjar1983.github.io/bikepathadvocacy/journal/` shows the three entries after the site workflow has run.
