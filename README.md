# Designing ICT Infrastructure as Code

*An Introduction to Computational Design with Python and ictdesign*

A book that teaches the [ictdesign](https://www.ictdesign.dev) library by using it: the core
ideas first, then small projects, for readers who would rather learn from a book than from
online tutorials.

The book is written in Markdown. One build makes a print PDF (PDF/A-2a and PDF/UA-1, typeset
by [Typst](https://typst.app)) and an EPUB (by [pandoc](https://pandoc.org)), both from the
same chapters. Every code example runs when the book is built, against the ictdesign release
pinned in `pyproject.toml`, and every figure is drawn by that run.

```sh
uv sync
uv run python tools/build.py check   # run every example, check the figures are current
uv run python tools/build.py all     # write the figures, build/ictdesign-book.pdf and .epub
uv run pytest -q
```

## Writing a chapter

A chapter is a Markdown file in `chapters/`, listed in order in `book.toml`; an appendix is one in
`appendices/`, listed under `appendices`, and is lettered A, B, C… after the last chapter.

| You write | You get |
| --- | --- |
| `# Title {#sec-name}` | a numbered chapter; `##` and `###` are numbered sections |
| a ` ```pycon ` block | a Python session that runs when the book builds; its output must match |
| `<!-- output: d as name.svg -->` after a block | `figures/<chapter>/name.svg`, drawn from `d` |
| `<!-- output: d as name.svg at 1:20 -->` | the same, placed in the 137 mm text block at a standard scale (or `fit`), text at least 2 mm; `at width` scales a diagram or a whole sheet to the text width, text and all |
| `![Caption](figures/…/name.svg){#fig-name}` | a numbered figure, listed under Figures |
| `: Caption {#tbl-name}` under a table | a numbered table, listed under Tables |
| `[term]{.index}` or `[words]{.index term="main, sub"}` | an index entry for that page |
| `figure [@fig-name]`, `table [@tbl-name]`, `section [@sec-name]` | the number, linked |

Keep each line of code to 79 characters, prompt included, so it fits the printed page:
`ruff format` sets chapter code to that width, and `tools/build.py check` fails a longer line.
Use American spelling.

## How it is built

- `tools/build.py` runs the examples, writes the figures with the book's notice in their
  metadata, then runs pandoc and Typst.
- `tools/book.lua` is the pandoc filter that turns index entries, figures and references into
  Typst for print, and numbers them itself for the EPUB.
- `templates/book.typ` is the page design: a 7 × 9.25 in page, running heads, contents, lists
  of figures and tables, and the index (the [in-dexter](https://typst.app/universe/package/in-dexter)
  package).

## License

The book's text and figures are licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (see `LICENSE`):
© 2026 ictdesign.dev · CC BY 4.0.
