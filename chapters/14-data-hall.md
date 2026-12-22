# Project: a data hall for a GPU cluster {#sec-data-hall}

The campus is building a research computing center: building 3, with a hall of GPU
servers. A data hall is designed the other way round from an office. An office starts with
its rooms, and the cabling follows. A data hall starts with what it must compute, and the
racks, rows, power, cooling, fabric and rooms all follow from that.

This project plans the hall from its compute requirement, checks the plan, tests it on a
floor, and looks at what its power can lose and still run.

## The problem {#sec-data-hall-problem}

The research group has funding for four scalable units of NVIDIA DGX B200 systems, and the
university wants the hall built to BICSI 002 availability class F3: it can be maintained
without shutting down. How many racks is that, how much power and cooling, how many fabric
fibers, and how much floor?

## A requirement {#sec-data-hall-requirement}

A [`Requirement`]{.index} says what the hall is for, in a planner's terms. `compose()` turns
it into a capacity plan, one module at a time: compute, network, hall, power, cooling and
support:

```pycon
>>> from ictdesign.planning import Requirement, compose, system
>>> need = Requirement(
...     "Building 3 GPU cluster", system="dgx-b200", sus=4, availability="F3"
... )
>>> plan = compose(need)
>>> from ictdesign.spaces.capacity import report
>>> result = report(plan)
>>> result.racks, round(result.it_kw), round(result.facility_kw), result.passes
(38, 1926, 2504, True)
```

Four scalable units take 38 racks, 1926 kW of IT load, and 2504 kW for the whole facility
once cooling and losses are added. The system's data says where its numbers come from:

```pycon
>>> b200 = system("dgx-b200")
>>> b200.node_kw, b200.width_mm, b200.depth_mm
(14.3, 600, 1200)
>>> print(b200.source.split(":")[0])
NVIDIA DGX B200 User Guide, Introduction
```

## The spaces {#sec-data-hall-spaces}

The plan names every room the hall needs, each with its area and where that came from:

```pycon
>>> for space in plan.spaces:
...     print(space.name, round(space.area_m2.value))
DH-1 89
MDA-1 34
ELEC-A 173
ELEC-B 173
MECH-A 72
MECH-B 72
ER-1 30
SUPPORT 150
```

The hall itself, DH-1, is 89 m², but the rooms that serve it are far larger. Class F3 asks
for two power paths, A and B, so there are two electrical rooms and two mechanical rooms. A
GPU hall is mostly not a hall.

## The fabric {#sec-data-hall-fabric}

The network module builds the GPU fabric from NVIDIA's reference architecture, a rail-
optimized fat tree, and counts what it takes:

```pycon
>>> from ictdesign.network.rail import fabric_counts, superpod
>>> fabric = fabric_counts(superpod("dgx-b200", sus=4))
>>> fabric.leaves, fabric.spines, fabric.node_links, fabric.spine_links
(32, 16, 1020, 1024)
>>> fabric.lit_fibers, fabric.strands
(16352, 24528)
```

Over two thousand links, and 24,528 strands of fiber to land in the main distribution area,
MDA-1. That's more fiber than the rest of the campus put together, and it's why a GPU
hall's cabling is planned before its rooms are drawn.

## When the utility can't supply it {#sec-data-hall-utility}

The campus's utility can bring 2000 kW to building 3. A requirement can carry that limit:

```pycon
>>> limited = compose(
...     Requirement(
...         "Building 3 GPU cluster",
...         system="dgx-b200",
...         sus=4,
...         availability="F3",
...         utility_kw=2000,
...     )
... )
>>> for problem in report(limited).problems:
...     print(problem.message)
Facility load at PUE 1.3: 2,504 kW over the 2,000 kW provided.
```

The hall needs 2504 kW at a PUE of 1.3, the planning default. Either the utility upgrades
the service, the cooling gets better, or the cluster starts with fewer scalable units. A
planner tries each by changing one line, and `planning.sweep` tries a range of them at
once. Here, the utility agrees to upgrade, and the plan goes ahead at four.

## A test fit {#sec-data-hall-fit}

Numbers that fit on paper can still fail in a room. `fit_layout()` lays the plan out on a
floor: rows of hot and cold aisles with their clearances, an overhead tray over each row,
the A and B rooms on opposite sides, and then checks it all:

```pycon
>>> from ictdesign.planning import fit_layout
>>> fit = fit_layout(plan)
>>> len(fit.layout.racks), fit.passes, round(fit.floor_m2)
(38, True, 852)
```

The test fit isn't a design. It's a check that the plan's areas, aisles and heights work,
and its layout is a `Layout` like the ones of chapters [@sec-spaces] and [@sec-backbone].
Figure [@fig-hall-section] cuts across the hall's two rows, with the trays over them.

```pycon
>>> from ictdesign.planning import review_set
>>> drawings = review_set(plan, fit)
>>> section = drawings["section.svg"]
```

<!-- output: section as hall-section.svg at fit -->
![A section across the hall's rows A and B: the racks, the cold aisle between them, the
trays above, and the ceiling.](figures/14-data-hall/hall-section.svg){#fig-hall-section}

`review_set()` draws the whole review set: plan, section, elevation, power, cooling,
network, and the load against capacity of figure [@fig-hall-capacity].

```pycon
>>> capacity = drawings["capacity-stack.svg"]
```

<!-- output: capacity as hall-capacity.svg at width -->
![Load against capacity for the hall and the MDA: IT load, power provided, heat to air and
air cooling.](figures/14-data-hall/hall-capacity.svg){#fig-hall-capacity}

## What it can lose {#sec-data-hall-failures}

Class F3 means the hall keeps running while any one part of its power is maintained. The
plan's power is a graph, from the utility to each space, and the graph says what a single
failure cuts off:

```pycon
>>> from ictdesign.planning.graphs import (
...     disjoint_paths,
...     power_graph,
...     single_points_of_failure,
... )
>>> power = power_graph(plan)
>>> single_points_of_failure(power, ["utility"], ["space:DH-1"])
['swgr', 'transformer', 'utility']
>>> disjoint_paths(power, "swgr", "space:DH-1")
2
```

From the switchgear down there are two paths that share nothing, A and B. Above it, the
utility, its transformer and the switchgear are single, as they are in class F3, and the
generators on each path carry the hall when the utility is gone. Figure [@fig-hall-power]
draws it as a single line.

```pycon
>>> single_line = drawings["power-single-line.svg"]
```

<!-- output: single_line as hall-power.svg at width -->
![The hall's power: utility, transformer and switchgear, then paths A and B, each with its
transfer switch, generator, UPS and distribution, to the hall and the MDA.](figures/14-data-hall/hall-power.svg){#fig-hall-power}

Routing the fabric's fibers through the trays is the routing engine's work, which comes in
ictdesign 0.7, and so does the hall's plan at a size a book page can show.

## Summary {#sec-data-hall-summary}

- A `Requirement` names the compute system, its size and the availability class, and
  `compose()` turns it into a capacity plan of racks, power, cooling, fabric and rooms.
- Every number in the plan carries its source, and `report()` finds what doesn't fit, such
  as a utility too small.
- `fabric_counts()` counts a GPU fabric's switches, links and fibers.
- `fit_layout()` tests the plan on a floor, and `review_set()` draws it.
- The power graph shows the single points of failure and the independent paths.

## Exercises {#sec-data-hall-exercises}

1. Plan the hall at class F1. Which single points of failure does it add?
2. How many scalable units fit the utility's 2000 kW, at a PUE of 1.3?
3. How many fabric strands would eight scalable units need?
4. Plan the same hall with DGX GB200 systems. How do the racks, power and floor change?
