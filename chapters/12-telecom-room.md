# Project: a telecom room, port by port {#sec-telecom-room}

Part III builds the campus one project at a time. Each project starts with a problem,
draws on the chapters of Part II it needs, and ends with something an installer could
work from.

The first is the smallest: the telecommunications room on the first floor of building 2.
Its job is to connect each office's outlet to the network, one port at a time, and to name
every port, cord and cable so that a technician can find any of them years later. This
chapter builds its cabinet, patches it, names it in ANSI/TIA-606 form, labels it, and
exports it to NetBox.

## The problem {#sec-telecom-room-problem}

Room 1TR in building 2 holds a 12U wall cabinet, AA01. It has a fiber enclosure for the
backbone from building 1, a 48-port panel for the horizontal cables to the offices, and a
48-port equipment panel cabled from the back to the switch. The first twelve offices are
patched now, panel to panel, with 0.5 m Category 6A cords. Every port, cord and cable
needs a name and a label, and the operations team keeps its records in NetBox.

## The cabinet as text {#sec-telecom-room-text}

A cross-connect is written as text, as chapter [@sec-models] wrote a design: the rack, a
line for each device, then a line for each cable from the ports on one end to the ports on
the other. The cords are twelve lines that differ only in the port, so Python writes them:

```pycon
>>> racks = """
... cross-connect Building 2, room 1TR
... rack AA01, generic-wall-cabinet-12u
... U12 AA01-12, fiber-enclosure-1u
... U10 AA01-11, patch-panel-48-2u
... U9 cable-manager-1u
... U7 AA01-08, patch-panel-48-2u
... """
>>> cords = "".join(
...     f"AA01-08 {port} to AA01-11 {port}, cat6a, 0.5 m\n"
...     for port in range(1, 13)
... )
>>> print(cords.splitlines()[0])
AA01-08 1 to AA01-11 1, cat6a, 0.5 m
```

A panel is named by the rack and the top unit it takes: the 2U panel at U10 is AA01-11.
[`parse()`]{.index} reads the text into the cabinet and its cords, and refuses any line
whose ports or plugs don't fit:

```pycon
>>> from ictdesign.cabling.patching import diagnose, parse
>>> room = parse(racks + cords)
>>> len(room.plant.cables)
12
```

## A port patched twice {#sec-telecom-room-twice}

Patching by hand, it's easy to plug a second cord into a port already in use. In text, the
mistake is a line, and `diagnose()` points at it:

```pycon
>>> wrong = racks + cords + "AA01-08 12 to AA01-11 13, cat6a, 0.5 m\n"
>>> for problem in diagnose(wrong):
...     print(problem)
Line 19: AA01-08 front 12 is cabled twice (line 18). Each port takes one cable.
  AA01-08 12 to AA01-11 13, cat6a, 0.5 m
  ^^^^^^^^^^
```

The message names both lines and underlines the port. That's the same shape as the
problems of chapter [@sec-models]: where, what, and what to do.

## The cabinet, drawn {#sec-telecom-room-drawing}

`drawing()` draws the cabinet's front with every cord, in figure [@fig-cross-connect]:

```pycon
>>> front = room.drawing()
```

