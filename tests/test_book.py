"""The book builds: every example runs as printed, figures are current, and the PDF and EPUB
carry what a reader and a library catalog need (contents, index, numbering, the notice)."""

import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build  # noqa: E402 (the build script lives in tools/, not in a package)

CFG = build.config()
NOTICE = build.notice(CFG)
BRITISH = re.compile(r"\b(fibre|metre|colour|catalogue|centre|analyse)s?\b", re.I)


def test_notice_reads_as_the_project_requires():
    assert NOTICE == f"© {CFG['year']} ictdesign.dev · CC BY 4.0"


def test_every_example_runs_and_every_figure_is_current():
    assert build.check(CFG, write=False) == 0


@pytest.mark.parametrize("chapter", [str(p.relative_to(ROOT)) for p in build.chapters(CFG)])
def test_american_spelling(chapter):
    text = (ROOT / chapter).read_text(encoding="utf-8")
    assert not BRITISH.findall(text)


def test_figure_metadata_carries_the_notice():
    for svg in (ROOT / "figures").rglob("*.svg"):
        data = svg.read_text(encoding="utf-8")
        assert NOTICE in data, svg
        assert "creativecommons.org/licenses/by/4.0/" in data, svg


@pytest.fixture(scope="module")
def pdf() -> PdfReader:
    return PdfReader(build.pdf(CFG))


def test_pdf_metadata(pdf):
    info = pdf.metadata
    assert info.title == CFG["title"]
    assert info.subject == NOTICE
    xmp = pdf.trailer["/Root"]["/Metadata"].get_object().get_data().decode()
    assert "<pdfaid:part>2</pdfaid:part>" in xmp
    assert "<pdfaid:conformance>A</pdfaid:conformance>" in xmp
    assert "<pdfuaid:part>1</pdfuaid:part>" in xmp
    assert NOTICE in xmp


def test_pdf_has_contents_bookmarks_numbering_and_index(pdf):
    text = "\n".join(p.extract_text() for p in pdf.pages)
    for needed in ("Contents", "Figures", "Tables", "Index", "Figure 1.1", "Table 1.1"):
        assert needed in text
    titles = [o["/Title"] for o in pdf.outline if not isinstance(o, list)]
    assert "1 A fiber link between two buildings" in titles
    assert "Index" in titles
    index = text[text.rindex("Index") :]
    assert "Mated pair" in index


def test_pdf_is_reproducible():
    first = build.pdf(CFG).read_bytes()
    assert build.pdf(CFG).read_bytes() == first


def test_epub_numbers_and_rights():
    path = build.epub(CFG)
    with zipfile.ZipFile(path) as z:
        opf = z.read("EPUB/content.opf").decode()
        chapter = z.read("EPUB/text/ch001.xhtml").decode()
    assert f"<dc:rights>{NOTICE}</dc:rights>" in opf
    assert "Figure 1.1." in chapter and "Table 1.1." in chapter
    assert '<a href="#fig-channel">1.1</a>' in chapter


def test_a_reference_to_nothing_fails_the_epub_build(tmp_path):
    md = tmp_path / "x.md"
    md.write_text("# X\n\nSee figure [@fig-missing].\n", encoding="utf-8")
    import pypandoc

    run = subprocess.run(
        [pypandoc.get_pandoc_path(), str(md), "-t", "html", f"--lua-filter={build.FILTER}",
         "-M", "target=epub"],
        capture_output=True, text=True,
    )  # fmt: skip
    assert run.returncode != 0
    assert "fig-missing" in run.stderr
