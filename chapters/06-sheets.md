# Sheets and drawing sets {#sec-sheets}

A drawing on a screen can be any size. A drawing that's built from is printed: on a sheet of
a standard size, at a standard scale, with a title block that says what it is, who drew it
and which revision it shows. A contractor gets a whole set of these sheets, with an index in
front, and every sheet is numbered the same way on every project.

This chapter puts chapter [@sec-drawings]'s three drawings of room 1MC on sheets. You'll
choose paper and scales, number the sheets, let the library check what would print wrong,
fix it, and issue the set with a transmittal.

## The problem {#sec-sheets-problem}

The design of room 1MC is ready to go out for construction. It was issued once for review,
as revision A, and now goes out as revision 0. The set needs the room's plan, the cabinet's
elevations and the power single line, on 11 × 17 inch sheets, each at a scale the installer
can measure from.

## Paper, scales and sheet numbers {#sec-sheets-paper}

`PAPER` holds the ISO A sizes, ANSI A to E and the ARCH sizes, landscape. An 11 × 17 inch
sheet is ANSI B:

```pycon
>>> from ictdesign.draw.sheets import PAPER, fit_scale, scale
>>> PAPER["ANSI B"].width_mm, PAPER["ANSI B"].height_mm
(431.8, 279.4)
```

A view is drawn at a standard [scale]{.index} only, so that a scale rule works on it. At
1:50, the room's 3,000 mm is 60 mm on paper. `fit_scale` finds the largest standard scale
at which a drawing fits a box:

```pycon
>>> scale("1:50").paper(3000)
60.0
>>> fit_scale(3000, 2400, 100, 100).label
'1:50'
```

Sheets are numbered as the [Uniform Drawing System]{.index} of the National CAD Standard
numbers them: a discipline letter, a sheet type digit and a sequence. T is telecommunications:

```pycon
>>> from ictdesign.draw.sheets import parse_number
>>> [parse_number(n).type_name for n in ("T-101", "T-201", "T-601")]
['Plans', 'Elevations', 'Schedules and diagrams']
```

So the plan is T-101, the elevations T-201 and the single line T-601.

## The drawings {#sec-sheets-drawings}

These are chapter [@sec-drawings]'s three drawings, made again from their models so this
chapter stands on its own:

```pycon
>>> from ictdesign.design import cross_connect, from_text
>>> from ictdesign.schematic import Breaker, Panelboard, RackPDU, Schematic
>>> from ictdesign.spaces.floor import Floor, Layout, Space, floor_plan, rect
>>> from ictdesign.spaces.racks import Rack, elevation, rack_type
>>> room = Floor("Room 1MC", rect(0, 0, 3000, 2400), code="1")
>>> layout = Layout(room, [Space("equipment-room", "1MC", room.outline)])
>>> cabinet = Rack(rack_type("generic-wall-cabinet-12u"), name="AA01")
>>> placed = layout.row([cabinet], (1800, 650), facing="south")
>>> plan = floor_plan(layout, labels="identifier")
>>> design = from_text(
...     """
... cross-connect Building 1 main cross-connect
... rack AA01, generic-wall-cabinet-12u
... U10 AA01-10, fiber-enclosure-1u
... U9 cable-manager-1u
... U8 AA01-8, fiber-enclosure-1u
... AA01-10 1-2 to AA01-8 1-2, lc-lc-duplex-os2-3m
... """
... )
>>> front_rear = elevation(cross_connect(design).racks[0])
>>> power = Schematic("Power to cabinet AA01")
>>> power += (pp := Panelboard("PP-1", taps=2)).down()
>>> for feed, tap in (("A", "tap1"), ("B", "tap2")):
...     power += Breaker().down().at(pp.anchors[tap]).length(12).label("20 A")
...     power += RackPDU(f"PDU-AA01-{feed}")
>>> sld = power.drawing()
```

## A sheet set {#sec-sheets-set}

A [`Project`]{.index} says what every title block says. A [`SheetSet`]{.index} holds the
project, its sheets, the paper and the set's revisions, oldest first:

```pycon
>>> from ictdesign.draw.sheets import Project, Sheet, SheetSet, View
>>> from ictdesign.draw.store import Revision
>>> project = Project(
...     "Campus fiber link",
...     "P-001",
...     firm="Example Design Group",
...     date="2026-12-21",
...     drawn="ED",
...     checked="EL",
... )
>>> ss = SheetSet(
...     project,
...     [],
...     "ANSI B",
...     [
...         Revision("A", "2026-12-14", note="Issued for review"),
...         Revision("0", "2026-12-21", note="Issued for construction"),
...     ],
... )
```

A [`Sheet`]{.index} holds [`View`]{.index}s. A view is a drawing placed in a box on the
sheet, at a scale, with a title and a number. `split()` cuts the sheet's drawing area into
boxes, here two side by side, less a column for the sheet notes:

```pycon
>>> left, right = ss.split(cols=2, notes=True)
>>> ss.sheets += [
...     Sheet(
...         "T-101",
...         "Room 1MC plan",
...         [View(plan, left, "1:50", "Room 1MC", "1")],
...         notes=["Dimensions are in millimeters."],
...     ),
...     Sheet(
...         "T-201",
...         "Cabinet AA01 elevations",
...         [View(front_rear, left, "fit", "Cabinet AA01", "1")],
...     ),
...     Sheet(
...         "T-601",
...         "Power single line",
...         [View(sld, left, "NTS", "Power to cabinet AA01", "1")],
...     ),
... ]
```

