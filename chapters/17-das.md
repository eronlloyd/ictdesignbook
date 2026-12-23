# Project: public safety radio on one floor {#sec-das}

When firefighters go into a building, their radios have to work inside it. Concrete,
steel and low-emissivity glass can cut a radio signal to nothing, so the fire code asks
many buildings for an emergency responder communication enhancement system,
[ERCES]{.index} (formerly ERRCS): a bidirectional amplifier (BDA) that brings the public
safety signal in from a donor antenna, and a [distributed antenna system]{.index} (DAS) of
coax, splitters and antennas that spreads it through the building.

This project designs the DAS for floor 2 of building 1, predicts its coverage, grades it
the way the fire code's acceptance test will, and reviews the installation.

## The problem {#sec-das-problem}

Floor 2 of building 1 is 40 m by 24 m, divided into five wings by four masonry walls, each
of which takes 20 dB out of the signal. The BDA in room 1TR2 puts out 24 dBm, shared by
eight public safety channels around 770 MHz. The building follows IFC 2021, section 510:
95 % of the floor must get at least −95 dBm. How many antennas does the floor need?

## A DAS as one line {#sec-das-tree}

A DAS tree is written as one line, the way a riser diagram reads: the source, then each
element in turn, with `>` between them. Start with one antenna in the middle of the floor,
30 m of 1/2 inch coax from the BDA:

```pycon
>>> from ictdesign.network.wireless import das
>>> one = das.parse("BDA 24dBm/8 > coax:1/2:30 > ant:ceiling-omni:A1")
>>> level = das.downlink(one, mhz=770)
>>> [
...     (a.name, a.per_channel_dbm, a.eirp_per_channel_dbm)
...     for a in level.antennas
... ]
[('A1', 13.11, 16.11)]
```

`24dBm/8` is 24 dBm shared by eight channels, so each gets 9 dB less. The coax takes off a
little more, and the antenna's gain adds 3 dB back: 15.8 dBm per channel radiated.

## Coverage {#sec-das-coverage}

`coverage()` predicts the signal on a grid over the floor, through the walls, from where each
antenna is placed:

```pycon
>>> from ictdesign.network.wireless.coverage import coverage
>>> from ictdesign.network.wireless.materials import Wall
>>> from ictdesign.network.wireless.placement import PlacedAntenna, Placement
>>> floor = ((0, 0), (40000, 0), (40000, 24000), (0, 24000))
>>> walls = [
...     Wall((x, 0), (x, 24000), loss_db=20)
...     for x in (8000, 16000, 24000, 32000)
... ]
>>> middle = Placement((PlacedAntenna("A1", 20000, 12000),))
>>> predicted = coverage(one, middle, mhz=770, outline=floor, walls=walls)
>>> predicted.share(-95.0)
1.0
```

Every cell is above −95 dBm. But a prediction is a median: half the real readings will be
lower, and indoor signals vary by several decibels from point to point. Asking for 95 %
reliability in each cell adds a fade margin:

```pycon
>>> predicted.share(-95.0, reliability=0.95)
0.79
```

Only 79 % of the floor is covered with that margin. Figure [@fig-one-antenna] shows why:
the two end wings are behind two walls each.

```pycon
>>> from ictdesign.network.wireless.heatmap import heat_map
>>> heat = heat_map(
...     predicted, floor, threshold_dbm=-95.0, walls=walls, placement=middle
... )
```

