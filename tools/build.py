"""Build the book: run its examples, draw its figures, and write the print PDF and the EPUB.

    uv run python tools/build.py check     # run every example; exit 1 on a failure or stale figure
    uv run python tools/build.py figures   # run every example and write its figures
    uv run python tools/build.py pdf       # build/ictdesign-book.pdf (PDF/A-2a and PDF/UA-1)
    uv run python tools/build.py epub      # build/ictdesign-book.epub
    uv run python tools/build.py all       # figures, pdf and epub

The chapters listed in ``book.toml`` are Markdown. Their ``pycon`` blocks run in order, in one
session per chapter, as a reader following along would run them, and the output each block
shows must be exactly what the library prints. A block whose result is a figure is followed
by a marker that names the variable and the file::

    <!-- output: d as channel.svg -->
    ![Caption](figures/01-fiber-link/channel.svg){#fig-channel}

The figure is written to ``figures/<chapter>/<file>`` from the variable's value: a
``Drawing``, or anything with a ``drawing()`` method, as SVG with the book's notice in its
metadata.

Typst fetches the in-dexter package from Typst Universe; set ``TYPST_PACKAGE_PATH`` to a
folder that holds ``preview/in-dexter/0.7.2`` to build without the network.
"""

import argparse
import doctest
import os
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
FILTER = ROOT / "tools" / "book.lua"
BLOCK = re.compile(r"^```pycon\n(.*?)^```\n", re.S | re.M)
MARKER = re.compile(r"\s*<!-- output: (\w+) as ([\w.-]+\.svg)(?: at ([^ ]+))? -->")
TEXT_WIDTH_MM = 137.0  # the text block of templates/book.typ
MIN_TEXT_MM = 2.0  # the smallest text a scaled figure prints, about 6 pt
TEXT_HEIGHT_MM = 170.0  # the most of the text block a figure may take
CODE_WIDTH = 79  # the longest line of code that fits the print page without wrapping
PDF_NAME = "ictdesign-book.pdf"
EPUB_NAME = "ictdesign-book.epub"
CREDIT = "ictdesign.dev"


def config() -> dict:
    with open(ROOT / "book.toml", "rb") as f:
        return tomllib.load(f)


def notice(cfg: dict) -> str:
    return f"© {cfg['year']} {CREDIT} · {cfg['license']}"


@dataclass
class Result:
    failures: list[str]
    figures: dict[Path, bytes]


def run_chapter(path: Path, cfg: dict) -> Result:
    """Run a chapter's pycon blocks in one session and return its failures and figures."""
    from ictdesign.draw import Drawing, svg_file

    text = path.read_text(encoding="utf-8")
    globs: dict = {"__name__": f"book.{path.stem}"}
    parser = doctest.DocTestParser()
    flags = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
    failures: list[str] = []
    figures: dict[Path, bytes] = {}
    meta = {
        "title": "",
        "creator": CREDIT,
        "publisher": CREDIT,
        "rights": notice(cfg),
        "license": cfg["license_url"],
        "source": cfg["library"],
    }
    used: set[int] = set()
    for m in BLOCK.finditer(text):
        lineno = text.count("\n", 0, m.start()) + 1
        for i, line in enumerate(m.group(1).splitlines(), lineno + 1):
            if line.startswith((">>> ", "... ")) and len(line) > CODE_WIDTH:
                failures.append(f"{path.name}:{i}: code line is {len(line)} characters; "
                                f"keep it to {CODE_WIDTH} so it fits the page")  # fmt: skip
        test = parser.get_doctest(m.group(1), globs, path.stem, str(path), lineno)
        out: list[str] = []
        runner = doctest.DocTestRunner(optionflags=flags, verbose=False)
        runner.run(test, out=out.append, clear_globs=False)
        globs = test.globs  # DocTest copies the namespace; carry it to the next block
        if runner.failures:
            failures.append(f"{path.name}:{lineno}\n" + "".join(out))
        marker = MARKER.match(text, m.end())
        if not marker:
            continue
        used.add(marker.start(1))
        name, file, at = marker.groups()
        value = globs.get(name)
        if value is not None and not isinstance(value, Drawing) and hasattr(value, "drawing"):
            value = value.drawing()
        if not isinstance(value, Drawing):
            failures.append(f"{path.name}:{lineno}: {name} is not a drawing")
            continue
        if at:
            value = on_page(value, at)
            if value.view[2] > TEXT_WIDTH_MM + 0.5:
                wide = f"{value.view[2]:.0f} mm wide; the page has {TEXT_WIDTH_MM:.0f}"
                failures.append(f"{path.name}:{lineno}: {file} at {at} is {wide}")
        meta["title"] = value.title or file
        figures[ROOT / "figures" / path.stem / file] = svg_file(value, metadata=dict(meta))
    for marker in MARKER.finditer(text):
        if marker.start(1) not in used:
            lineno = text.count("\n", 0, marker.start(1)) + 1
            failures.append(f"{path.name}:{lineno}: the output marker must follow its "
                            "code block directly")  # fmt: skip
    return Result(failures, figures)