<!-- output: front as cross-connect.svg at fit -->
![Cabinet AA01 in room 1TR, with twelve cords from the equipment panel AA01-08 to the
horizontal panel AA01-11.](figures/12-telecom-room/cross-connect.svg){#fig-cross-connect}

## Names in TIA-606 form {#sec-telecom-room-names}

ANSI/TIA-606 names each space, rack, panel and port so that the name says where it is.
On a campus, administration class 3, a space's name includes its building:

```pycon
>>> from ictdesign import identifiers as ids
>>> ids.check_class(3, ids.Space("1TR"))
['Class 3 names the building: 1TR has none.']
>>> space = ids.Space("1TR", building="2")
>>> str(space), ids.check_class(3, space)
('2-1TR', [])
```

The rack is named by its place on the room's grid, and each panel by the rack and its
unit. `panel_of()` works out the unit from where the panel is mounted:

```pycon
>>> aa01 = ids.Rack("AA", "01", space)
>>> cabinet = room.racks[0]
>>> for device in cabinet.devices:
...     if device.name:
...         print(ids.panel_of(aa01, device, cabinet.rack_type))
2-1TR.AA01-12
2-1TR.AA01-11
2-1TR.AA01-08
```

A port adds a colon and its number, and a [patch cord]{.index} is named by its two ends with
a backslash between them, the near end first:

```pycon
>>> horizontal = ids.panel_of(aa01, cabinet.devices[1], cabinet.rack_type)
>>> port = ids.Port(horizontal, "01")
>>> str(port)
'2-1TR.AA01-11:01'
>>> far = ids.Port.parse("2-1TR.AA01-08:01")
>>> print(ids.Cable(port, far, cord=True).short())
AA01-11:01 \ AA01-08:01
```

`short()` leaves out the space, as a label in the room itself can.

## Labels {#sec-telecom-room-labels}

At the other end of each horizontal cable is an outlet. Office 1-104's outlet has two
jacks, each linked to the panel port its cable lands on, and the [labels]{.index} follow
from the links:

```pycon
>>> from ictdesign.cabling.horizontal import Jack, Outlet
>>> from ictdesign.spaces.floor import Floor, Layout, rect
>>> level1 = Layout(Floor("Building 2, level 1", rect(0, 0, 30000, 20000)))
>>> level1.outlets.append(
...     Outlet(
...         "1-104",
...         6000,
...         100,
...         jacks=(
...             Jack(link="2-1TR.AA01-11:01"),
...             Jack(link="2-1TR.AA01-11:02"),
...         ),
...     )
... )
>>> from ictdesign.cabling.labels import check, labels
>>> for label in labels(level1):
...     print(label.kind, label.text, label.copies)
outlet 1-104 1
jack 2-1TR.AA01-11:01 1
cable 2-1TR.AA01-11:01 2
jack 2-1TR.AA01-11:02 1
cable 2-1TR.AA01-11:02 2
```

A cable takes two labels, one at each end. `label_csv()` writes the same rows for a label
printer. And `check()` finds the mistake that labels are most prone to, the same name on
two things:

```pycon
>>> level1.outlets.append(
...     Outlet("1-105", 9000, 100, jacks=(Jack(link="2-1TR.AA01-11:02"),))
... )
>>> for problem in check(level1):
...     print(problem.message)
1-105 jack 1 and 1-104 jack 2 are both labeled 2-1TR.AA01-11:02.
```

## NetBox {#sec-telecom-room-netbox}

The operations team keeps the room in [NetBox]{.index}. `to_netbox()` shapes a layout as
NetBox's API takes it: plain data, in the order the objects are created. The cabinet is the
one parsed above, so NetBox gets the same devices the drawing shows:

```pycon
>>> from ictdesign.spaces.floor import Space
>>> from ictdesign.spaces.netbox import to_netbox
>>> tr = Layout(
...     Floor("Room 1TR", rect(0, 0, 2400, 2000), code="1TR"),
...     [Space("telecommunications-room", "1TR", rect(0, 0, 2400, 2000))],
... )
>>> placed = tr.row([cabinet], (900, 0), facing="south")
>>> data = to_netbox(tr, "building-2")
>>> list(data)
['locations', 'rack_roles', 'rack_groups', 'rack_types', 'racks', 'devices']
>>> [(d["name"], d["position"]) for d in data["devices"]]
[('AA01-12', 12), ('AA01-11', 10), (None, 9), ('AA01-08', 7)]
```

The cable manager has no name, so it goes to NetBox without one; NetBox allows that for a
device with no role in the network. The library only shapes the data. Sending it to a NetBox server is a job for pynetbox or
NetBox's REST API, and `from_netbox()` reads it back into a layout.

## Summary {#sec-telecom-room-summary}

- A cross-connect is text: racks, devices, and a line for each cable. Python can write the
  repetitive lines.
- `parse()` refuses, and `diagnose()` lists, ports cabled twice and plugs that don't fit.
- `identifiers` names spaces, racks, panels, ports and cords in ANSI/TIA-606 form, and
  `check_class()` says what a name lacks for its administration class.
- Labels follow from each jack's link, and `labels.check()` finds duplicates.
- `to_netbox()` shapes a room for NetBox.

## Exercises {#sec-telecom-room-exercises}

1. Patch all 48 ports. How many cords does the room need?
2. Name the cord from port 7 of the equipment panel to port 7 of the horizontal panel, as
   its label at the horizontal panel reads.
3. Office 1-110 needs four jacks. Add its outlet and print its labels.
4. Move the horizontal panel to U3. What's its name now?