`NTS` means not to scale. A schematic shows connections, not distances, so it has no scale.

## Checking the set {#sec-sheets-check}

Before a set is printed, `check()` looks for what would be wrong on paper: a sheet number
out of order, a view that doesn't fit its box at its scale, and text or lines too small to
print.

```pycon
>>> for p in ss.check():
...     print(p.refs[0], p.kind, p.message)
T-101 scale Room 1MC at 1:50 is 233 × 118 mm, more than its 93 × 230 mm box.
T-201 text 29 texts smaller than 1.8 mm at print size, the smallest 0.45 mm.
```

Two problems. The plan, with its dimensions and scale bar, needs 233 mm at 1:50, and half
the sheet gives it 93. And the elevation fit its box only by shrinking until its labels
would print at 0.45 mm, far too small to read.

Fix the first by giving the plan the whole drawing area. Fix the second with a scale and
[annotative text]{.index}: `min_text_mm` sets any text that would print smaller at that
size, as CAD programs do, so the labels stay readable at 1:10:

```pycon
>>> whole = ss.area
>>> ss.sheets[0].views = [View(plan, whole, "1:50", "Room 1MC", "1")]
>>> ss.sheets[1].views = [
...     View(front_rear, whole, "1:10", "Cabinet AA01", "1", min_text_mm=2.5)
... ]
>>> ss.check()
[]
```

## The pages {#sec-sheets-pages}

`pages()` draws every sheet. The set adds a cover sheet, T-000, and a sheet index, T-001,
in front of your sheets:

```pycon
>>> pages = ss.pages()
>>> len(pages)
5
>>> for row in ss.index_rows():
...     print(*row, sep="  ")
T-000  Cover sheet  0
T-001  Sheet index  0
T-101  Room 1MC plan  0
T-201  Cabinet AA01 elevations  0
T-601  Power single line  0
```

The [sheet index]{.index} lists each sheet with its current revision, and figure
[@fig-t101] shows sheet T-101. The title block down the right edge carries the project,
the firm, the revision history and the sheet number.

```pycon
>>> t101 = pages[2]
```

<!-- output: t101 as t-101.svg at width -->
![Sheet T-101: the plan of room 1MC at 1:50, with its view title at the lower left and the
title block down the right edge.](figures/06-sheets/t-101.svg){#fig-t101}

Each page is a drawing the size of its paper, so it's written as any other drawing.
`ss.pdf()` writes the whole set as one PDF, a page a sheet, with bookmarks for each sheet
and links from the index:

```pycon
>>> ss.pdf()[:8]
b'%PDF-1.4'
```

## Issuing the set {#sec-sheets-transmittal}

A set goes out with a [transmittal]{.index}: who it's for, why it's sent, the sheets sent,
and lines to sign. `transmittal()` draws it from the set, listing every sheet issued at
the latest revision:

```pycon
>>> from ictdesign.draw.transmittal import Transmittal, transmittal
>>> sent = transmittal(
...     ss,
...     Transmittal(
...         "TR-001",
...         "Owner's representative\nExample University",
...         "For construction",
...     ),
... )
>>> [p.title for p in sent]
['TR-001 Transmittal']
```

`ss.pdf(sent + pages)` puts the transmittal in front of the set in one PDF, ready to send.

## What if the plan were at 1:20? {#sec-sheets-what-if}

An installer asks for the plan at 1:20, to read the cabinet's position more easily. Try it
before changing the set:

```pycon
>>> from dataclasses import replace
>>> at_20 = [View(plan, whole, "1:20", "Room 1MC", "1")]
>>> big = replace(ss.sheets[0], views=at_20)
>>> trial = replace(ss, sheets=[big, *ss.sheets[1:]])
>>> for p in trial.check():
...     print(p.refs[0], p.kind, p.message)
T-101 scale Room 1MC at 1:20 is 581 × 295 mm, more than its 325 × 230 mm box.
```

At 1:20 the plan doesn't fit an 11 × 17 sheet. The answer is a larger sheet, or an enlarged
plan of just the cabinet's wall, cropped with the view's `crop`. The check says so before
anything is printed.

## Summary {#sec-sheets-summary}

- A view is a drawing in a box on a sheet at a standard scale; `NTS` is for schematics.
- Sheets are numbered by the Uniform Drawing System: discipline, type and sequence.
- `check()` finds what would print wrong, and annotative text keeps labels readable.
- The set adds its cover and index, writes one PDF, and issues with a transmittal.

## Exercises {#sec-sheets-exercises}

1. Put the set on ANSI D paper. At what scale does `fit_scale` place the plan?
2. Add a revision 1, issued for record, and draw the index again. What does it show?
3. Add sheet T-501 with the channel drawing from chapter [@sec-fiber-link]. Does it pass
   `check()`?
4. Open-ended: a building has telecom, security and A/V drawings. How would you number
   their sheets so that each discipline's set can be issued on its own?
