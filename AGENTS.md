# Instructions for coding agents

Before you commit:

```sh
uv run ruff check --fix .
uv run ruff format .
uv run python tools/build.py check
uv run pytest -q
```

- Every example is a `pycon` session that the build runs against the pinned release of
  `ictdesign` (`pyproject.toml`, `book.toml`). Its output on the page is exactly what the
  library prints: never type a number into the text that no block computed.
- Compute every answer with the `ictdesign` library; never re-implement a calculation or a
  drawing in a chapter or in `tools/`. If the library lacks something, note it as a library
  gap and propose it in eronlloyd/ictdesign.
- Every figure is drawn by a block in its chapter: an `<!-- output: name as file.svg -->`
  marker (optionally `at 1:20`, `at fit`, or `at width` for a diagram or sheet), then
  the image with a caption and a `{#fig-…}` id. `tools/build.py figures` regenerates the
  figures; never edit them by hand.
- Keep code lines within 79 characters (`chapters/ruff.toml`), so they fit the page.
- Put the unit in every quantity's name (`length_m`, `loss_db`), as the library does.
- Never quote a standard's text or reproduce its tables: cite the document and clause.
  Never use third-party course manuals, exam questions or another book's text or figures.
- Generated output credits "ictdesign.dev" and carries the notice
  "© <year> ictdesign.dev · CC BY 4.0", the year taken from `book.toml`.
- Use American spelling (*fiber*, *meter*, *color*).
- Never put private claude.ai links (sessions, projects, threads, artifacts) in commits, pull
  requests, issues, comments or repo files: they open only for the owner and leak IDs. Leave
  out the `Claude-Session:` trailer and the session footer, write *Requested by* without a
  link, and describe a private document in words instead of linking it.
