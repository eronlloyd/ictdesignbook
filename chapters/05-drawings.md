# Drawings from models {#sec-drawings}

A designer draws the same room many ways. The architect wants a plan, the installer wants
the cabinet's elevation, and the electrician wants a single line of the power. Drawn by
hand, each drawing is a separate piece of work, and each can drift from the others.

In ictdesign every drawing is made from a model, so they can't drift. This chapter draws
room 1MC from chapter [@sec-models] three ways, then shows how a drawing is organized in
layers, how a style changes its look without changing what it says, and how the same
drawing is written as SVG, PDF, PNG and DXF.

## The problem {#sec-drawings-problem}

Room 1MC is 3 m by 2.4 m. Cabinet AA01 hangs on its north wall, with the two fiber
enclosures from chapter [@sec-models]. Its power comes from panelboard PP-1 through two
20 A breakers, one to each of two rack PDUs, so the cabinet has an A feed and a B feed. We
need a plan of the room, an elevation of the cabinet, and a single line of its power, all
fit to print in black and white.

## The plan {#sec-drawings-plan}

A plan starts with the floor: its outline in millimeters, with x to the east and y to the
south, so north is up the page. A [`Layout`]{.index} holds the floor, the spaces on it and
the racks placed in them:

```pycon
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> room = Floor("Room 1MC", rect(0, 0, 3000, 2400), code="1")
>>> mc = Space("equipment-room", "1MC", rect(0, 0, 3000, 2400))
>>> layout = Layout(room, [mc])
>>> room.area_m2
7.2
```

`row()` places racks side by side, facing one way. A row of one is a cabinet on its own,
here facing south, into the room:

```pycon
>>> from ictdesign.spaces.racks import Rack, rack_type
>>> cabinet = Rack(rack_type("generic-wall-cabinet-12u"), name="AA01")
>>> placed = layout.row([cabinet], (1800, 650), facing="south")
>>> layout.check()
[]
```

As with the design in chapter [@sec-models], a check comes before the drawing. Then
`floor_plan()` draws it, in figure [@fig-plan]:

```pycon
>>> from ictdesign.spaces.floor import floor_plan
>>> plan = floor_plan(layout, labels="identifier")
```

<!-- output: plan as plan.svg at fit -->
![Room 1MC in plan, with cabinet AA01, the room's dimensions and a scale
bar.](figures/05-drawings/plan.svg){#fig-plan}

## The elevation {#sec-drawings-elevation}

The cabinet's contents come from the design. Chapter [@sec-models] wrote it as text, and
`from_text()` reads that text back:

```pycon
>>> from ictdesign.design import cross_connect, from_text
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
>>> rack = cross_connect(design).racks[0]
>>> [d.name for d in rack.devices]
['AA01-10', '', 'AA01-8']
```

`elevation()` draws the rack's front and rear side by side, in figure [@fig-elevation]:

```pycon
>>> from ictdesign.spaces.racks import elevation
>>> front_rear = elevation(rack)
```

<!-- output: front_rear as elevation.svg at fit -->
![Cabinet AA01's front and rear elevations, drawn from the design's
text.](figures/05-drawings/elevation.svg){#fig-elevation}

## The single line {#sec-drawings-schematic}

A [schematic]{.index} isn't drawn to scale. It shows how things connect. A `Schematic`
adds elements one after another with `+=`, each starting where the last one ended:

```pycon
>>> from ictdesign.schematic import Breaker, Panelboard, RackPDU, Schematic
>>> power = Schematic("Power to cabinet AA01")
>>> power += (pp := Panelboard("PP-1", taps=2)).down()
>>> for feed in ("A", "B"):
...     tap = pp.anchors["tap1" if feed == "A" else "tap2"]
...     power += Breaker().down().at(tap).length(12).label("20 A")
...     power += RackPDU(f"PDU-AA01-{feed}")
>>> sld = power.drawing()
```

<!-- output: sld as single-line.svg at 1:1 -->
![The cabinet's A and B feeds: panelboard PP-1, a 20 A breaker on each tap, and a rack PDU
on each breaker.](figures/05-drawings/single-line.svg){#fig-single-line}

`at()` starts each branch at one of the panelboard's taps, so the two feeds hang side by
side, as figure [@fig-single-line] shows. Chapter 11 draws a whole power plant this way.

## Layers {#sec-drawings-layers}

Every drawing in the library is organized in [layers]{.index}, as a CAD drawing is. A
layer holds the shapes that are shown, hidden and printed together:

```pycon
>>> list(plan.layers)[:6]
['frame', 'spaces', 'grid', 'underfloor', 'equipment', 'pathways']
>>> list(sld.layers)
['power']
```

The layer names are the same in every drawing of the same kind, so a plan of a telecom room
and a plan of a data hall can be filtered the same way. The layers go with the drawing
into every output: a PDF viewer can switch them on and off, and a CAD program opens them
as its own layers.

## Styles {#sec-drawings-styles}

A drawing says what each part is. A [style]{.index} says how it looks. They're kept apart,
so the same drawing can be shown in color on a screen and printed in gray, with nothing
redrawn. This book is printed in black and white, so its figures use the library's
built-in monochrome style:

```pycon
>>> from ictdesign.draw.styles import apply_style, builtin_style, gray
>>> mono = builtin_style("monochrome")
>>> mono.description
'Every color as the gray of its lightness, for monochrome prints'
>>> gray("#2b6cb0")
'#636363'
>>> print_plan = apply_style(plan, mono)
```

`gray()` turns each color into the gray of the same lightness, so parts that looked
different in color still look different in print. A style file is TOML, like the data in
chapter [@sec-data]: you can write your own, keep it with a project, and apply it to any
drawing.

## SVG, PDF, PNG and DXF {#sec-drawings-outputs}

A drawing is written to a file by a function for each format. Each returns the file's bytes:

```pycon
>>> from ictdesign.draw import svg_file
>>> from ictdesign.draw.dxf import to_dxf
>>> from ictdesign.draw.pdf import pdf_file
>>> from ictdesign.draw.png import png_file
>>> svg_file(print_plan)[:5], pdf_file(print_plan)[:8]
(b'<?xml', b'%PDF-1.4')
>>> png_file(print_plan, width_px=1200)[1:4], to_dxf(print_plan)[:9]
(b'PNG', b'  0\nSECTI')
```

[SVG]{.index} is for the web and for figures like the ones in this book. [PDF]{.index} is
for printing and for sending a drawing to someone who will mark it up. [PNG]{.index} is a
picture, for anywhere that takes one. [DXF]{.index} opens in CAD programs, with its layers.
Write the bytes with `Path.write_bytes()`, or send them straight to a web page.

## Summary {#sec-drawings-summary}

- Every drawing is made from a model, so the plan, elevation and schematic can't disagree.
- A plan is drawn from a `Layout`, an elevation from a `Rack`, and a single line from a
  `Schematic`.
- Drawings are organized in layers with the same names across drawings of a kind.
- A style changes how a drawing looks, not what it says; `monochrome` makes it print in
  gray.
- `svg_file`, `pdf_file`, `png_file` and `to_dxf` write the same drawing in each format.

## Exercises {#sec-drawings-exercises}

1. Move cabinet AA01 to the room's west wall, facing east. What does `layout.check()` say?
2. Add a third enclosure at U6 to the design's text, and draw the elevation again.
3. Apply the built-in `colorblind` style to the plan. Which layers does it change?
4. Open-ended: write the plan as a DXF file and open it in a CAD program you use. Which
   layers does it show?
