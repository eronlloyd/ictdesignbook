# Quantities, units and precision {#sec-units}

A design is mostly numbers: lengths, losses, sizes, weights and powers. They arrive in
whatever units the source used. A site plan is in feet, a conduit is sold by its trade size,
a ground wire by its gauge, and a transceiver's data sheet in dBm. Mixing them up is one of
the oldest ways to get a design wrong.

This chapter shows how the library keeps them straight. You'll see why every quantity
carries its unit in its name, how imperial measurements come in at the edges, why a conduit
size isn't converted at all, how decibels work, and how the library decides that two numbers
are equal.

## The problem {#sec-units-problem}

The fiber link from chapter [@sec-fiber-link] is going to be built. The contractor's site
plan measures the route between the buildings as 3,940 ft. The duct the cable will be pulled
through is a 1-1/4 inch conduit, and the cable's armor will be bonded with a 6 AWG
conductor. Before any of this goes into the design, each number needs to be read the way
the library reads it.

## Units in every name {#sec-units-names}

In chapter [@sec-fiber-link] the link's length came back as `length_m`. That's not a
coincidence. Every quantity in the library has its unit at the end of its name: `od_mm`,
`loss_db`, `tension_n`, `launch_dbm`. You can't read a value in the wrong unit, because the
unit is in front of you every time you use it.

The library works in metric units inside: millimeters and meters for lengths, mm² for
areas, newtons for force, and dB and dBm for light and radio. Imperial units are converted
at the edges, as numbers come in or go out. The [`units`]{.index} module holds the exact
factors:

```pycon
>>> from ictdesign import units
>>> units.MM_PER_IN, units.M_PER_FT
(25.4, 0.3048)
>>> units.ft_to_m(3940)
1200.912
```

So the contractor's 3,940 ft is 1,200.912 m, close to the 1.2 km the design assumed.

A cable assembly is the one model that stores a length with a separate unit, because NetBox
stores it that way. Its `length_m` converts, whatever the unit:

```pycon
>>> from dataclasses import replace
>>> from ictdesign.cabling.assemblies import assembly
>>> cord = assembly("lc-lc-duplex-os2-3m")
>>> cord.length, cord.length_unit, cord.length_m
(3, 'm', 3.0)
>>> run = replace(cord, length=3940, length_unit="ft")
>>> run.length_m
1200.912
```

## Soft and hard conversions {#sec-units-conversions}

The feet to meters conversion is a [soft conversion]{.index}: a measured value multiplied
by an exact factor. Its result is as precise as the measurement.

A conduit's size isn't a measurement. "1-1/4" is a name, a trade size, and its metric
equivalent is another name, a metric designator. The two are matched in a table, not by
arithmetic. That's a [hard conversion]{.index}:

```pycon
>>> from ictdesign.pathways.sizes import BY_TRADE_IN
>>> BY_TRADE_IN[1.25]
TradeSize(metric=35, trade='1-1/4', trade_in=1.25)
>>> units.in_to_mm(1.25)
31.75
```

The metric designator for a 1-1/4 conduit is 35, not 31.75. Neither number is the conduit's
actual inside diameter, which depends on the kind of conduit. Chapter 9 sizes conduit from
its real dimensions.

Wire gauges are names too. [AWG]{.index} sizes are defined by a formula, and the library
keeps each size's area and diameter, with the source of the definition:

```pycon
>>> from ictdesign.power import conductors
>>> ground = conductors.size("6 AWG")
>>> ground.area_mm2, ground.diameter_mm
(13.302, 4.1154)
>>> ground.source.startswith("AWG definition, ASTM B258")
True
```

A 6 AWG conductor is 13.3 mm², a little less than a 16 mm² metric conductor. The two are
close but not the same, so a design that specifies one can't silently use the other.

## Decibels {#sec-units-db}

Losses in chapter [@sec-fiber-link] were in [decibels]{.index}, and the transceivers'
powers in [dBm]{.index}. A decibel is a ratio on a logarithmic scale, so losses along a path
add up, where the powers they stand for would multiply. dBm is power compared with
1 milliwatt. The radio module converts between them:

