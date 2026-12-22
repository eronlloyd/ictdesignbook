# Project: a building's backbone and horizontal cabling {#sec-backbone}

A building's cabling has two parts. The [backbone]{.index} joins its telecommunications
rooms to the main cross-connect, floor to floor, up a riser. The [horizontal
cabling]{.index} joins each room to the outlets on its floor. Both have limits on length
and on the pathways they run in, and both need bonding to keep the equipment and the people
using it safe.

This project cables building 1: the backbone from room 1MC of chapter [@sec-drawings] to
the rooms on floors 2 and 3, the outlets on floor 2 from room 1TR2 of chapter
[@sec-spaces], and the bonding that joins them all.

## The problem {#sec-backbone-problem}

Building 1 has three floors. Its main cross-connect is in room 1MC on the first floor, and
each floor above has a telecommunications room, 1TR2 and 1TR3, stacked over it. Each needs
a 12-strand singlemode backbone, up through 4 inch sleeves between floors. Floor 2's
outlets are cabled from 1TR2 in Category 6A. How long is each cable, is each pathway big
enough, and how large is the bonding backbone?

## The backbone {#sec-backbone-backbone}

A `BuildingBackbone` holds the building's spaces, its riser pathways and its backbone
cables:

```pycon
>>> from ictdesign.spaces import backbone as bb
>>> building1 = bb.BuildingBackbone("Building 1")
>>> building1.spaces += [
...     bb.BackboneSpace("1MC", 1, kind="equipment-room"),
...     bb.BackboneSpace("1TR2", 2),
...     bb.BackboneSpace("1TR3", 3),
... ]
>>> building1.pathways += [
...     bb.RiserPathway("SLV-12", "emt", 103, (1, 2)),
...     bb.RiserPathway("SLV-23", "emt", 103, (2, 3)),
... ]
>>> building1.cables += [
...     bb.BackboneCable(
...         "BB-2", "1MC", "1TR2", "smf-os2", 12, 20, ("SLV-12",), od_mm=7.0
...     ),
...     bb.BackboneCable(
...         "BB-3",
...         "1MC",
...         "1TR3",
...         "smf-os2",
...         12,
...         25,
...         ("SLV-12", "SLV-23"),
...         od_mm=7.0,
...     ),
... ]
>>> report = bb.check(building1)
>>> report.problems
()
>>> {name: round(fill.fill_pct, 1) for name, fill in report.fills.items()}
{'SLV-12': 0.8, 'SLV-23': 0.4}
```

Each cable names the pathways it runs in, so the check fills each sleeve with what passes
through it, using `pathways.conduit` from chapter [@sec-pathways]. Both sleeves are nearly
empty, as a riser should be on its first day.

## Length limits {#sec-backbone-length}

ANSI/TIA-568 limits a backbone's length by its media. The owner asks whether a Category 6A
cable could run to 1TR3 as well, for a building system that only speaks copper:

```pycon
>>> bb.max_length_m(bb.media_family("smf-os2"))
3000
>>> bb.max_length_m(bb.media_family("cat6a"))
90
>>> building1.cables.append(
...     bb.BackboneCable(
...         "BB-3C",
...         "1MC",
...         "1TR3",
...         "cat6a",
...         1,
...         105,
...         ("SLV-12", "SLV-23"),
...         od_mm=7.6,
...     )
... )
>>> for problem in bb.check(building1).problems:
...     print(problem.message)
BB-3C is 105 m; a copper backbone runs at most 90 m.
```

The route up the riser and across the third floor is 105 m, too long for copper. The
building system gets a fiber media converter in 1TR3 instead, and the copper cable comes
out of the design:

```pycon
>>> building1.cables.pop().name
'BB-3C'
```

## Diverse paths {#sec-backbone-diverse}

Some buildings ask for every room to be reached on two paths, so that one cut can't take
it off the network. `diverse=True` asks the check for it:

```pycon
>>> building1.diverse = True
>>> for problem in bb.check(building1).problems:
...     print(problem.message)
1TR2 is reached on one path; diverse backbones need two.
1TR3 is reached on one path; diverse backbones need two.
>>> building1.diverse = False
```

An office building rarely needs this, and building 1 doesn't. A data hall, in chapter 14,
does.

## Outlets on floor 2 {#sec-backbone-outlets}

The horizontal cabling starts at the outlets. Each [`Outlet`]{.index} is a point on the
floor plan with its jacks, each jack linked to the panel port its cable lands on. Floor 2
is the layout of chapter [@sec-spaces], with cabinet AA01 in room 1TR2 and four outlets
along the south wall:

