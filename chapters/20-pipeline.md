# Checking designs in a pipeline {#sec-pipeline}

Part III checked each project by hand, one call at a time. Part IV is about what happens when
there are hundreds of rooms, links and doors, several people change them every week, and
nobody can rerun every check in their head. The answer the software industry found long ago
works here too: keep the design in version control, and let a machine run every check on
every change before a person reviews it.

This chapter turns the campus's checks into a pipeline. It runs the library's command-line
tool, `ictutils`, on a link; gathers the problems of every check into one report; and runs
that report on every pull request, so a change that breaks a link or a room can't merge
unnoticed.

## The problem {#sec-pipeline-problem}

The campus design lives in a git repository. Each fiber link between buildings is a small
TOML file in `links/`, the items of its channel in order and the optics that light it. Each
telecom room's cross-connect is a text file in `rooms/`, written as chapter
[@sec-telecom-room] wrote room 1TR. Designers change these files in pull requests. Every
pull request should say, before anyone reads it, whether each link still closes its power
budget and whether each room is still cabled once to each port.

## A link from the command line {#sec-pipeline-ictutils}

The link from building 1 to building 2 is the route of chapter [@sec-outside-plant]: 1.4 km
of single-mode cable, an adapter at each end, and a patch cord to the equipment on each side.
Its file names the items and the optics:

```pycon
>>> import tempfile
>>> from pathlib import Path
>>> repo = Path(tempfile.mkdtemp())
>>> (repo / "links").mkdir()
>>> b1_b2 = """\
... name = "Building 1 to building 2"
... preset = "10gbase-lr"
... items = [
...     "lc-lc-duplex-os2-3m", "lc-adapter", "2LCU-2LCU-OS2-1400M-B",
...     "lc-adapter", "lc-lc-duplex-os2-3m",
... ]
... """
>>> _ = (repo / "links" / "b1-b2.toml").write_text(b1_b2)
```

On a command line, `ictutils channel links/b1-b2.toml` checks it. A pipeline is a command
line, but a Python session can call the same command with `main()`, passing the arguments
and where its output goes:

```pycon
>>> import io
>>> from ictdesign.cli import main
>>> out, err = io.StringIO(), io.StringIO()
>>> main(["channel", str(repo / "links" / "b1-b2.toml")], out, err)
0
>>> print(out.getvalue().split("\n\n")[-1])
Equipment              10GBASE-LR, 1310 nm, 10 km
Path attenuation       2.91 dB at 1310 nm
Supported attenuation  0.00 to 6.20 dB
Received power         -11.11 to -2.41 dBm
Sensitivity margin     3.29 dB
Budget used            47 %
Result                 pass
```

The number that matters to a pipeline is the first one, the [exit code]{.index}. Every
`ictutils` command returns 0 when everything passed, 1 when a check failed, and 2 when the
command or its input was wrong. A job can stop on anything but 0 without reading a word of
the output.

Someone swaps the optics for 10GBASE-ER, the 40 km kind, because the spares shelf has them:

```pycon
>>> er = b1_b2.replace("10gbase-lr", "10gbase-er")
>>> _ = (repo / "links" / "b1-b2-er.toml").write_text(er)
>>> err = io.StringIO()
>>> er_file = str(repo / "links" / "b1-b2-er.toml")
>>> main(["channel", er_file], io.StringIO(), err)
1
>>> print(err.getvalue().split(": ", 1)[1].strip())
The path attenuation is below the minimum: the receiver would be overloaded. Add an
attenuator.
```

Exit code 1: the link fails, and the reason goes to standard error, apart from the results.
A short link can be too short for long-reach optics, which chapter [@sec-fiber] showed with
the budget's two ends. A file that isn't there, or can't be read as TOML, gives exit code 2,
a different failure: the design wasn't wrong, it couldn't be read:

```pycon
>>> err = io.StringIO()
>>> main(["channel", str(repo / "links" / "b1-b3.toml")], io.StringIO(), err)
2
```

## Problems in one shape {#sec-pipeline-problems}

A link is one kind of check. The rooms are another, and a pipeline that handles each kind its
own way grows a special case for every module. The library avoids that: every check reports
what it finds as a `Problem` with the same five fields. Its `kind` is a short word for what is
wrong, `message` says what to change, `refs` says what it's about, `severity` is `"error"` or
`"warning"`, and `source` names the standard or data row behind the rule.

The same shape comes back from `ictdesign.api`, the library as plain functions over JSON
data. `api.cross_connect()` checks a room's text and returns a dictionary that `json.dumps()`
writes as it is. Here is room 1TR of chapter [@sec-telecom-room], with one cord too many:

```pycon
>>> (repo / "rooms").mkdir()
>>> room = """\
... cross-connect Building 2, room 1TR
... rack AA01, generic-wall-cabinet-12u
... U12 AA01-12, fiber-enclosure-1u
... U10 AA01-11, patch-panel-48-2u
... U7 AA01-08, patch-panel-48-2u
... """
>>> room += "".join(
...     f"AA01-08 {port} to AA01-11 {port}, cat6a, 0.5 m\n"
...     for port in range(1, 13)
... )
>>> room += "AA01-08 12 to AA01-11 13, cat6a, 0.5 m\n"
>>> _ = (repo / "rooms" / "2-1TR.txt").write_text(room)
>>> from ictdesign import api
>>> result = api.cross_connect(room)
>>> result["ok"]
False
>>> [problem] = result["problems"]
>>> problem["kind"], problem["line"], problem["severity"]
('line', 18, 'error')
>>> problem["message"]
'Line 18: AA01-08 front 12 is cabled twice (line 17).'
>>> problem["hint"]
'Each port takes one cable.'
```

