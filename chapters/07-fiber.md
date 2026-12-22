# Fiber from strand to network {#sec-fiber}

Part I treated a fiber link as a single line from switch to switch. Part II opens the cable.
A fiber cable holds many strands, each with a color, grouped in colored tubes. Strands are
spliced to other strands, plugged into arrays of twelve, and tested with light that comes
back from every connector. Each of these steps has rules, and each is easy to get wrong in
the field.

This chapter follows the light through the campus backbone: the colors that tell the
strands apart, the splices where the outside cable meets the building, the polarity that
makes transmit meet receive, the OTDR test that proves the link, and the wavelengths that
can share a strand.

## The problem {#sec-fiber-problem}

The link between buildings 1 and 2 runs in a 24-fiber outside plant cable, F1. Where it
enters building 1, it's spliced to a 24-fiber pigtail cable, P1, which ends in enclosure
AA01-10. Inside the building, an MPO trunk with cassettes takes the fibers to the
equipment, and it must keep every transmit fiber landing on a receive fiber. When the link
is built, its OTDR traces must show that every connection is within its limit.

## Strands and their colors {#sec-fiber-colors}

Fibers are told apart by the [color code]{.index} of ANSI/TIA-598: twelve colors, repeated
in tubes of the same twelve colors. Fiber 13 is the first color, blue, in the second tube,
orange:

```pycon
>>> from ictdesign.cabling.splices import FiberCable, strand
>>> f1 = FiberCable("F1", 24)
>>> for n in (1, 12, 13, 24):
...     s = strand(f1, n)
...     print(n, s.tube, s.tube_color, s.color)
1 1 Blue Blue
12 1 Blue Aqua
13 2 Orange Blue
24 2 Orange Aqua
```

A splicer never reads "fiber 13". They read "orange tube, blue fiber", which is why every
schedule the library writes gives both.

## A splice plan {#sec-fiber-splices}

A [splice plan]{.index} says which strand on one side of a closure joins which strand on the
other. Here every F1 fiber is joined to the P1 fiber of the same number, 24 splices in a
row:

```pycon
>>> from ictdesign.cabling.splices import SplicePlan, check, schedule
>>> p1 = FiberCable("P1", 24)
>>> entrance = SplicePlan([f1], [p1], name="Building 1 entrance splice")
>>> entrance.join(f1, 1, p1, 1, count=24)
>>> check(entrance), len(entrance.splices)
([], 24)
```

The schedule lists each splice by its tray and slot, with both fibers' tubes and colors.
Splices 12 and 13 are where the first tray ends and the second begins:

```pycon
>>> for row in schedule(entrance)[11:13]:
...     print(row)
(1, 12, 'F1', '1 Blue', 12, 'Aqua', 'P1', '1 Blue', 12, 'Aqua', 'fusion')
(2, 1, 'F1', '2 Orange', 13, 'Blue', 'P1', '2 Orange', 13, 'Blue', 'fusion')
```

A plan that joins a fiber twice is caught before anyone picks up a cleaver:

```pycon
>>> from copy import deepcopy
>>> wrong = deepcopy(entrance)
>>> wrong.join(f1, 13, p1, 13)
>>> for p in check(wrong):
...     print(p.kind, p.message)
twice F1 fiber 13 is spliced twice (trays 2 and 3).
twice P1 fiber 13 is spliced twice (trays 2 and 3).
```

The plan draws as the splice diagram the splicer works from, in figure
[@fig-splice-diagram]:

```pycon
>>> from ictdesign.cabling.splices import splice_diagram
>>> diagram = splice_diagram(entrance)
```