def on_page(d, at: str):
    """The drawing as it prints in the text block, placed by the library's
    ``draw.sheets.View``: at a standard scale (``1:20``) or the largest that fits (``fit``),
    with its text no smaller than ``MIN_TEXT_MM``; or, for a diagram or a whole sheet
    (``width``), scaled to the text width as it is, text and all."""
    from ictdesign.draw import Drawing
    from ictdesign.draw.sheets import View

    page = Drawing(title=d.title, desc=d.desc, layers=dict(d.layers), styles=dict(d.styles))
    box = (0.0, 0.0, TEXT_WIDTH_MM, TEXT_HEIGHT_MM)
    if at == "width":
        items, _, placed = View(d, box, "NTS").place("metric", d.styles)
        page.view = placed
        return page.add(*items)
    items, _, _ = View(d, box, at, min_text_mm=MIN_TEXT_MM).place("metric", d.styles)
    return page.add(*items).fit(1.0)


def chapters(cfg: dict) -> list[Path]:
    """The chapters, then the appendices, in book order."""
    return [ROOT / c for c in [*cfg["chapters"], *cfg.get("appendices", [])]]


def check(cfg: dict, write: bool) -> int:
    """Run every chapter; write its figures or report the stale ones. Gives the exit code."""
    bad = 0
    for path in chapters(cfg):
        result = run_chapter(path, cfg)
        for f in result.failures:
            print(f, file=sys.stderr)
            bad += 1
        for fig, data in result.figures.items():
            if write:
                fig.parent.mkdir(parents=True, exist_ok=True)
                if not fig.exists() or fig.read_bytes() != data:
                    fig.write_bytes(data)
                    print(f"wrote {fig.relative_to(ROOT)}")
            elif not fig.exists() or fig.read_bytes() != data:
                print(f"{fig.relative_to(ROOT)} is stale: run tools/build.py figures",
                      file=sys.stderr)  # fmt: skip
                bad += 1
    return 1 if bad else 0


def pandoc(args: list[str], source: str = "") -> str:
    import pypandoc

    return pypandoc.convert_text(source, args[0], format="markdown", extra_args=args[1:])


def typst_chapter(path: Path) -> str:
    body = pandoc(["typst", f"--lua-filter={FILTER}", "-M", "target=typst"],
                  path.read_text(encoding="utf-8"))  # fmt: skip
    return '#import "/templates/book.typ": book-figure, index\n\n' + body


def typst_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def pdf(cfg: dict) -> Path:
    import typst
    from ictdesign.draw.text import FONT_FILE

    out = BUILD / "typst"
    out.mkdir(parents=True, exist_ok=True)
    names = []
    for path in chapters(cfg):
        (out / f"{path.stem}.typ").write_text(typst_chapter(path), encoding="utf-8")
        names.append(f"include {typst_str(f'/build/typst/{path.stem}.typ')}")
    n = len(cfg["chapters"])
    body, back = names[:n], names[n:]
    keywords = ", ".join(typst_str(k) for k in [*cfg["keywords"], notice(cfg)])
    main = BUILD / "book.typ"
    main.write_text(
        '#import "/templates/book.typ": book\n'
        "#book(\n"
        f"  title: {typst_str(cfg['title'])},\n"
        f"  subtitle: {typst_str(cfg['subtitle'])},\n"
        f"  author: {typst_str(cfg['author'])},\n"
        f"  notice: {typst_str(notice(cfg))},\n"
        f"  license: {typst_str(cfg['license'])},\n"
        f"  license-url: {typst_str(cfg['license_url'])},\n"
        f"  library: {typst_str(cfg['library'])},\n"
        f"  keywords: ({keywords},),\n"
        f"  chapters: ({', '.join(body)},),\n"
        f"  appendices: ({''.join(a + ', ' for a in back)}),\n"
        ")\n",
        encoding="utf-8",
    )
    target = BUILD / PDF_NAME
    typst.compile(
        str(main),
        output=str(target),
        root=str(ROOT),
        font_paths=[str(Path(FONT_FILE).parent)],
        pdf_standards=["a-2a", "ua-1"],
        package_path=os.environ.get("TYPST_PACKAGE_PATH"),
        timestamp=_epoch(cfg["year"]),
    )
    return target


def _epoch(year: int) -> int:
    """1 January of the notice's year, so the same sources give the same PDF."""
    import datetime

    return int(datetime.datetime(year, 1, 1, tzinfo=datetime.UTC).timestamp())


def epub(cfg: dict) -> Path:
    import pypandoc

    BUILD.mkdir(exist_ok=True)
    target = BUILD / EPUB_NAME
    # One text in book order: convert_file would sort a list of files by name, which puts
    # appendices/ before chapters/.
    source = "\n\n".join(p.read_text(encoding="utf-8") for p in chapters(cfg))
    pypandoc.convert_text(
        source,
        "epub3",
        format="markdown",
        outputfile=str(target),
        extra_args=[
            f"--lua-filter={FILTER}",
            "-M", "target=epub",
            "-M", f"chapters={len(cfg['chapters'])}",
            "-M", f"title={cfg['title']}",
            "-M", f"subtitle={cfg['subtitle']}",
            "-M", f"author={cfg['author']}",
            "-M", f"rights={notice(cfg)}",
            "-M", f"publisher={CREDIT}",
            "-M", "lang=en-US",
            "-M", f"date={cfg['year']}",
            f"--resource-path={ROOT}",
            "--toc", "--toc-depth=2",
            "--split-level=1",
        ],
    )  # fmt: skip
    return target


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=["check", "figures", "pdf", "epub", "all"])
    args = ap.parse_args(argv)
    cfg = config()
    if args.what == "check":
        return check(cfg, write=False)
    code = check(cfg, write=True)
    if code or args.what == "figures":
        return code
    if args.what in ("pdf", "all"):
        print(f"wrote {pdf(cfg).relative_to(ROOT)}")
    if args.what in ("epub", "all"):
        print(f"wrote {epub(cfg).relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