```pycon
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> from ictdesign.spaces.racks import Rack, rack_type
>>> tr = Space("telecommunications-room", "1TR2", rect(36000, 0, 3000, 3400))
>>> offices = Space(
...     "work-area", "Offices", rect(0, 0, 36000, 24000), served_by=tr
... )
>>> level2 = Layout(
...     Floor("Level 2", rect(0, 0, 40000, 24000), code="2"),
...     spaces=[tr, offices],
... )
>>> cabinet = level2.row(
...     [Rack(rack_type("generic-cabinet-42u-600x1070"), name="AA01")],
...     (37200, 600),
...     facing="south",
... )
>>> from ictdesign.cabling.horizontal import Jack, Outlet, check, links
>>> for n, x in enumerate((30000, 20000, 10000, 1000), start=1):
...     ports = (f"2TR.AA01-40:{2 * n - 1:02d}", f"2TR.AA01-40:{2 * n:02d}")
...     level2.outlets.append(
...         Outlet(
...             f"2-2{n:02d}",
...             x,
...             23900,
...             served_from="1TR2",
...             jacks=tuple(Jack("cat6a", port) for port in ports),
...         )
...     )
>>> check(level2)
[]
```

Figure [@fig-level2] shows the floor with its outlets, room and cabinet.

```pycon
>>> from ictdesign.spaces.floor import floor_plan
>>> plan = floor_plan(level2, labels="identifier")
```

<!-- output: plan as level2.svg at fit -->
![Floor 2 of building 1: room 1TR2 in the north-east corner and four outlets along the
south wall.](figures/13-backbone/level2.svg){#fig-level2}

## Link lengths {#sec-backbone-links}

ANSI/TIA-568 limits a horizontal link to 90 m from the panel to the outlet. Before any
route is drawn, `links()` estimates each link: up from the outlet to the ceiling, square
across it, down to the cabinet, with slack at both ends:

```pycon
>>> for link in links(level2)[::2]:
...     print(link.outlet, link.panel_port, link.length_m)
2-201 2TR.AA01-40:01 37.108
2-202 2TR.AA01-40:03 47.108
2-203 2TR.AA01-40:05 57.108
2-204 2TR.AA01-40:07 66.108
```

The farthest outlet, at the west end of the floor, is 66 m away, well inside the limit.
The estimate is square, not routed. The routing engine of ictdesign 0.7 will route each
link through the floor's real pathways.

## A room with no outlets {#sec-backbone-work-areas}

ANSI/TIA-568 asks for at least two outlet ports in each work area. The architect adds a
conference room:

```pycon
>>> level2.spaces.append(
...     Space(
...         "work-area",
...         "Conference 2-210",
...         rect(4000, 4000, 6000, 5000),
...         served_by=tr,
...     )
... )
>>> for problem in check(level2):
...     print(problem.message)
Work area Conference 2-210 has 0 outlet ports; it needs at least 2.
```

The check finds a room the cabling forgot, before the walls go up.

## Bonding {#sec-backbone-bonding}

ANSI/TIA-607 bonds every telecommunications room to one point, the primary bonding busbar
(PBB) in the main room, through a telecommunications [bonding backbone]{.index} (TBB) that
runs up the building. The TBB's size depends on its length:

```pycon
>>> from ictdesign.spaces import bonding
>>> ground = bonding.Building("Building 1")
>>> ground.rooms += [
...     bonding.BondedRoom(
...         "1MC", 1, kind="equipment-room", busbar="PBB", panel=True
...     ),
...     bonding.BondedRoom("1TR2", 2),
...     bonding.BondedRoom("1TR3", 3),
... ]
>>> ground.backbones.append(
...     bonding.Backbone("TBB-1", ("1MC", "1TR2", "1TR3"), length_m=12)
... )
>>> result = bonding.check(ground)
>>> result.tbb_sizes, result.tbc_size, result.problems
({'TBB-1': '1 AWG'}, '1 AWG', ())
```

A 12 m backbone is 1 AWG, and the conductor from the PBB to the electrical ground, the TBC,
is at least as large. A conductor never gets smaller on its way to earth.

## Summary {#sec-backbone-summary}

- A `BuildingBackbone` holds the spaces, riser pathways and backbone cables, and its check
  finds cables too long for their media, pathways too full, and single paths where two are
  needed.
- An `Outlet` is a point on the floor plan, each jack linked to its panel port.
  `horizontal.check()` finds work areas without enough outlets, and `links()` estimates each
  link's length.
- A bonding backbone is sized by its length, and the bonding conductor to ground is never
  smaller.

## Exercises {#sec-backbone-exercises}

1. Building 1 gains a fourth floor, 4 m above the third. Add room 1TR4 and its backbone.
   How large is the TBB now?
2. How long would floor 2 have to be before its farthest outlet is too far from 1TR2?
3. Give conference room 2-210 a four-port outlet on its north wall, and check the floor.
4. Make the backbone diverse: what does the building need that it doesn't have?