<!-- output: diagram as splice-diagram.svg at width -->
![The building 1 entrance splice: F1's 24 fibers, in two tubes, joined to P1's, two trays
of twelve splices.](figures/07-fiber/splice-diagram.svg){#fig-splice-diagram}

## Polarity {#sec-fiber-polarity}

A duplex link uses two fibers: one carries light each way. Whatever happens between the
switches, the transmit fiber at one end must arrive at a receive port at the other. That's
[polarity]{.index}.

With duplex cords, polarity takes care of itself: an A-to-B cord crosses its pair. With an
[MPO]{.index} trunk, twelve fibers in one plug, it doesn't. ANSI/TIA-568.3 defines methods
that combine a trunk, adapters, cassettes and cords so the fibers land right. The library
builds each method as a channel and traces every lane through it:

```pycon
>>> from ictdesign.cabling.polarity import method
>>> b = method("B")
>>> b.descriptor()
'B / Type-B / KU-KU / M-M / UPC'
>>> b.problems()
[]
```

Method B uses a Type-B trunk, which turns the array over, and key-up to key-up adapters.
Figure [@fig-polarity] traces each lane from one cord to the other:

```pycon
>>> from ictdesign.cabling.polarity import polarity_drawing
>>> lanes = polarity_drawing(b)
```

<!-- output: lanes as polarity.svg at width -->
![Method B, lane by lane: each transmit fiber on the left arrives at a receive port on the
right.](figures/07-fiber/polarity.svg){#fig-polarity}

Single-mode MPO trunks often use angled (APC) plugs. Method B can't take them, because a
key-up to key-up adapter turns one angled face away from the other:

```pycon
>>> p = method("B", polish="apc").problems()[0]
>>> p.kind
'polish'
>>> print(p.message.replace("; ", ";\n"))
Adapter 3: APC plugs in a key-up to key-up adapter do not meet face to face;
use key-up to key-down.
```

The library won't let the channel go together. Chapter 14 picks a method for a whole data
hall.

## Proving the link with an OTDR {#sec-fiber-otdr}

An [OTDR]{.index} sends a pulse down the fiber and listens to the light that comes back. A
connector shows as a spike and a step: the spike is its reflection, and the step is its
loss. The test result is a trace, and the question is whether each event on it is within
its limit.

The library compares a trace with the design. Here is the link from chapter
[@sec-fiber-link], with a 3 m tail cord at the far end so the OTDR can see the last
connection:

```pycon
>>> from ictdesign.cabling.catalog import channel
>>> link = channel(
...     [
...         "2LCU-2LCU-OS2-3M-B",
...         "lc-adapter",
...         "2LCU-2LCU-OS2-1.2KM-B",
...         "lc-adapter",
...         "2LCU-2LCU-OS2-3M-B",
...     ],
...     "Building 1 to building 2",
... )
```

Real traces come from the instrument as SOR files, which `otdr` reads. For the book, a
synthetic trace stands in, made from the design with a seed so it's the same every time:

```pycon
>>> from ictdesign.optical import otdr
>>> shot = otdr.synthetic(link, 1310, 10, seed=1)
>>> result = otdr.compare(shot, link)
>>> print("\n".join(result.lines()))
OTDR acceptance at 1310 nm: PASS (fiber 1,206.0 m, design 1,206.0 m)
  connection at 3 m (LC adapter): 0.38 dB, limit 0.75 dB
  connection at 1203 m (LC adapter): 0.38 dB, limit 0.75 dB
```

Each designed connection was found where the design put it, and each is within its
ANSI/TIA-568.3 limit.

## What if a connector is dirty? {#sec-fiber-what-if}

A speck of dust on an end face is the most common fault in fiber. Here the far connection
loses 1.2 dB and reflects far more than it should:

```pycon
>>> dirty = otdr.synthetic(
...     link,
...     1310,
...     10,
...     seed=4,
...     omit=[1],
...     extra=[otdr.SyntheticEvent(1203.0, 1.2, -35.0)],
... )
>>> found = otdr.compare(dirty, link, rl_grade="2")
>>> found.passes
False
>>> for p in found.problems:
...     print(p.kind, p.position_m)
loss 1203.0
reflectance 1203.0
>>> print(found.problems[0].message)
connection at 1203 m (LC adapter): loses 1.20 dB, over its 0.75 dB limit
```

The result says where to go, 1,203 m down the link, at the far panel, and what to do:
clean the connector and test again. Figure [@fig-otdr] shows the trace.

```pycon
>>> from ictdesign.optical.otdr.draw import trace_drawing
>>> trace = trace_drawing(dirty, table=False)
```

<!-- output: trace as otdr-dirty.svg at width -->
![The OTDR trace of the dirty link at 1310 nm: the launch connection near 0 m, the fiber's
slow slope, and the large event at 1.2 km.](figures/07-fiber/otdr-dirty.svg){#fig-otdr}

## Wavelengths on one fiber {#sec-fiber-wavelengths}

A fiber can carry more than one signal, each on its own wavelength. Coarse wavelength
division multiplexing, [CWDM]{.index}, uses the ITU-T G.694.2 grid: 18 channels, 20 nm
apart, starting at 1271 nm:

```pycon
>>> from ictdesign.optical import grid
>>> grid.CWDM_COUNT, grid.CWDM_FIRST_NM, grid.CWDM_SPACING_NM
(18, 1271, 20)
>>> grid.cwdm_channels()[:4]
(1271, 1291, 1311, 1331)
>>> grid.cwdm_channel(1310)
1311
```

The 10GBASE-LR transceivers of chapter [@sec-fiber-link] work at 1310 nm, which falls in
the 1311 nm channel. If the campus ever needs more capacity than the 24 strands give, CWDM
optics on the other channels can share the same fibers.

## Summary {#sec-fiber-summary}

- Fibers are named by tube and color, twelve colors repeated, and every schedule gives
  both.
- A splice plan joins strands across a closure; `check()` finds a fiber spliced twice.
- Polarity methods combine trunks, adapters and cords so transmit meets receive; the
  library traces every lane and refuses angled plugs where they can't meet.
- An OTDR trace is compared with the design, event by event, against each event's limit.
- CWDM puts up to 18 wavelengths on one fiber.

## Exercises {#sec-fiber-exercises}

1. What tube and color is fiber 30 of a 48-fiber cable?
2. Splice F1's fibers 1 to 12 to a new 12-fiber cable D1 instead of P1. What does the
   schedule show for D1's fiber 12?
3. Which polarity methods pass with APC plugs? Try each of `polarity.METHODS`.
4. Make a synthetic trace with a 0.8 dB bend at 600 m. What kind of problem does
   `compare()` report?