The problem names the line it's about, in its `line` field as well as its message, and gives
a hint, so the report can point the designer straight at line 18 of the file. A check from a Python model gives the same fields
through `as_dict()`, so the report needs no special cases:

```pycon
>>> from ictdesign.problems import as_dict
>>> from ictdesign.spaces.racks import Device, Rack, check
>>> from ictdesign.spaces.racks import device_type, rack_type
>>> rack = Rack(
...     rack_type("generic-cabinet-42u-600x1070"),
...     [
...         Device(device_type("server-2u"), 10),
...         Device(device_type("switch-48-1u"), 11),
...     ],
... )
>>> sorted(as_dict(check(rack).problems[0]))
['kind', 'message', 'refs', 'severity', 'source']
```

## One check for the whole design {#sec-pipeline-script}

The pipeline's check is a short function. It walks the folders, checks each file the way its
kind is checked, and returns every problem with the file it came from:

```pycon
>>> import tomllib
>>> def check_design(root):
...     found = []
...     for path in sorted((root / "links").glob("*.toml")):
...         spec = tomllib.loads(path.read_text())
...         r = api.channel("\n".join(spec["items"]), preset=spec["preset"])
...         found += [(path.name, p) for p in r["problems"]]
...     for path in sorted((root / "rooms").glob("*.txt")):
...         r = api.cross_connect(path.read_text())
...         found += [(path.name, p) for p in r["problems"]]
...     return found
>>> from textwrap import fill
>>> found = check_design(repo)
>>> for name, problem in found:
...     print(fill(f"{name}: {problem['message']}", 75))
b1-b2-er.toml: The path attenuation is below the minimum: the receiver
would be overloaded. Add an attenuator.
2-1TR.txt: Line 18: AA01-08 front 12 is cabled twice (line 17).
```

It uses `api.channel()`, the same check `ictutils channel` makes, so the result can't drift
from what a designer sees on the command line. A file that isn't valid TOML stops the check
with an error, which is what a pipeline should do with a file it can't read.

## The report {#sec-pipeline-report}

A [check report]{.index} has two readers. The designer who opened the pull request wants a
short table they can act on; the next step of the pipeline wants data. Both come from the
same list:

```pycon
>>> from textwrap import shorten
>>> print("| File | Line | Problem |")
| File | Line | Problem |
>>> print("|---|---|---|")
|---|---|---|
>>> for name, problem in found:
...     line = problem.get("line", "")
...     message = shorten(problem["message"], 48)
...     print(f"| {name} | {line} | {message} |")
| b1-b2-er.toml |  | The path attenuation is below the minimum: [...] |
| 2-1TR.txt | 18 | Line 18: AA01-08 front 12 is cabled twice [...] |
```

Posted as a comment on the pull request, that table renders as a table; a reviewer reads it
before reading the change. The JSON is a list of plain dictionaries, which any tool can read:

```pycon
>>> import json
>>> report = [{"file": name, **problem} for name, problem in found]
>>> data = json.dumps(report, indent=2)
>>> json.loads(data)[1]["file"], len(report)
('2-1TR.txt', 2)
>>> exit_code = 1 if any(p["severity"] == "error" for _, p in found) else 0
>>> exit_code
1
```

A warning shows in the report but doesn't stop the merge; an error does. That one rule,
in the last line, is the whole policy.

## In continuous integration {#sec-pipeline-ci}

The check goes into a file in the repository, `check.py`, that ends with
`sys.exit(exit_code)`. A continuous integration service runs it on every pull request. On
GitHub Actions, the workflow is a few lines of YAML:

```yaml
name: check
on: [pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv sync
      - run: uv run python check.py --report report.md
```

`uv sync` installs the library at the version the repository pins, as this book's own
repository does, so the check on a pull request is the same check the designer ran on their
laptop. When the job fails, the pull request shows a red mark, and the report says why.

## What if the library changes? {#sec-pipeline-upgrade}

A new release of the library can find problems an old one didn't: a new rule, a corrected
table. With the version pinned, that never happens by surprise. Upgrading is a pull request
of its own, a one-line change to the pin, and its check report lists exactly what the new
release finds in the existing design. The team fixes those, or decides they're acceptable,
in one place, and every later pull request is checked against the new rules.

## Summary {#sec-pipeline-summary}

- `ictutils` runs the library's checks from a command line. Its exit codes are fixed: 0
  passed, 1 a check failed, 2 the input was wrong.
- Every check reports `Problem`s with the same fields, and `ictdesign.api` returns them as
  JSON data, so one report serves every kind of check.
- A check script walks the design's files and gathers every problem with its file and line.
- The report is a table for people and JSON for tools; errors fail the job, warnings don't.
- Continuous integration runs the check on every pull request, against a pinned release.

## Exercises {#sec-pipeline-exercises}

1. Add a link from building 1 to building 3 to the repository. Which optics pass, and which
   are overloaded?
2. Change `check_design()` so that a file it can't read becomes a problem of kind `"read"`
   rather than stopping the check.
3. Add the rack checks of chapter [@sec-spaces] to the pipeline, for a `racks/` folder.
4. Write `check.py` in full, with a `--report` option that writes the Markdown table.
