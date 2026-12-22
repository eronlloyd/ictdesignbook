# Spaces and racks {#sec-spaces}

Equipment needs a room, and the room needs to be big enough. Too small a
[telecommunications room]{.index} is the most common and most stubborn mistake in a
building's design: by the time anyone notices, the walls around it belong to someone else.
And inside the room, every rack needs space in front to work on it and behind to reach its
cables.

This chapter sizes the telecommunications room on the second floor of building 1, puts two
cabinets in it with their clearances, and looks at the rails the equipment mounts to.

## The problem {#sec-spaces-problem}

The second floor of building 1 is 40 m by 24 m, mostly offices. The architect has drawn a
3 m by 2.4 m room for telecommunications, 1TR2, in its north-east corner. It will hold two
42U cabinets, 600 mm wide and 1070 mm deep. Is the room big enough, and where do the
cabinets go?

## Sizing a room {#sec-spaces-sizing}

ANSI/TIA-569 sizes a telecommunications room by the floor area it serves. A
[`Space`]{.index} says which room serves it with `served_by`:

```pycon
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> tr = Space("telecommunications-room", "1TR2", rect(36000, 0, 3000, 2400))
>>> offices = Space(
...     "work-area", "Offices", rect(0, 0, 36000, 24000), served_by=tr
... )
>>> level2 = Layout(
...     Floor("Level 2", rect(0, 0, 40000, 24000), code="2"),
...     spaces=[tr, offices],
... )
>>> from ictdesign.spaces import sizing
>>> sizing.served_m2(level2, tr)
864.0
>>> for problem in sizing.check(level2):
...     print(problem.message)
1TR2 is 3 m x 2.4 m; a TR serving 864 m² is at least 3.4 m x 3 m.
```

The room serves 864 m² of offices, and a room serving up to 1000 m² is at least 3 m by
3.4 m. The architect's room is a meter short. Found now, it's a line moved on a drawing.

## The room, enlarged {#sec-spaces-enlarged}

A `Space`'s outline can be changed, and the check runs again:

```pycon
>>> tr.outline = rect(36000, 0, 3000, 3400)
>>> sizing.check(level2)
[]
>>> name, kind, size_m, area_m2, served, needs, status = sizing.schedule(
...     level2
... )[0]
>>> size_m, served, needs, status
('3.4 x 3', '864', '3.4 m x 3 m', 'ok')
```

`schedule()` gives the row the room sizing schedule shows, for every telecommunications
space on the floor: its name, kind, size, area, the area it serves, what it needs, and
whether it passes.

## Clearances {#sec-spaces-clearances}

A rack needs space around it: in front, to install and work on equipment, and behind, to
reach the cables and the power. A [`Clearance`]{.index} gives those distances, and the
library has the published ones:

```pycon
>>> from ictdesign.spaces.clearances import clearance
>>> room_rule = clearance("tia-569-equipment-room")
>>> room_rule.front_mm, room_rule.rear_mm
(900.0, 600.0)
```

ANSI/TIA-569 keeps 900 mm in front of the equipment and 600 mm behind it.

## Placing the cabinets {#sec-spaces-placing}

The room is drawn on its own, starting at its north-west corner. The installer suggests
putting the cabinets close to the north wall, 300 mm from it, to leave the most room in
front:

```pycon
>>> room = Floor("Room 1TR2", rect(0, 0, 3000, 3400), code="2")
>>> tr_room = Space("telecommunications-room", "1TR2", rect(0, 0, 3000, 3400))
>>> layout = Layout(room, [tr_room])
>>> from ictdesign.spaces.racks import Rack, rack_type
>>> cabinets = [
...     Rack(rack_type("generic-cabinet-42u-600x1070"), name=name)
...     for name in ("AA01", "AA02")
... ]
>>> placed = layout.row(
...     cabinets, (900, 300), facing="south", clearance=room_rule
... )
>>> for problem in layout.check():
...     print(problem.message)
AA01: rear clearance runs past the floor's edge.
AA02: rear clearance runs past the floor's edge.
```

The cabinets face south, so their rears are to the north, and 300 mm is less than the
600 mm the rear needs. Each `PlacedRack` holds its corner, so moving the row is a change of
its `y_mm`:

```pycon
>>> for cabinet in placed:
...     cabinet.y_mm = 600
>>> layout.check()
[]
```

With 600 mm behind, 1070 mm of cabinet and 900 mm in front, the row takes 2570 mm of the
room's 3400 mm. Figure [@fig-tr-plan] shows it, with the clearances tinted.

```pycon
>>> from ictdesign.spaces.floor import floor_plan
>>> plan = floor_plan(layout, labels="identifier")
```

<!-- output: plan as tr-plan.svg at fit -->
![Room 1TR2 with cabinets AA01 and AA02, their front and rear clearances
tinted.](figures/10-spaces/tr-plan.svg){#fig-tr-plan}

## Working space for power {#sec-spaces-working-space}

Electrical equipment with live parts, such as a rack-mounted UPS or a panel, needs the
working space the NEC sets in section 110.26(A). It depends on the voltage to ground and on
what's across from the equipment, and the library gives it as a `Clearance` too:

```pycon
>>> from ictdesign.spaces.clearances import working_space
>>> working_space(120).front_mm
900.0
>>> working_space(277, condition=2).front_mm
1000.0
```

At 120 V to ground, the 900 mm the room already keeps in front of the cabinets is enough.
At 277 V, with a grounded wall across from the equipment, it's 1000 mm. A `Clearance` has
`union()`, which keeps the larger distance on every side, for a rack that must meet both.

## Rack rails {#sec-spaces-rails}

Equipment mounts to the rack's rails, and EIA/ECA-310 sets their pattern. A
[rack unit]{.index}, 1U, is 44.45 mm tall, and each unit has three holes:

```pycon
>>> from ictdesign.spaces import rails
>>> rails.rail("unit").length_mm
44.45
>>> rails.hole_centers_mm(2)
(6.35, 22.225, 38.1, 50.8, 66.675, 82.55)
>>> rails.unit_of_hole_mm(50.8)
2
```

The holes in a unit are 15.875 mm apart, and the gap across the boundary between two
units is 12.7 mm. That smaller gap is how an installer finds where one unit ends, and
`unit_of_hole_mm()` does the same from a measurement.

## Summary {#sec-spaces-summary}

- A telecommunications room is sized by the area it serves, and `sizing.check()` finds one
  too small.
- A `Clearance` holds the space in front of, behind and beside a rack. Published ones come
  from `clearance()`, and the NEC's from `working_space()`.
- `Layout.check()` finds a clearance that runs into a wall, and a placed rack moves by
  changing its corner.
- Rack rails repeat three holes a unit, with the smaller gap between units.

## Exercises {#sec-spaces-exercises}

1. How large a floor can one telecommunications room serve before the library asks for a
   second?
2. Add a third cabinet to the row. Does it fit in room 1TR2?
3. Turn the row to face north. Where must it start?
4. Which unit holds a hole 200 mm above the bottom of the rails?
