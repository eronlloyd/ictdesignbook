# Installing ictdesign {#sec-install}

Every example in this book runs against one release of the library, ictdesign 0.6.0. This
appendix installs it, says which optional parts each chapter needs, and shows how to run the
book's own examples.

## Python and the library {#sec-install-library}

The library needs Python 3.14 or later. It has no dependencies of its own: the core, which
is everything in Parts I to III except the drawings' file formats, is plain Python. Install
it with pip, or with uv, which this book's repository uses:

```sh
python -m pip install "ictdesign==0.6.0"
uv add "ictdesign==0.6.0"
```

Pin the version, as chapter [@sec-pipeline] explains, so that the checks you run are the
checks this book describes. A later release may find problems this one doesn't, and its
release notes say what changed.

Check the installed version from Python:

```pycon
>>> import ictdesign
>>> ictdesign.__version__
'0.6.0'
```

## Optional extras {#sec-install-extras}

A few outputs need a package that the core does without. Each comes with an extra, named in
brackets after the library's name, and the library says which extra to install when a
function needs one it doesn't have:

| Extra     | Installs      | For                                          | Chapters |
|-----------|---------------|----------------------------------------------|----------|
| `pdf`     | ReportLab     | PDF drawings and sheet sets                  | 5, 6     |
| `png`     | Pillow        | PNG images of drawings                       | 5        |
| `dxf`     | ezdxf         | DXF files for CAD                            | 5, 22    |
| `ifc`     | IfcOpenShell  | IFC building models                          | 22       |
| `mcp`     | mcp           | the MCP server for agents                    | 21       |
| `markups` | pypdf, pdfium | reading markups on PDF drawings              |          |
| `plot`    | Matplotlib    | plots in notebooks                           |          |

: The library's optional extras. {#tbl-extras}

Install several at once by listing them:

```sh
python -m pip install "ictdesign[dxf,ifc,pdf,png]==0.6.0"
```

IfcOpenShell is licensed under the LGPL; the library doesn't include it, and imports it only
inside the functions that write and read IFC.

## The book's examples {#sec-install-examples}

The book is built from Markdown in its own repository, and every `pycon` session in it runs
as a test before the book is printed. To run them yourself, clone the repository and use
uv, which installs the pinned release and its extras:

```sh
git clone https://github.com/eronlloyd/ictdesignbook
cd ictdesignbook
uv sync
uv run python tools/build.py check
```

`check` runs every chapter's sessions in order and reports any output that differs from the
page. Each chapter runs in one session of its own, so a chapter's later examples can use
what its earlier ones made, and no chapter depends on another.

To try an example on its own, start Python with `uv run python` and type the lines after
each `>>>` and `...` prompt; the lines without a prompt are what Python prints back.
