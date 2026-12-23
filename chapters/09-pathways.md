# Pathways {#sec-pathways}

Every cable needs a way to get where it's going: a conduit through a wall, a tray over a
ceiling, a duct under a road. Pathways are cheap to build oversized and very expensive to
fix once the walls are closed, so their sizes have to be right the first time. And a cable
pulled too hard, or bent too tightly on the way in, can be damaged before it carries a
single bit.

This chapter sizes the campus's pathways: conduit to an access point, a tray over the
corridor, and the duct bank between the buildings. Along the way it checks how tightly the
outside plant cable may bend.

## The problem {#sec-pathways-problem}

The access point in office 1-104 is fed by two Category 6A cables in a 3/4 inch EMT
conduit. The corridor outside carries 48 cables in a 12 × 4 inch ladder tray. Between the
buildings, cable F1 will run in a concrete-encased duct bank of four 4 inch PVC conduits,
with the top of the concrete 760 mm below grade. Are all three big enough, and deep
enough?

## Conduit fill {#sec-pathways-conduit}

A conduit's [fill]{.index} is the share of its inside area that the cables take. NEC
Chapter 9, Table 1 limits it, with one limit for a single cable, one for two and one for
three or more, so cables can be pulled without jamming. The library knows each conduit type's real inside diameter, and each
cable's outside diameter from its data:

```pycon
>>> from ictdesign.cabling.cables import CableLine
>>> from ictdesign.pathways import conduit
>>> ap = conduit.calculate("emt", 21, [CableLine.of("cat6a", 2)])
>>> ap.trade_size, round(ap.fill_pct, 1), ap.limit_pct, ap.passes
('3/4', 26.5, 31.0, True)
```

Conduits are named here by metric designator, 21 for a 3/4 inch, as chapter [@sec-units]
explained. Two cables take 26.5 % of the conduit, within the limit for two.

## What if the room needs four cables? {#sec-pathways-what-if}

The owner wants two more cables to the office, for a second access point later. Four
cables in the same conduit:

```pycon
>>> four = conduit.calculate("emt", 21, [CableLine.of("cat6a", 4)])
>>> round(four.fill_pct, 1), four.limit_pct, four.passes
(53.0, 40.0, False)
>>> four.min_size
27
>>> conduit.calculate("emt", 27, [CableLine.of("cat6a", 4)]).trade_size
'1'
```

The check doesn't just fail; `min_size` gives the smallest conduit that passes, a 1 inch.
Changing it now costs a line of code. Changing it after the ceiling is closed costs a
contractor's day.

## Tray fill {#sec-pathways-tray}

A [cable tray]{.index} is filled by area too, against a different limit. ANSI/TIA-569 sets
50 % of the tray's usable area, measured to its depth:

```pycon
>>> from ictdesign.pathways import tray
>>> corridor = tray.calculate(
...     "tia", "ladder", 304.8, 101.6, [CableLine.of("cat6a", 48)]
... )
>>> round(corridor.fill_pct, 1), corridor.limit_pct, corridor.passes
(7.1, 50.0, True)
```

Forty-eight cables take only 7.1 % of a 12 × 4 inch tray. The tray is sized for the
building's future, not its first day, and the result also checks the tray's load against
its rating at its support span.

## Bend radius {#sec-pathways-bends}

A cable has a smallest radius it may be bent to, set as a multiple of its outside diameter.
It's larger while the cable is being pulled, because tension and bending together damage
it. For the outside plant cable, ANSI/TIA-568.3 gives 10 times its diameter installed and
20 times under tension:

```pycon
>>> from ictdesign.cabling.bends import bend_radii
>>> f1 = bend_radii("fiber-osp", 10.5)
>>> print(f1.installed.describe())
Installed, no load: R 105 mm (4.13 in), 10 × OD
>>> print(f1.pulling.describe())
Pulling, under tension: R 210 mm (8.27 in), 20 × OD
```

Figure [@fig-bends] draws both bends to scale, with a field check the installer can do
with a straightedge:

```pycon
>>> from ictdesign.cabling.bends import bend_drawing
>>> bends = bend_drawing(f1)
```

<!-- output: bends as bend-radius.svg at width -->
![The outside plant cable's smallest bends: installed at 105 mm and under tension at
210 mm, each with its straightedge check.](figures/09-pathways/bend-radius.svg){#fig-bends}

## The duct bank {#sec-pathways-ductbank}

Between buildings, cables run in a [duct bank]{.index}: conduits set in a block of concrete,
buried below grade. Its rows and columns are written as metric designators, here two rows
of two 103s, 4 inch conduits, with F1 in the top left one, A1:

```pycon
>>> from ictdesign.pathways import ductbank
>>> bank = ductbank.calculate(
...     ductbank.DuctBankInput(
...         "pvc40",
...         ((103, 103), (103, 103)),
...         depth_mm=760,
...         depth_requirement="nec-nonmetallic",
...         cables=(("A1", (CableLine.of("fiber-osp", 1),)),),
...     )
... )
>>> bank.passes, bank.width_mm, bank.height_mm
(True, 457.2, 457.2)
>>> bank.spares
['A2', 'B1', 'B2']
```

The envelope is 457 mm square, with three conduits left spare for the campus to grow. The
depth is checked against NEC Table 300.5 for nonmetallic raceways, and the result says
which rule it used:

```pycon
>>> rule = ductbank.DEPTH_REQUIREMENTS["nec-nonmetallic"]
>>> rule.min_depth_mm, bank.depth_passes
(457.2, True)
>>> round(bank.concrete_m3(100), 1)
16.8
```

`concrete_m3()` gives the concrete for a length of bank: 16.8 m³ for 100 m, a number the
estimator needs. Figure [@fig-ductbank] shows the section, with each used conduit marked
by what it carries.

```pycon
>>> from ictdesign.pathways.ductbank_views import section
>>> cut = section(bank, uses={"A1": "communications"})
```

<!-- output: cut as ductbank.svg at fit -->
![The duct bank in section: four 4 inch conduits in their concrete envelope, A1 in the
APWA orange of communications and three spares, 760 mm below grade.](figures/09-pathways/ductbank.svg){#fig-ductbank}

## Summary {#sec-pathways-summary}

- Conduit fill is checked against the NEC's limits for one, two, or more cables, and
  `min_size` gives the smallest conduit that passes.
- Tray fill is checked against ANSI/TIA-569's 50 %, and its load against its rating.
- A cable's bend radius is a multiple of its diameter, larger while it's pulled.
- A duct bank is laid out from its conduits, checked for depth, and gives its concrete.

## Exercises {#sec-pathways-exercises}

1. How many Category 6A cables fit a 1 inch EMT conduit?
2. Find the narrowest ladder tray, 4 inches deep, that holds 400 Category 6A cables.
3. What bend radius does a Category 6A cable, 7.6 mm across, need when installed?
4. Make the duct bank three conduits wide and one high. How wide is the envelope?
