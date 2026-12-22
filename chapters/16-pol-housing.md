# Project: passive optical LAN for campus housing {#sec-pol}

A [passive optical LAN]{.index} (POL) takes the access switches out of the
telecommunications rooms. An optical line terminal (OLT) and passive splitters in one room
feed single-mode fiber to small optical network terminals (ONTs) at the rooms, and each
ONT's copper ports serve the jacks around it. There are no switches on the floors, no
copper runs longer than a few meters, and one fiber can serve 32 rooms.

The campus is adding residence hall 4. This project lays out a POL on its second floor,
compares it with the switched LAN it would replace, and checks the optical budget of every
ONT.

## The problem {#sec-pol-problem}

Each floor of residence hall 4 has 24 rooms in two rows along a 45 m corridor, and six
ceiling access points in the corridor. Each room has an outlet with two jacks. The floor's
telecommunications room, 4TR2, is at the west end. The housing office wants to know how a
POL compares with switches and copper: how many cables, how much copper, how much power?

## The floor {#sec-pol-floor}

The floor is a `Layout`, as in chapter [@sec-backbone], with a work area for each room and
an outlet in each. The access points' outlets are in the corridor, marked for wireless use:

```pycon
>>> from ictdesign.cabling.horizontal import Jack, Outlet
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> tr = Space("telecommunications-room", "4TR2", rect(0, 0, 3000, 3400))
>>> rooms = []
>>> for i in range(24):
...     x, y = 3000 + 3500 * (i % 12), 0 if i < 12 else 9000
...     rooms.append(
...         Space("work-area", f"Room 2{i + 1:02d}", rect(x, y, 3500, 6000))
...     )
>>> level2 = Layout(
...     Floor("Residence hall 4, level 2", rect(0, 0, 45000, 15000), code="2"),
...     spaces=[tr, *rooms],
... )
>>> for i in range(24):
...     x, y = 4750 + 3500 * (i % 12), 100 if i < 12 else 14900
...     level2.outlets.append(
...         Outlet(f"2-{i + 1:02d}", x, y, served_from="4TR2")
...     )
>>> for k in range(6):
...     level2.outlets.append(
...         Outlet(
...             f"2-AP{k + 1}",
...             6500 + 7000 * k,
...             7500,
...             faceplate="2-port-ceiling",
...             jacks=(Jack(),),
...             use="wireless",
...             served_from="4TR2",
...         )
...     )
>>> len(level2.outlets)
30
```

## A POL on the floor {#sec-pol-plan}

`pol.plan()` puts an ONT where the jacks are, a splitter in the room, and works out the
fiber, the power, and every ONT's optical budget against the PON class. Here, XGS-PON with
its N1 class and a four-port desktop ONT:

```pycon
>>> from ictdesign.network.pon import pol
>>> plan = pol.plan(level2, ont="desktop-4", pon_class="xgs-pon-n1")
>>> len(plan.onts), plan.split, plan.splitters, plan.olt_ports, plan.problems
(30, 32, 1, 1, ())
>>> plan.pads_db
(1.0,)
```

Thirty ONTs share one 1:32 splitter and one OLT port, with two spare outputs. The
`pads_db` is a surprise: each OLT port needs a 1 dB [attenuator]{.index}. The ODN is so short
that the nearest ONT would see too little loss. XGS-PON's N1 class needs at least 14 dB
between the OLT and an ONT, or the receivers can overload, and a 1:32 split on a few meters
of fiber comes close to that. The pad makes up the difference.

## Every ONT's budget {#sec-pol-budget}

Each ONT carries its own budget. The nearest and farthest:

```pycon
>>> first, far = plan.onts[0], max(plan.onts, key=lambda o: o.fiber_m)
>>> first.name, first.space, first.fiber_m
('ONT-01', 'Room 201', 10.7)
>>> far.name, far.fiber_m
('ONT-24', 60.8)
>>> first.optical.passes, far.optical.passes
(True, True)
```

Figure [@fig-split-plan] draws the split plan, with each ONT's fiber length and loss, and
the worst ONT marked:

```pycon
>>> from ictdesign.network.pon import split_plan
>>> drawing = split_plan(plan.odns[0], pon_class="xgs-pon-n1")
```

<!-- output: drawing as split-plan.svg at width -->
![The floor's split plan: the OLT port, a 1:32 splitter with its 1 dB pad in room 4TR2, and
thirty ONTs, the farthest marked.](figures/16-pol-housing/split-plan.svg){#fig-split-plan}

## POL or switches? {#sec-pol-compare}

`pol.switched()` lays out the switched LAN for the same outlets: a copper cable from the room
to every jack and enough access switches for them. `compare()` scores both, with two kinds
of ONT:

```pycon
>>> switched = pol.switched(level2)
>>> switched.switches, len(switched.cables), round(switched.copper_m)
(2, 54, 1906)
>>> for option in pol.compare(level2, onts=("desktop-4", "enclosure-24")):
...     scores = option.scores
...     print(
...         option.label(),
...         scores["cables"],
...         scores["copper_m"],
...         scores["power_w"],
...     )
lan=pol, ont=desktop-4 30.0 0.0 633.34
lan=pol, ont=enclosure-24 30.0 136.2 1533.34
lan=switched 54.0 1905.6 377.78
```

The POL with desktop ONTs needs 30 fibers instead of 54 copper cables, and no copper from
the room at all. But it draws more power: 633 W against 378 W, because 30 ONTs each use a
little even when idle. Which matters more is the housing office's decision, not the
library's. The library's job is to put both on the table with the same assumptions.

## The whole hall {#sec-pol-hall}

Four floors make 120 ONTs. A planner can ask instead what split the whole hall needs if its
OLT is in building 1's main room, 1.5 km away, on the −48 V plant of chapter [@sec-power]:

```pycon
>>> from ictdesign.network.pon import plan_area
>>> hall = plan_area(
...     "Residence hall 4",
...     120,
...     distance_m=1500,
...     pon_class="xgs-pon-n1",
...     unit="desks",
... )
>>> hall.chosen.split, hall.chosen.splitters, hall.chosen.olt_ports
(64, 3, (2, 3))
```

At 1.5 km, even a 1:64 split closes the budget, so three splitters and three OLT ports
serve the hall, with 10 % spare outputs. That's the centralized design. This chapter's
floor-by-floor design is the other choice, and the campus site model of ictdesign 0.7 will
let a planner try both on the real campus.

## Summary {#sec-pol-summary}

- `pol.plan()` lays out a POL on a floor plan: ONTs at the jacks, splitters and OLT ports in
  the room, fiber lengths, power, and every ONT's optical budget.
- A short ODN can lose too little; `pads_db` gives the attenuator each OLT port needs.
- `split_plan()` draws the ODN with each ONT's loss, and marks the worst.
- `pol.compare()` scores a POL against the switched LAN it replaces.
- `plan_area()` picks the split ratio for a whole serving area from its units and distance.

## Exercises {#sec-pol-exercises}

1. Use GPON class B+ instead. Does the floor still need a pad?
2. Add a second row of 12 rooms. How many OLT ports does the floor need now?
3. Try `enclosure-24` ONTs in zones of 20 m. How many ONTs, and how much copper?
4. At what distance from the OLT does the hall's 1:64 split stop fitting?
