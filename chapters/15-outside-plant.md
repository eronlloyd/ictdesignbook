# Project: a campus outside plant {#sec-outside-plant}

Between the buildings, cables leave the shelter of walls and ceilings. The
[outside plant]{.index} is the cabling and pathways that cross the campus: duct banks under
roads and lawns, hand holes where cables can be reached, and the conduits that bring them
into each building. It's built with excavators, so mistakes are the most expensive of all.

Chapter [@sec-pathways] drew the duct bank between buildings 1 and 2. This project pulls
cable F1 of chapter [@sec-fiber-link] through it, and brings it into building 1.

## The problem {#sec-outside-plant-problem}

Cable F1 runs 1.2 km from building 1 to building 2, through the duct bank and four hand
holes. The contractor plans to pull it from hand hole to hand hole, with the cable stored in
a figure-eight at each one, but asks whether it could go in one pull. And where F1 enters
building 1, its entrance conduit runs 20 m inside the building to room 1MC. Does each pull
stay inside the cable's limits, and is the cable allowed that far inside?

## A pull, section by section {#sec-outside-plant-pull}

A pull's [tension]{.index} builds up along the run. Each straight adds the friction of the
cable's weight, each bend multiplies the tension, as a rope round a post does, and each
rise adds the weight being lifted. A `Run` lists its sections from end A to end B. The first
pull is from building 1's entrance to hand hole HH-1:

```pycon
>>> from ictdesign.cabling.cables import CableLine
>>> from ictdesign.pathways.pull import Run, Section, pull
>>> f1 = CableLine.of("fiber-osp", 1)
>>> f1.weight_kg_per_m, f1.max_tension_n
(0.073, 2700.0)
>>> first = Run(
...     (
...         Section.straight(12),
...         Section.bend(90, 0.9),
...         Section.straight(160),
...         Section.bend(45, 0.9),
...         Section.straight(60),
...         Section.bend(90, 0.9),
...         Section.up(4),
...     )
... )
>>> result = pull("F1, building 1 to HH-1", [f1], 102.26, first)
>>> first.length_m, round(result.tension_n, 1), result.passes_all
(236, 106.8, True)
>>> result.direction
'feed at B, pull out at A'
```

The pull is worked out both ways, because the same run is easier one way than the other.
Here it's easier to feed the cable in at the hand hole and pull it out at the building:
107 N, 4 % of what F1 may be pulled with. `bend_checks()` also holds each bend's radius to
the cable's least pulling radius, and its sidewall pressure to the cable's limit when it has
one.

## One pull for the whole route? {#sec-outside-plant-one-pull}

The whole route is about 1.2 km with eight 90° bends. Pulled in one go:

```pycon
>>> whole = Run(
...     (Section.straight(150),)
...     + (Section.bend(90, 0.9), Section.straight(150)) * 8
... )
>>> one = pull("F1, one pull", [f1], 102.26, whole)
>>> whole.length_m, round(one.tension_n), one.passes, one.governing
(1350, 7174, False, 'pulling tension')
>>> round(one.pct)
266
```

More than two and a half times the cable's limit. Each bend multiplies everything before it, so the tension
grows faster and faster along the run, as figure [@fig-pull-tension] shows:

```pycon
>>> from itertools import accumulate
>>> from ictdesign.draw.chart import Axis, LineChart, Series
>>> distance_m = list(accumulate(step.section.length_m for step in one.steps))
>>> tension_n = [round(step.tension_n) for step in one.steps]
>>> chart = LineChart(
...     distance_m,
...     [Series("Tension", tension_n)],
...     x_axis=Axis("Distance pulled (m)"),
...     y_axis=Axis("Tension (N)", lo=0),
...     width_mm=130,
...     height_mm=70,
... )
>>> tension = chart.drawing()
```

<!-- output: tension as pull-tension.svg -->
![The tension along a single 1350 m pull with eight bends. Each bend multiplies it, so it
passes F1's 2700 N limit well before the end.](figures/15-outside-plant/pull-tension.svg){#fig-pull-tension}

The contractor's plan stands: F1 is pulled from hand hole to hand hole, and the
figure-eight at each one starts the next pull from nothing.

## Into the building {#sec-outside-plant-entrance}

Outside plant cable isn't made to burn safely inside a building. The NEC lets an unlisted
outside plant cable run at most 15 m inside the point of entrance before it ends, or changes
to a listed cable. Building 1's entrance conduits are on its floor plan:

```pycon
>>> from ictdesign.spaces.entrance import EntranceCable, EntranceConduit, check
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> mc = Space("equipment-room", "1MC", rect(20000, 0, 3000, 2400))
>>> level1 = Layout(
...     Floor("Level 1", rect(0, 0, 40000, 24000), code="1"), spaces=[mc]
... )
>>> level1.entrance += [
...     EntranceConduit("EC-1", ((0, 1200), (20000, 1200))),
...     EntranceConduit("EC-2", ((0, 1600), (20000, 1600)), spare=True),
...     EntranceCable("F1", "", "fiber", "EC-1", od_mm=10.5),
... ]
>>> from textwrap import fill
>>> for problem in check(level1):
...     print(fill(problem.message, 75))
F1 runs 20 m inside the building unlisted; end it or change to listed cable
within 15 m of the point of entrance.
```

The check also asks for at least two 4 inch entrance conduits, one kept spare, and finds
that building 1 has them. F1 runs 20 m to room 1MC, so it's either spliced to a listed
cable in an enclosure near the wall, or ordered as a listed indoor/outdoor cable. The
design takes the second:

```pycon
>>> level1.entrance[2] = EntranceCable(
...     "F1", "", "fiber", "EC-1", od_mm=10.5, listed=True
... )
>>> check(level1)
[]
```

A listed indoor/outdoor cable is larger and heavier than plain outside plant cable, so the
pulls and the duct bank's fill are checked again with it. That's one line each.

## What comes next {#sec-outside-plant-next}

The campus's outside plant here is a set of separate checks: a duct bank, a pull, an
entrance. In ictdesign 0.7, a site model joins them: buildings, hand holes, duct banks and
cables on one campus plan, with the routes, slack and composite drawings a construction set
needs. This chapter's checks are the pieces that model is built from.

## Summary {#sec-outside-plant-summary}

- A `Run` is a pull's sections in order: straights, bends and rises. `pull()` works out the
  tension both ways, and names the limit that governs.
- Bends multiply tension, so long runs with many bends are pulled in sections, stored in a
  figure-eight at each hand hole.
- An unlisted outside plant cable may run at most 15 m inside a building. The entrance check
  finds a longer one, and too few or too small entrance conduits.

## Exercises {#sec-outside-plant-exercises}

1. How many 90° bends can the single 1350 m pull take before it fails?
2. Pull two F1 cables together in the first section. What's the tension now?
3. Move room 1MC to 10 m from the west wall. Does unlisted cable pass?
4. Plan the pull from HH-1 to HH-2: 300 m straight with one 45° bend. Which way is easier?