<!-- output: heat as one-antenna.svg at fit -->
![The downlink from one antenna in the middle of floor 2. The middle wings are strong; the
two end wings, behind two walls each, are 30 dB weaker.](figures/17-das/one-antenna.svg){#fig-one-antenna}

## Two antennas {#sec-das-two}

The design moves to two antennas, one in each half of the floor, from a two-way splitter.
Their coax runs differ, so their levels differ:

```pycon
>>> two = das.parse(
...     "BDA 24dBm/8 > coax:1/2:25 > split:2("
...     "coax:1/2:15 > ant:ceiling-omni:A1 | "
...     "coax:1/2:35 > ant:ceiling-omni:A2)"
... )
>>> level = das.downlink(two, mhz=770)
>>> [(a.name, a.eirp_per_channel_dbm) for a in level.antennas], level.spread_db
([('A1', 12.28), ('A2', 11.04)], 1.24)
>>> das.check(two, downlink_mhz=770, max_spread_db=3.0)
[]
```

A spread of 1.24 dB between the antennas is well inside a 3 dB target, so no coupler needs
balancing, and the check finds nothing else: every part is in its band and inside its
power rating. With the antennas in each half:

```pycon
>>> halves = Placement(
...     (PlacedAntenna("A1", 30000, 12000), PlacedAntenna("A2", 10000, 12000))
... )
>>> predicted = coverage(two, halves, mhz=770, outline=floor, walls=walls)
>>> predicted.share(-95.0, reliability=0.95)
1.0
```

## The uplink {#sec-das-uplink}

A radio has to be heard as well as hear. On the uplink, a firefighter's portable is received
by the nearest antenna, and the coax and splitter in front of the BDA add to its noise:

```pycon
>>> up = das.uplink(two, mhz=799, bda_noise_figure_db=5.0)
>>> [(a.name, a.path_gain_db, a.noise_figure_db) for a in up.antennas]
[('A1', -5.74, 10.74), ('A2', -7.0, 12.0)]
```

Each antenna sees the BDA through its path's loss, so its noise figure is the BDA's 5 dB
plus that loss.

## The acceptance test {#sec-das-acceptance}

When the system is installed, the fire code's [acceptance test]{.index} divides each floor
into a grid of about 20 areas and reads the signal near the center of each. IFC 2021 fails a
floor with more than one failed area. The library builds the same grid, and grades a
prediction against it before anything is installed:

```pycon
>>> from ictdesign.network.wireless import erces
>>> ifc = erces.profile("ifc-2021")
>>> ifc.general_pct, ifc.downlink_dbm, ifc.grid_cells
(95.0, -95.0, 20)
>>> grid = erces.acceptance_grid(floor, ifc)
>>> len(grid.areas), (grid.rows, grid.cols)
(20, (4, 5))
>>> graded = erces.grade(grid, predicted, ifc)
>>> graded.passed, graded.failures, graded.basis
(True, (), 'predicted')
```

The basis says what was graded. A prediction grades signal strength only. Delivered audio
quality (DAQ) is graded from measurements on site, never predicted, and an AHJ can amend
any of the profile's values with `override()`.

## The installation {#sec-das-installation}

The fire code asks more of an ERCES than coverage: standby power, isolation between the
donor and the building's antennas, enclosures, survivable pathways, and supervision of the
system's faults. `check()` reviews them:

```pycon
>>> site = erces.Installation(
...     battery_h=8,
...     donor_isolation_db=100,
...     system_gain_db=75,
...     booster_nema="4",
...     battery_nema="4",
...     pathway_level=2,
...     monitored=frozenset(ifc.monitoring),
... )
>>> for problem in erces.check(ifc, site):
...     print(problem.message)
Standby power runs the system 8 h; IFC 2021 section 510 asks for 12 h.
```

The battery was sized for 8 hours, the figure an older edition asked for. Twelve it is.

## Summary {#sec-das-summary}

- A DAS tree is one line of text. `downlink()` and `uplink()` give the level and noise at
  every antenna, and `check()` and `balance()` review and even it out.
- `coverage()` predicts the signal through the walls. A median prediction needs a fade
  margin, asked for with `reliability`.
- `erces` holds the fire code's profile, builds the acceptance test grid, grades a
  prediction or a measurement, and reviews the installation.
- Wi-Fi prediction uses the same coverage engine, and is refined over the 0.6 releases.

## Exercises {#sec-das-exercises}

1. With one antenna, how much more BDA power covers 95 % of the floor with the fade margin?
2. Replace the walls' 20 dB with ITU-R P.2040 concrete 200 mm thick. What changes?
3. Grade the two-antenna design under NFPA 1225 instead of IFC 2021.
4. Feed the two antennas from a 10 dB tap instead of a splitter. What does `balance()`
   choose?