```pycon
>>> from ictdesign.network.wireless import rf
>>> round(rf.dbm_to_mw(-2.71), 3)
0.536
>>> round(rf.dbm_to_mw(3), 2), round(rf.mw_to_dbm(0.5), 2)
(2.0, -3.01)
```

The link's 2.71 dB means that a little more than half the light arrives. Every 3 dB halves
the power, and every 10 dB divides it by ten. Figure [@fig-db] shows how quickly that adds
up:

```pycon
>>> from ictdesign.draw.chart import Axis, LineChart, Series
>>> loss_db = list(range(0, 21, 2))
>>> left_pct = [round(100 * rf.dbm_to_mw(-x), 1) for x in loss_db]
>>> left_pct[:4]
[100.0, 63.1, 39.8, 25.1]
>>> chart = LineChart(
...     loss_db,
...     [Series("Power left", left_pct)],
...     x_axis=Axis("Loss (dB)"),
...     y_axis=Axis("Power left (%)", lo=0),
...     width_mm=130,
...     height_mm=70,
... )
>>> d = chart.drawing()
```

<!-- output: d as db-scale.svg -->
![The share of the light left after each loss. Every 3 dB halves it; at 10 dB a tenth is
left.](figures/02-units/db-scale.svg){#fig-db}

## How precise is a number? {#sec-units-precision}

Inside the library, every number is kept at full precision. Nothing is rounded during a
calculation, and a check compares the unrounded value with its limit. Rounding happens only
when a number is shown to a person. The [`precision`]{.index} module rounds each quantity to
the decimals its unit calls for, read from the end of its name:

```pycon
>>> from ictdesign import precision
>>> precision.fmt(2.7061, "loss_db"), precision.fmt(1206.044, "length_m")
('2.71 dB', '1206.04 m')
>>> precision.fmt(-10.912, "rx_min_dbm"), precision.fmt(13.302, "area_mm2")
('-10.9 dBm', '13.3 mm²')
```

Comparisons need care too. Computers store most decimal numbers only approximately, so
`0.1 + 0.2` is not exactly `0.3`. A check that a value is within its limit allows for that
noise and nothing more, a [tolerance]{.index} of one part in a billion:

```pycon
>>> 0.1 + 0.2 == 0.3
False
>>> precision.within(0.1 + 0.2, 0.3), precision.EPS
(True, 1e-09)
>>> precision.within(40.0001, 40.0)
False
```

A conduit filled to 40.0001 % of a 40 % limit fails, even though a report showing one
decimal would print both as 40.0 %. The check sees the real number.

## What if the plan were wrong? {#sec-units-what-if}

Suppose someone types the site plan's number into the design without its unit:

```pycon
>>> wrong = replace(cord, length=3940)
>>> wrong.length_m
3940.0
```

The link is now 3.9 km long, and nothing in that line looks wrong. This is why the library
names every unit, and why you should too: write `length=3940, length_unit="ft"`, or convert
with `units.ft_to_m` where the number comes in, and the mistake can't happen quietly. The
next chapter shows where the library's own numbers come from, each with its source.

## Summary {#sec-units-summary}

- Every quantity carries its unit in its name, and the library works in metric inside.
- Measured values are soft conversions, by exact factors; trade sizes and gauges are names,
  matched by table.
- Decibels add along a path; every 3 dB halves the power.
- Numbers are kept at full precision, compared with a tiny tolerance and rounded only for
  display.

## Exercises {#sec-units-exercises}

1. The site plan's route grows to 4,250 ft. What's the new length in meters, and what does
   chapter [@sec-fiber-link]'s channel lose at 1310 nm?
2. What metric designator matches a 2 inch trade size conduit?
3. Which AWG size is nearest to 4 mm²? Use `conductors.sizes("awg")`.
4. A receiver needs −14.4 dBm. How many milliwatts is that?
