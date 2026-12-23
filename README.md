# auto-deck

A Claude Code skill that builds your presentation with you. It finds where you are, gets your approval on the storyline and slide plan, then produces the deck by itself.

[한국어](README.ko.md)

## Examples

Both decks were produced by the skill from a short memo. The people, team and facts in the memos are made up. The photographs are generated.

### English

Input: [input.md](docs/examples/en/input.md) and "Make me a slide deck from notes.md".

![English deck in motion](docs/examples/en/demo.gif)

![All slides of the English deck](docs/examples/en/grid.jpg)

[PDF](docs/examples/en/deck.pdf) · [HTML](docs/examples/en/deck.html) (download, then open in a browser)

### Korean

Input: [input.md](docs/examples/ko/input.md) and "발표자료 만들어줘".

![Korean deck in motion](docs/examples/ko/demo.gif)

![All slides of the Korean deck](docs/examples/ko/grid.jpg)

[PDF](docs/examples/ko/deck.pdf) · [HTML](docs/examples/ko/deck.html)

## How to use it

### 1. Check what you need

- Claude Code
- Python 3.9 or later
- Google Chrome
- For generated images (recommended): [ego lite](https://lite.ego.app/) with ChatGPT signed in. Without it the deck uses your photos, screenshots and drawings.

### 2. Install

Type these inside Claude Code.

```
/plugin marketplace add dkdk111/auto-deck
```

```
/plugin install auto-deck@auto-deck
```

### 3. Start

Open Claude Code in the folder that holds your material, then say:

```
Make me a slide deck
```

No material and no topic is fine. It starts from there.

### 4. Answer a few questions

Every question comes as choices with one recommendation, plus "Other". Replying "go with recommended" is enough.

### 5. Approve the storyline and the slide plan

You see the proposed flow first, then a table with one message per slide. Ask for changes by slide number.

### 6. Pick a look

Choose from three samples built with your own content.

### 7. Wait

It builds images, slides, charts and motion, then checks its own work. Packages are installed into `~/.auto-deck/venv` only after you agree.

### 8. Present

| Output | Use |
|---|---|
| `산출물/<name>.html` | Present. Arrow keys move, `P` presenter view, `F` full screen |
| `산출물/<name>.pdf` | Share |
| Speaker script, likely questions | Rehearse |
| `기획/` | Every decision and source |

(Folder names are Korean: `산출물` holds the outputs, `기획` the planning notes.)

### 9. Revise

Say what to change, for example "make slide 3 a comparison". It edits and rebuilds.

### Update or remove

```
/plugin marketplace update auto-deck
```

```
/plugin uninstall auto-deck@auto-deck
```

## What makes the decks

- One message per slide.
- Strict design convention, open expression: colors, type and image style stay fixed; each slide's layout and motion are designed from its message.
- Images are primary material: your own first, generated ones in a single style when needed.
- Numbers are used only with a source that was actually opened.

## Good to know

- The full flow was tried on macOS only. Package checks run on Windows and Linux in CI, but building a whole deck there has not been tried.
- Your files stay on your machine. Nothing is uploaded or published without asking.
- Image generation drives the ChatGPT website in your own browser. Check its terms of service before using it.
- No PowerPoint export. PDF pages are images.
- Morphing, canvas and interactions are hand-written per slide, so try them before presenting.
- Generated content can be wrong. Verify before you present.

## Development

```
.claude-plugin/     plugin and marketplace manifests
skills/auto-deck/   SKILL.md, references, scripts, engine
tests/              package checks
```

```bash
python3 -m unittest discover -s tests
```

## License

MIT. The bundled Pretendard font is under the SIL Open Font License 1.1. See [NOTICE](NOTICE.md).
