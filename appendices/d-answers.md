# Answers to the exercises {#sec-answers}

Each answer is a session that the build runs, like the chapters' own, so every number here
is the one the library computes. The answers start from as little of their chapter as they
need, and say which of the chapter's steps they repeat. Open-ended exercises have no answer
here, since their answer is the reader's design, and neither have the few that only repeat a
whole chapter's model with one change.

## Chapter 1 {#sec-answers-1}

The answers rebuild chapter [@sec-fiber-link]'s channel with the permanent link's length,
and its cords, as arguments, and check 10GBASE-LR over it:

```pycon
>>> from dataclasses import replace
>>> from ictdesign.cabling.assemblies import assembly
>>> from ictdesign.cabling.channels import Channel, Equipment, Part
>>> from ictdesign.optical.budget import PowerInput, calculate_power
>>> cord = assembly("lc-lc-duplex-os2-3m")
>>> def campus(link_m, cords=cord):
...     link = replace(cord, name="Permanent link", length=link_m)
...     return Channel(
...         (
...             Equipment("Switch A", "lc", ports=2),
...             cords,
...             Part("lc-adapter"),
...             link,
...             Part("lc-adapter"),
...             cords,
...             Equipment("Switch B", "lc", ports=2),
...         )
...     )
>>> def budget(channel, **options):
...     loss_db = round(channel.total_loss(1310, **options), 2)
...     return calculate_power(
...         PowerInput.from_preset("10gbase-lr", attenuation_max_db=loss_db)
...     )
```

1. At 2.5 km the link still passes, with this margin left:

```pycon
>>> far = budget(campus(2500))
>>> far.passes, round(far.sensitivity_margin_db, 2)
(True, 2.19)
```

2. Ten meter cords add 14 m of fiber, at 1 dB/km, and no connections, so the loss hardly
   changes:

```pycon
>>> ten = replace(cord, length=10)
>>> round(campus(1200).total_loss(1310), 2)
2.71
>>> round(campus(1200, ten).total_loss(1310), 2)
2.72
```

3. The longest link that passes with grade B connectors, in whole meters:

```pycon
>>> passing = [
...     m for m in range(5000, 7000) if budget(campus(m), grade="B").passes
... ]
>>> max(passing)
5698
```

## Chapter 2 {#sec-answers-2}

1. The route's 4,250 ft in meters, and the channel's loss with it:

```pycon
>>> from ictdesign import units
>>> units.ft_to_m(4250)
1295.4
>>> route = replace(cord, length=4250, length_unit="ft")
>>> longer = Channel(
...     campus(1200).items[:3] + (route,) + campus(1200).items[4:]
... )
>>> round(longer.total_loss(1310), 2)
2.8
```

2. The metric designator of 2 inch trade size:

```pycon
>>> from ictdesign.pathways.sizes import BY_TRADE_IN
>>> BY_TRADE_IN[2].metric
53
```

3. The AWG size nearest to 4 mm², an odd gauge that few suppliers stock; the even sizes on
   either side of it are the ones bought:

```pycon
>>> from ictdesign.power import conductors
>>> nearest = min(conductors.sizes("awg"), key=lambda s: abs(s.area_mm2 - 4))
>>> nearest.text, nearest.area_mm2
('11 AWG', 4.1723)
```

4. −14.4 dBm in milliwatts:

```pycon
>>> from ictdesign.network.wireless import rf
>>> round(rf.dbm_to_mw(-14.4), 4)
0.0363
```

## Chapter 3 {#sec-answers-3}

1. The chapter's channel at 1550 nm with G.652.D fiber and grade C connectors:

```pycon
>>> round(campus(1200).total_loss(1550, fiber="G.652.D", grade="C"), 2)
1.36
```

2. The fusion splice's 0.3 dB is the `splice_db` of the `tia-568-3-max` allowance, whose
   source names ANSI/TIA-568.3:

```pycon
>>> from ictdesign.data import by_slug
>>> allowance = by_slug("components", "loss_allowance")["tia-568-3-max"]
>>> allowance["splice_db"], allowance["source"].split(",")[0]
(0.3, 'ANSI/TIA-568.3-D')
```

3. A 10 m cord by its part number, and its cable attenuation:

```pycon
>>> from ictdesign.cabling import catalog
>>> ten_m = catalog.read('[[sku]]\npart_number = "2LCU-2LCU-OS2-10M-B"\n')
>>> [
...     row
...     for row in catalog.performance(ten_m.assemblies[0])
...     if row[0] == "Cable attenuation"
... ]
[('Cable attenuation', '1 dB/km at 1310 and 1550 nm')]
```

## Chapter 4 {#sec-answers-4}

The answers start from the chapter's design after its first cord, at revision 7:

```pycon
>>> from textwrap import fill
>>> from ictdesign.design import (
...     Design,
...     add_rack,
...     add_space,
...     check,
...     connect,
...     from_text,
...     place,
...     to_text,
... )
>>> d = Design("Building 1 main cross-connect")
>>> d = add_space(d, "1MC", kind="equipment-room")
>>> d = add_rack(d, "AA01", "generic-wall-cabinet-12u", space="1MC")
>>> d = place(d, "AA01", "fiber-enclosure-1u", 10, name="AA01-10")
>>> d = place(d, "AA01", "cable-manager-1u", 9)
>>> d = place(d, "AA01", "fiber-enclosure-1u", 8, name="AA01-8")
>>> d = connect(d, "AA01-10 1-2 to AA01-8 1-2, lc-lc-duplex-os2-3m")
```

1. A second cord, one more edit:

```pycon
>>> two = connect(d, "AA01-10 3-4 to AA01-8 3-4, lc-lc-duplex-os2-3m")
>>> two.revision, check(two)
(8, [])
```

2. A 24-port panel at U9, where the cable manager is:

```pycon
>>> [p] = check(place(d, "AA01", "patch-panel-24-1u", 9))
>>> p.path
'racks[0].devices[3]'
>>> print(fill(p.message, 75))
Patch panel, 24-port copper, 1U overlaps Horizontal cable manager, 1U on
the front.
```

3. One answer, room 2TR with a single enclosure and panel:

```pycon
>>> tr = from_text(
...     """
... cross-connect Building 2 telecommunications room
... rack AB01, generic-wall-cabinet-12u
... U12 AB01-12, fiber-enclosure-1u
... U10 AB01-10, patch-panel-24-1u
... """
... )
>>> check(tr), [device.name for device in tr.racks[0].devices]
([], ['AB01-12', 'AB01-10'])
```

## Chapter 5 {#sec-answers-5}

1. The cabinet on the west wall, facing east: a wall cabinet needs no clearance behind it,
   so the check passes:

```pycon
>>> from ictdesign.spaces.floor import Floor, Layout, Space, floor_plan, rect
>>> from ictdesign.spaces.racks import Rack, rack_type
>>> room = Floor("Room 1MC", rect(0, 0, 3000, 2400), code="1")
>>> layout = Layout(room, [Space("equipment-room", "1MC", room.outline)])
>>> cabinet = Rack(rack_type("generic-wall-cabinet-12u"), name="AA01")
>>> placed = layout.row([cabinet], (0, 650), facing="east")
>>> layout.check()
[]
```

2. A third enclosure at U6, read back from the text:

```pycon
>>> from ictdesign.design import cross_connect
>>> text = to_text(d) + "\n"
>>> text = text.replace(
...     "U8 AA01-8, fiber-enclosure-1u\n",
...     "U8 AA01-8, fiber-enclosure-1u\nU6 AA01-6, fiber-enclosure-1u\n",
... )
>>> rack = cross_connect(from_text(text)).racks[0]
>>> [(device.name, device.position) for device in rack.devices]
[('AA01-10', 10), ('', 9), ('AA01-8', 8), ('AA01-6', 6)]
```

3. The `colorblind` style changes no layer as a whole: it restyles the six styles that tint
   a fill status and its tag, wherever they are drawn:

```pycon
>>> from ictdesign.draw.styles import builtin_style
>>> colorblind = builtin_style("colorblind")
>>> print(fill(colorblind.description, 75))
Fill statuses in blue, orange and vermilion, which colorblind readers tell
apart
>>> sorted(colorblind.styles)
['fill-dense', 'fill-dense-tag', 'fill-ok', 'fill-ok-tag', 'fill-over',
 'fill-over-tag']
```

## Chapter 6 {#sec-answers-6}

1. ANSI D paper, and the scale that fits the room's plan in the sheet's whole drawing area:

```pycon
>>> from ictdesign.draw.sheets import Project, SheetSet, fit_scale
>>> project = Project("Campus fiber link", "P-001")
>>> d_set = SheetSet(project, [], "ANSI D")
>>> x, y, w, h = d_set.area
>>> fit_scale(3000, 2400, w, h).label
'1:5'
```

2. Revision 1, issued for record, is the set's current revision, so every sheet in the index
   shows it:

```pycon
>>> from ictdesign.draw.sheets import Sheet, View
>>> from ictdesign.draw.store import Revision
>>> plan = floor_plan(layout, labels="identifier")
>>> revisions = [
...     Revision("0", "2026-12-21", note="Issued for construction"),
...     Revision("1", "2027-03-01", note="Issued for record"),
... ]
>>> record = SheetSet(project, [], "ANSI B", revisions)
>>> record.sheets = [
...     Sheet("T-101", "Room 1MC plan", [View(plan, record.area, "1:50")]),
... ]
>>> for row in record.index_rows():
...     print(*row, sep="  ")
T-000  Cover sheet  1
T-001  Sheet index  1
T-101  Room 1MC plan  1
```

3. Sheet T-501 with chapter [@sec-fiber-link]'s channel drawing, made from the channel of
   this appendix's chapter 1 answers. Scaled to fill the sheet, its text is too small to
   print, so it fails until the view is given a larger box or the drawing larger text:

```pycon
>>> from ictdesign.cabling.channels import channel_drawing
>>> drawing = channel_drawing(campus(1200), wavelength_nm=1310)
>>> record.sheets.append(
...     Sheet("T-501", "Fiber link", [View(drawing, record.area, "NTS")])
... )
>>> from textwrap import fill
>>> for p in record.check():
...     print(fill(f"{p.refs[0]} {p.kind}: {p.message}", 75))
T-501 text: 17 texts smaller than 1.8 mm at print size, the smallest 1.52
mm.
```

## Chapter 7 {#sec-answers-7}

1. Fiber 30 of a 48-fiber cable:

```pycon
>>> from ictdesign.cabling.splices import (
...     FiberCable,
...     SplicePlan,
...     schedule,
...     strand,
... )
>>> s = strand(FiberCable("F2", 48), 30)
>>> s.tube, s.tube_color, s.color
(3, 'Green', 'White')
```

2. F1's fibers 1 to 12 spliced to a 12-fiber cable D1; the schedule's last row is D1's
   fiber 12:

```pycon
>>> f1, d1 = FiberCable("F1", 24), FiberCable("D1", 12)
>>> drop = SplicePlan([f1], [d1], name="Drop splice")
>>> drop.join(f1, 1, d1, 1, count=12)
>>> schedule(drop)[-1]
(1, 12, 'F1', '1 Blue', 12, 'Aqua', 'D1', '1 Blue', 12, 'Aqua', 'fusion')
```

3. Each polarity method with APC plugs:

```pycon
>>> from ictdesign.cabling.polarity import METHODS, method
>>> [name for name in METHODS if not method(name, polish="apc").problems()]
['A', 'C', 'U1']
```

4. A bend of 0.8 dB at 600 m, on the chapter's link:

```pycon
>>> from ictdesign.cabling.catalog import channel
>>> from ictdesign.optical import otdr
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
>>> bent = otdr.synthetic(
...     link, 1310, 10, seed=1, extra=[otdr.SyntheticEvent(600.0, 0.8)]
... )
>>> found = otdr.compare(bent, link)
>>> [(p.kind, round(p.position_m)) for p in found.problems]
[('extra-event', 600)]
>>> print(fill(found.problems[0].message, 75))
a non-reflective event at 600.0 m the design does not have (0.80 dB): a
splice, or a bend if it loses more at 1550 nm
```

## Chapter 8 {#sec-answers-8}

1. Office 1-104 with 40 m of horizontal cable instead of 85 m:

```pycon
>>> from ictdesign.cabling.chain import parse
>>> def office(length_m):
...     return parse(
...         f"""
... channel Office 1-104
... equipment SW-1, RJ45
... cat6a-8p8c-3m
... part cat6a-jack, panel 1MC.AA01-6
... bulk Horizontal, Cat6A, {length_m} m
... part cat6a-jack, label 1-104-01
... RJ45 → RJ45, Cat6A, 2 m, color Blue
... equipment PC, RJ45
... """
...     )
>>> [round(row.db, 2) for row in office(85).loss(mhz=500)]
[2.72, 38.47, 0.89]
>>> [round(row.db, 2) for row in office(40).loss(mhz=500)]
[2.72, 18.1, 0.89]
```

2. The smallest budget, in whole watts, with no port denied by class:

```pycon
>>> from ictdesign.copper.poe import Port, Switch
>>> from ictdesign.power.poe import budget, port
>>> aps = [Port(f"AP-{i}", pd_class=6, priority=1) for i in range(1, 6)]
>>> cams = [Port(f"CAM-{i}", pd_class=4) for i in range(1, 5)]
>>> def denied(budget_w):
...     sw1 = Switch("SW-1", budget_w=budget_w, pse="Type 3", base_w=60)
...     return budget(sw1, aps + cams).denied
>>> min(w for w in range(370, 600) if not denied(w))
420
```

3. A class 8 access point on a Type 4 PSE, over the chapter's 85 m and 5 m of cords:

```pycon
>>> r8 = port(Port("AP-1-104", pd_class=8, length_m=85, cord_m=5), "Type 4")
>>> r8.passes, r8.pse_w, r8.cable_loss_w
(True, 80.35, 9.05)
```

## Chapter 9 {#sec-answers-9}

1. The most Category 6A cables that pass in 1 inch EMT, metric designator 27:

```pycon
>>> from ictdesign.cabling.cables import CableLine
>>> from ictdesign.pathways import conduit, ductbank, tray
>>> def fits(n):
...     return conduit.calculate("emt", 27, [CableLine.of("cat6a", n)]).passes
>>> max(n for n in range(1, 40) if fits(n))
4
```

2. The narrowest 4 inch deep ladder tray that holds 400 Category 6A cables:

```pycon
>>> def holds(width_in):
...     return tray.calculate(
...         "tia",
...         "ladder",
...         width_in * 25.4,
...         101.6,
...         [CableLine.of("cat6a", 400)],
...     ).passes
>>> next(w for w in tray.TRAY_WIDTHS_IN if holds(w))
18
```

3. A Category 6A cable 7.6 mm across, installed:

```pycon
>>> from ictdesign.cabling.bends import bend_radii
>>> print(bend_radii("utp-4pair", 7.6).installed.describe())
Installed, no load: R 30.4 mm (1.20 in), 4 × OD
```

4. The chapter's duct bank three conduits wide and one high:

```pycon
>>> wide = ductbank.calculate(
...     ductbank.DuctBankInput(
...         "pvc40",
...         ((103, 103, 103),),
...         depth_mm=760,
...         depth_requirement="nec-nonmetallic",
...         cables=(("A1", (CableLine.of("fiber-osp", 1),)),),
...     )
... )
>>> wide.passes, round(wide.width_mm, 1), round(wide.height_mm, 1)
(True, 647.7, 266.7)
```

## Chapter 10 {#sec-answers-10}

1. The most floor one telecommunications room may serve, from the library's sizing table:

```pycon
>>> from ictdesign.spaces import rails, sizing
>>> sizing.tr_sizes()[-1].max_served_m2
1000.0
```

2. A third 600 mm cabinet in room 1TR2's row, 900 mm from the west wall like the others:

```pycon
>>> from ictdesign.spaces.clearances import clearance
>>> room_rule = clearance("tia-569-equipment-room")
>>> def row_of(n, at, facing="south"):
...     room = Floor("Room 1TR2", rect(0, 0, 3000, 3400), code="2")
...     space = Space("telecommunications-room", "1TR2", room.outline)
...     layout = Layout(room, [space])
...     cabinets = [
...         Rack(rack_type("generic-cabinet-42u-600x1070"), name=f"AA0{i}")
...         for i in range(1, n + 1)
...     ]
...     layout.row(cabinets, at, facing=facing, clearance=room_rule)
...     return [p.message for p in layout.check()]
>>> row_of(3, (900, 600))
[]
```

3. Facing north, the row's front is to the north, so its north edge must be 900 mm from
   the north wall, where the chapter's south-facing row had 600 mm behind it:

```pycon
>>> row_of(2, (900, 900))
[]
>>> row_of(2, (900, 600), facing="north")
["AA01: front clearance runs past the floor's edge.",
 "AA02: front clearance runs past the floor's edge."]
```

4. The unit that holds a hole 200 mm above the bottom of the rails:

```pycon
>>> rails.unit_of_hole_mm(200)
5
```

## Chapter 11 {#sec-answers-11}

1. The longest run of 12 AWG from PP-2A to AA01 that drops 3 % or less:

```pycon
>>> from ictdesign.power.circuits import Circuit, Feed, Load
>>> from ictdesign.power.conductors import conductor
>>> a = Feed(
...     "PP-2A-1",
...     voltage_v=208,
...     amperage_a=20,
...     power_panel="PP-2A",
...     kind="redundant",
... )
>>> def drop(length_m):
...     run = Circuit(
...         a, conductor("12 AWG Cu"), length_m, loads=[Load("AA01", 2200)]
...     )
...     return run.check().drop_pct
>>> max(m for m in range(1, 100) if drop(m) <= 3)
56
```

2. A third switch in AA01: the UPS no longer holds it for 15 minutes at the end of its
   battery's life:

```pycon
>>> from ictdesign.power.batteries import Battery, DischargeTable
>>> from ictdesign.power.ups import Ups
>>> from ictdesign.power.ups import check as check_ups
>>> from ictdesign.spaces.racks import Device, device_type
>>> aa01 = Rack(rack_type("generic-cabinet-42u-600x1070"), name="AA01")
>>> aa01.devices += [
...     Device(device_type("switch-48-poe-1u"), u, name=name)
...     for name, u in (("SW-1", 40), ("SW-2", 38), ("SW-3", 36))
... ]
>>> table = DischargeTable(
...     minutes=(5, 10, 15, 30, 60),
...     watts_per_cell=(420, 290, 225, 140, 80),
...     end_v_per_cell=1.75,
... )
>>> def ups(cells):
...     return Ups(
...         "UPS-AA01",
...         module_kw=3,
...         module_kva=3,
...         mode="line-interactive",
...         battery=Battery("BAT-AA01", cells=cells, table=table),
...         efficiency=((0.5, 0.94), (1.0, 0.95)),
...     )
>>> held = check_ups(ups(12), [aa01], runtime_target_min=15)
>>> held.load_w, round(held.runtime_aged_min, 1), held.passes
(2100, 14.3, False)
```

3. The fewest cells that hold the chapter's AA01 at its maximum draw, 2200 W, for 15
   minutes at the end of the battery's life:

```pycon
>>> def holds(cells):
...     return check_ups(ups(cells), [2200], runtime_target_min=15).passes
>>> next(n for n in range(12, 60) if holds(n))
13
```

4. The smallest conductor that feeds OLT-1 from 30 m away, on the chapter's 30 A fuse:

```pycon
>>> from ictdesign.power import dc
>>> plant = dc.Plant("PL-1", rectifiers=3, rectifier_a=50)
>>> sizes = ["10 AWG Cu", "8 AWG Cu", "6 AWG Cu", "4 AWG Cu", "2 AWG Cu"]
>>> olt = [Load("OLT-1", 900)]
>>> next(
...     s
...     for s in sizes
...     if dc.feed(plant, "F-1", 30, conductor(s), 30, olt).passes
... )
'4 AWG Cu'
```

## Chapter 12 {#sec-answers-12}

1. All 48 ports patched, one cord each:

```pycon
>>> from ictdesign.cabling.patching import parse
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
...     for port in range(1, 49)
... )
>>> room = parse(racks + cords)
>>> len(room.plant.cables)
48
```

2. The cord's label at the horizontal panel names that end first:

```pycon
>>> from ictdesign import identifiers as ids
>>> space = ids.Space("1TR", building="2")
>>> aa01 = ids.Rack("AA", "01", space)
>>> cabinet = room.racks[0]
>>> horizontal = ids.panel_of(aa01, cabinet.devices[1], cabinet.rack_type)
>>> equipment = ids.panel_of(aa01, cabinet.devices[3], cabinet.rack_type)
>>> cord = ids.Cable(
...     ids.Port(horizontal, "07"), ids.Port(equipment, "07"), cord=True
... )
>>> print(cord.short())
AA01-11:07 \ AA01-08:07
```

3. Office 1-110's outlet with four jacks, on the horizontal panel's ports 13 to 16:

```pycon
>>> from ictdesign.cabling.horizontal import Jack, Outlet
>>> from ictdesign.cabling.labels import labels
>>> from ictdesign.spaces.floor import Floor, Layout, rect
>>> level1 = Layout(Floor("Building 2, level 1", rect(0, 0, 30000, 20000)))
>>> level1.outlets.append(
...     Outlet(
...         "1-110",
...         15000,
...         100,
...         faceplate="4-port-wall",
...         jacks=tuple(
...             Jack(link=f"2-1TR.AA01-11:{n:02d}") for n in range(13, 17)
...         ),
...     )
... )
>>> for label in labels(level1):
...     print(label.kind, label.text, label.copies)
outlet 1-110 1
jack 2-1TR.AA01-11:13 1
cable 2-1TR.AA01-11:13 2
jack 2-1TR.AA01-11:14 1
cable 2-1TR.AA01-11:14 2
jack 2-1TR.AA01-11:15 1
cable 2-1TR.AA01-11:15 2
jack 2-1TR.AA01-11:16 1
cable 2-1TR.AA01-11:16 2
```

4. The horizontal panel at U3, 2U tall, is named by its top unit:

```pycon
>>> from dataclasses import replace
>>> moved = replace(cabinet.devices[1], position=3)
>>> str(ids.panel_of(aa01, moved, cabinet.rack_type))
'2-1TR.AA01-04'
```

## Chapter 13 {#sec-answers-13}

The answers rebuild building 1's backbone and bonding from the chapter:

```pycon
>>> from ictdesign.spaces import backbone as bb
>>> from ictdesign.spaces import bonding
>>> def building(floors):
...     b = bb.BuildingBackbone("Building 1")
...     b.spaces.append(bb.BackboneSpace("1MC", 1, kind="equipment-room"))
...     b.spaces += [
...         bb.BackboneSpace(f"1TR{n}", n) for n in range(2, floors + 1)
...     ]
...     b.pathways += [
...         bb.RiserPathway(f"SLV-{n - 1}{n}", "emt", 103, (n - 1, n))
...         for n in range(2, floors + 1)
...     ]
...     b.cables += [
...         bb.BackboneCable(
...             f"BB-{n}",
...             "1MC",
...             f"1TR{n}",
...             "smf-os2",
...             12,
...             20 + 5 * (n - 2),
...             tuple(f"SLV-{k - 1}{k}" for k in range(2, n + 1)),
...             od_mm=7.0,
...         )
...         for n in range(2, floors + 1)
...     ]
...     return b
>>> bb.check(building(3)).problems
()
```

1. A fourth floor, 4 m above the third, and its room 1TR4. The TBB grows by 4 m:

```pycon
>>> four = building(4)
>>> bb.check(four).problems
()
>>> ground = bonding.Building("Building 1")
>>> ground.rooms += [
...     bonding.BondedRoom(
...         "1MC", 1, kind="equipment-room", busbar="PBB", panel=True
...     ),
...     *(bonding.BondedRoom(f"1TR{n}", n) for n in (2, 3, 4)),
... ]
>>> ground.backbones.append(
...     bonding.Backbone("TBB-1", ("1MC", "1TR2", "1TR3", "1TR4"), length_m=16)
... )
>>> bonding.check(ground).tbb_sizes
{'TBB-1': '2/0 AWG'}
```

2. A horizontal link runs at most 90 m. The farthest outlet's link is 66.108 m, and the
   links grow a meter for each meter the outlet moves west, so the floor could be this much
   longer before the farthest outlet is too far:

```pycon
>>> from ictdesign.cabling.horizontal import link_rules
>>> limit_m = link_rules().max_permanent_link_m
>>> limit_m, round(limit_m - 66.108, 1)
(90, 23.9)
```

4. Diverse paths need a second riser between each pair of floors, and a second cable to each
   room in it, each cable marked with the path it takes:

```pycon
>>> diverse = building(3)
>>> diverse.diverse = True
>>> diverse.pathways += [
...     bb.RiserPathway("SLV-12B", "emt", 103, (1, 2)),
...     bb.RiserPathway("SLV-23B", "emt", 103, (2, 3)),
... ]
>>> for cable in diverse.cables:
...     cable.path = "A"
>>> diverse.cables += [
...     bb.BackboneCable(
...         "BB-2B",
...         "1MC",
...         "1TR2",
...         "smf-os2",
...         12,
...         22,
...         ("SLV-12B",),
...         od_mm=7.0,
...         path="B",
...     ),
...     bb.BackboneCable(
...         "BB-3B",
...         "1MC",
...         "1TR3",
...         "smf-os2",
...         12,
...         27,
...         ("SLV-12B", "SLV-23B"),
...         od_mm=7.0,
...         path="B",
...     ),
... ]
>>> bb.check(diverse).problems
()
```

## Chapter 14 {#sec-answers-14}

```pycon
>>> from ictdesign.network.rail import fabric_counts, superpod
>>> from ictdesign.planning import Requirement, compose
>>> from ictdesign.planning.graphs import power_graph, single_points_of_failure
>>> from ictdesign.spaces.capacity import report
```

1. The hall at class F1, and its single points of failure from the utility to the hall:

```pycon
>>> f1 = compose(
...     Requirement(
...         "Building 3 GPU cluster",
...         system="dgx-b200",
...         sus=4,
...         availability="F1",
...     )
... )
>>> single_points_of_failure(power_graph(f1), ["utility"], ["space:DH-1"])
['ats:A', 'dist:A', 'swgr', 'transformer', 'utility']
```

2. The most scalable units the utility's 2000 kW holds, at a PUE of 1.3:

```pycon
>>> def fits(sus):
...     need = Requirement(
...         "Building 3 GPU cluster",
...         system="dgx-b200",
...         sus=sus,
...         availability="F3",
...         utility_kw=2000,
...     )
...     return report(compose(need)).passes
>>> max(n for n in range(1, 5) if fits(n))
3
```

3. The fabric's strands for eight scalable units:

```pycon
>>> fabric_counts(superpod("dgx-b200", sus=8)).strands
49104
```

4. The same hall with DGX GB200 systems:

```pycon
>>> gb200 = report(
...     compose(
...         Requirement(
...             "Building 3 GPU cluster",
...             system="dgx-gb200",
...             sus=4,
...             availability="F3",
...         )
...     )
... )
>>> gb200.racks, round(gb200.it_kw), round(gb200.facility_kw)
(65, 4360, 5668)
```

## Chapter 15 {#sec-answers-15}

```pycon
>>> from ictdesign.cabling.cables import CableLine
>>> from ictdesign.pathways.pull import Run, Section, pull
>>> f1 = CableLine.of("fiber-osp", 1)
```

1. The 1350 m route with fewer bends, its straight lengths shared equally between them:

```pycon
>>> def route(bends):
...     straight = 1350 / (bends + 1)
...     return Run(
...         (Section.straight(straight),)
...         + (Section.bend(90, 0.9), Section.straight(straight)) * bends
...     )
>>> def passes(bends):
...     return pull("F1, one pull", [f1], 102.26, route(bends)).passes
>>> [n for n in range(9) if passes(n)]
[0, 1, 2, 3, 4, 5]
```

2. Two F1 cables pulled together through the first section:

```pycon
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
>>> two = pull("2 × F1, building 1 to HH-1", [f1, f1], 102.26, first)
>>> round(two.tension_n, 1), two.passes_all
(213.5, True)
```

3. Room 1MC 10 m from the west wall: the cable runs 10 m inside unlisted, within the 15 m
   allowed:

```pycon
>>> from ictdesign.spaces.entrance import EntranceCable, EntranceConduit, check
>>> from ictdesign.spaces.floor import Floor, Layout, Space, rect
>>> mc = Space("equipment-room", "1MC", rect(10000, 0, 3000, 2400))
>>> near = Layout(
...     Floor("Level 1", rect(0, 0, 40000, 24000), code="1"), spaces=[mc]
... )
>>> near.entrance += [
...     EntranceConduit("EC-1", ((0, 1200), (10000, 1200))),
...     EntranceConduit("EC-2", ((0, 1600), (10000, 1600)), spare=True),
...     EntranceCable("F1", "", "fiber", "EC-1", od_mm=10.5),
... ]
>>> check(near)
[]
```

4. From HH-1 to HH-2, 300 m with one 45° bend, the library picks the easier direction:

```pycon
>>> hh = Run(
...     (Section.straight(150), Section.bend(45, 0.9), Section.straight(150))
... )
>>> r = pull("F1, HH-1 to HH-2", [f1], 102.26, hh)
>>> round(r.tension_n), r.direction
(87, 'feed at A, pull out at B')
```

## Chapter 16 {#sec-answers-16}

The answers build the chapter's floor with the number of rows of rooms as an argument:

```pycon
>>> from ictdesign.cabling.horizontal import Jack, Outlet
>>> from ictdesign.network.pon import plan_area, pol
>>> def hall_floor(rows=2):
...     tr = Space("telecommunications-room", "4TR2", rect(0, 0, 3000, 3400))
...     floor = Layout(
...         Floor(
...             "Residence hall 4, level 2",
...             rect(0, 0, 45000, 15000 + 9000 * (rows - 2)),
...             code="2",
...         ),
...         spaces=[tr],
...     )
...     for i in range(12 * rows):
...         row, col = divmod(i, 12)
...         x, y = 3000 + 3500 * col, 9000 * row
...         floor.spaces.append(
...             Space(
...                 "work-area", f"Room 2{i + 1:02d}", rect(x, y, 3500, 6000)
...             )
...         )
...         floor.outlets.append(
...             Outlet(f"2-{i + 1:02d}", x + 1750, y + 100, served_from="4TR2")
...         )
...     for k in range(6):
...         floor.outlets.append(
...             Outlet(
...                 f"2-AP{k + 1}",
...                 6500 + 7000 * k,
...                 7500,
...                 faceplate="2-port-ceiling",
...                 jacks=(Jack(),),
...                 use="wireless",
...                 served_from="4TR2",
...             )
...         )
...     return floor
>>> level2 = hall_floor()
```

1. GPON class B+ allows less loss at the low end, so the floor needs no pad:

```pycon
>>> b_plus = pol.plan(level2, ont="desktop-4", pon_class="gpon-b-plus")
>>> b_plus.pads_db, b_plus.problems
((0.0,), ())
```

2. A third row of twelve rooms, 42 ONTs in all:

```pycon
>>> bigger = pol.plan(hall_floor(rows=3), ont="desktop-4")
>>> len(bigger.onts), bigger.olt_ports
(42, 2)
```

3. Enclosure ONTs, each serving a zone 20 m across:

```pycon
>>> zoned = pol.plan(level2, ont="enclosure-24", zone_mm=20000)
>>> len(zoned.onts), round(zoned.copper_m)
(4, 596)
```

4. The farthest the hall can be from the OLT and still be planned at 1:64:

```pycon
>>> def split_at(distance_m):
...     hall = plan_area(
...         "Residence hall 4",
...         120,
...         distance_m=distance_m,
...         pon_class="xgs-pon-n1",
...         unit="desks",
...     )
...     return hall.chosen.split if hall.chosen else None
>>> max(km for km in range(1, 40) if split_at(km * 1000) == 64)
5
```

## Chapter 17 {#sec-answers-17}

```pycon
>>> from ictdesign.network.wireless import das, erces
>>> from ictdesign.network.wireless.coverage import coverage
>>> from ictdesign.network.wireless.materials import Wall
>>> from ictdesign.network.wireless.placement import PlacedAntenna, Placement
>>> floor = ((0, 0), (40000, 0), (40000, 24000), (0, 24000))
>>> walls = [
...     Wall((x, 0), (x, 24000), loss_db=20)
...     for x in (8000, 16000, 24000, 32000)
... ]
>>> middle = Placement((PlacedAntenna("A1", 20000, 12000),))
```

1. The least BDA power, in whole dBm, at which one antenna covers 95 % of the floor with the
   fade margin, and how much more that is than the chapter's 24 dBm:

```pycon
>>> def share(bda_dbm):
...     one = das.parse(
...         f"BDA {bda_dbm}dBm/8 > coax:1/2:30 > ant:ceiling-omni:A1"
...     )
...     cover = coverage(one, middle, mhz=770, outline=floor, walls=walls)
...     return cover.share(-95.0, reliability=0.95)
>>> needed = next(p for p in range(24, 46) if share(p) >= 0.95)
>>> needed, needed - 24
(26, 2)
```

2. The two-antenna design behind 200 mm concrete walls, ITU-R P.2040's material. The library
   refuses: the Recommendation's concrete model starts at 1 GHz, and 770 MHz is below it,
   so the walls need a measured loss:

```pycon
>>> two = das.parse(
...     "BDA 24dBm/8 > coax:1/2:25 > split:2("
...     "coax:1/2:15 > ant:ceiling-omni:A1 | "
...     "coax:1/2:35 > ant:ceiling-omni:A2)"
... )
>>> halves = Placement(
...     (PlacedAntenna("A1", 30000, 12000), PlacedAntenna("A2", 10000, 12000))
... )
>>> concrete = [
...     Wall((x, 0), (x, 24000), material="concrete", thickness_m=0.2)
...     for x in (8000, 16000, 24000, 32000)
... ]
>>> try:
...     coverage(two, halves, mhz=770, outline=floor, walls=concrete)
... except ValueError as e:
...     print(fill(str(e), 75))
ITU-R P.2040 gives Concrete from 1 to 100 GHz, not at 770 MHz. Give the
wall a measured loss_db instead.
```

3. NFPA 1225 grades delivered audio quality rather than a signal level, so a prediction is
   graded against the level the authority having jurisdiction accepts, here −95 dBm:

```pycon
>>> predicted = coverage(two, halves, mhz=770, outline=floor, walls=walls)
>>> nfpa = erces.profile("nfpa-1225-2022")
>>> nfpa_grid = erces.acceptance_grid(floor, nfpa)
>>> graded = erces.grade(nfpa_grid, predicted, nfpa, threshold_dbm=-95.0)
>>> len(nfpa_grid.areas), graded.passed, graded.basis
(20, True, 'predicted')
```

4. A 10 dB tap in place of the splitter spreads the antennas far apart; `balance()` chooses a
   6 dB tap instead:

```pycon
>>> tapped = das.parse(
...     "BDA 24dBm/8 > coax:1/2:25 > tap:10("
...     "coax:1/2:15 > ant:ceiling-omni:A1 | "
...     "coax:1/2:35 > ant:ceiling-omni:A2)"
... )
>>> das.downlink(tapped, mhz=770).spread_db
8.3
>>> balanced = das.balance(tapped, mhz=770)
>>> balanced.changed, balanced.spread_db
({'2': 6}, 3.5)
```

## Chapter 18 {#sec-answers-18}

```pycon
>>> from ictdesign.av import acoustics
>>> from ictdesign.av.display import Display, Image
>>> from ictdesign.av.display import check as check_display
>>> from ictdesign.av.rooms import Opening, Room
>>> from ictdesign.av.seating import arrange
>>> from ictdesign.av.seating import check as check_seats
>>> door = Opening(
...     3,
...     915,
...     2135,
...     offset_mm=300,
...     name="Door",
...     tag="2-210",
...     hinge="start",
...     swing="out",
... )
>>> finishes = {
...     "floor": "Carpet on concrete",
...     "ceiling": "Acoustic ceiling tile (NRC 0.70)",
...     "walls": "Gypsum board on studs",
...     "wall 1": "Glass, window",
...     "Door": "Wood door, solid core",
... }
>>> def conference(width_mm, depth_mm, seats=8, finishes=finishes):
...     return Room(
...         "Conference 2-210",
...         rect(4000, 4000, width_mm, depth_mm),
...         type="conference",
...         seats=seats,
...         openings=(door,),
...         number="2-210",
...         finishes=finishes,
...     )
```

1. The smallest room, in steps of half a meter, that seats ten at a U-shaped table:

```pycon
>>> def seats_ten(width_mm, depth_mm):
...     room = conference(width_mm, depth_mm, seats=10)
...     return not check_seats(arrange(room, "u-shape", seats=10))
>>> sizes = [
...     (w, d)
...     for w in range(6000, 10001, 500)
...     for d in range(5000, 9001, 500)
...     if w >= d
... ]
>>> min((w * d, w, d) for w, d in sizes if seats_ten(w, d))[1:]
(6500, 6500)
```

2. With text 4 % of the image's height, the smallest standard panel that passes, in the
   chapter's 7 by 6 m room:

```pycon
>>> room = conference(7000, 6000)
>>> seats = arrange(room, "u-shape", seats=8)
>>> def passes(diagonal_in):
...     tv = Display(
...         "D1",
...         Image.from_diagonal(diagonal_in=diagonal_in),
...         element_height_pct=4,
...     )
...     return not check_display(seats, tv)
>>> next(d for d in (43, 50, 55, 65, 75, 86, 98) if passes(d))
55
```

3. The glass wall replaced by gypsum board:

```pycon
>>> solid = conference(
...     7000, 6000, finishes={**finishes, "wall 1": "Gypsum board on studs"}
... )
>>> (
...     round(acoustics.mid_rt60_s(solid, people=8), 2),
...     acoustics.check(solid, people=8),
... )
(0.4, [])
```

4. A ceiling microphone array into a DSP, and a USB video bar to the room's computer. The
   check finds the video bar's 6 m USB 3 cable too long:

```pycon
>>> from ictdesign.av.signal import Device, Link, Port, SignalGraph, check
>>> devices = (
...     Device("MIC-1", "microphone", (Port("OUT", "mic-audio", "out"),)),
...     Device(
...         "DSP-1",
...         "dsp",
...         (
...             Port("MIC IN 1", "mic-audio", "in"),
...             Port("USB", "usb", "io"),
...         ),
...     ),
...     Device("VB-1", "camera", (Port("USB", "usb", "io"),)),
...     Device(
...         "PC-1",
...         "source",
...         (
...             Port("USB 1", "usb", "io"),
...             Port("USB 2", "usb", "io"),
...         ),
...     ),
... )
>>> links = (
...     Link("MIC-1", "OUT", "DSP-1", "MIC IN 1", "mic-audio", 8),
...     Link("DSP-1", "USB", "PC-1", "USB 1", "usb-2", 3),
...     Link("VB-1", "USB", "PC-1", "USB 2", "usb-3", 6),
... )
>>> for problem in check(SignalGraph(devices, links)):
...     print(fill(problem.message, 75))
C-003 VB-1 USB to PC-1 USB 2: 6 m of USB 3 cable, passive, past the 3 m it
plans on. Use a longer-reach transport, or an extender.
```

## Chapter 19 {#sec-answers-19}

```pycon
>>> from ictdesign.security.access import Door
>>> from ictdesign.security.doors import Hardware, HardwareSet
>>> from ictdesign.security.doors import Opening as DoorOpening
>>> from ictdesign.security.egress import Use
>>> from ictdesign.security.egress import check as check_egress
>>> from ictdesign.security.lock_power import Circuit, Supply, door_loads
>>> from ictdesign.security.lock_power import check as check_power
>>> opening = DoorOpening(
...     "2-210", width_mm=915, height_mm=2134, hardware_set="12"
... )
>>> secured = HardwareSet(
...     "12",
...     (
...         Hardware("hinge", quantity=3),
...         Hardware("power-transfer"),
...         Hardware(
...             "electrified-lock", function="electrified", fail="secure"
...         ),
...         Hardware("door-position-switch"),
...         Hardware("request-to-exit"),
...         Hardware("power-supply"),
...     ),
... )
```

1. The room holding 60 people:

```pycon
>>> for problem in check_egress(opening, secured, Use("A", occupant_load=60)):
...     print(problem.source)
...     print(fill(problem.message, 75))
IBC 2021 1010.2.9
Opening 2-210: a door with a latch serving Group A (60 people) takes panic
hardware (an exit device), or fire exit hardware on a fire door.
```

2. Four doors' loads on one output of LPS-2, at 35 m. No conductor is enough by itself:
   12 AWG holds the voltage at the doors, which 14 AWG and smaller don't, but four locks
   moving at once draw more than the supply and its output are rated for:

```pycon
>>> loads = door_loads(Door(opening, secured), voltage_v=24)
>>> supply = Supply(
...     "LPS-2", voltage_v=24, rated_a=4, outputs=2, output_a=2.0, battery_ah=7
... )
>>> four = [Circuit(1, "12 AWG Cu", 35, loads * 4)]
>>> for problem in check_power(supply, four, standby="III"):
...     print(fill(problem.message, 75))
LPS-2: every lock moving at once draws 4.42 A; it is rated 4 A. Stagger the
relock or add a supply.
LPS-2 output 1: its locks moving at once draw 4.42 A, past its 2 A fuse.
```

3. The widest lens, in whole degrees, that still identifies at 8 m:

```pycon
>>> from ictdesign.security import video
>>> def identify_m(hfov_deg):
...     camera = video.Camera("CAM-2", h_px=2560, v_px=1440, hfov_deg=hfov_deg)
...     return video.dori(camera)["identify"]
>>> max(h for h in range(20, 91) if identify_m(h) >= 8)
65
```

4. The cameras recording a quarter of the time:

```pycon
>>> from ictdesign.security.recording import Stream, total_tb
>>> motion = [
...     Stream(f"CAM-{n}", mbps=4.0, retention_days=30, duty=0.25)
...     for n in range(1, 9)
... ]
>>> round(total_tb(motion), 2)
2.59
```

## Chapter 20 {#sec-answers-20}

The chapter's exercises are programs to write; one way to answer the first is to try every
long-reach preset on a link and sort them by the result. For a 600 m link to building 3:

```pycon
>>> import io
>>> from ictdesign import api
>>> b1_b3 = "\n".join(
...     [
...         "lc-lc-duplex-os2-3m",
...         "lc-adapter",
...         "2LCU-2LCU-OS2-600M-B",
...         "lc-adapter",
...         "lc-lc-duplex-os2-3m",
...     ]
... )
>>> for preset in ("1000base-lx", "10gbase-lr", "10gbase-er", "10gbase-zr"):
...     result = api.channel(b1_b3, preset=preset)
...     print(preset, "pass" if result["ok"] else "fail")
1000base-lx pass
10gbase-lr pass
10gbase-er fail
10gbase-zr fail
```

## Chapter 21 {#sec-answers-21}

The answers start from the design the agent left in room 1TR3, read back from its text. A
cross-connect's text names no spaces, so the design read from it has none, and its revision
starts again at 0, which the document leaves out:

```pycon
>>> text = """\
... cross-connect Building 1, room 1TR3
... rack AA01, generic-wall-cabinet-12u
... U12 AA01-12, fiber-enclosure-1u
... U10 AA01-10, fiber-enclosure-1u
... """
>>> text += "".join(
...     f"AA01-10 {n}-{n + 1} to AA01-12 {n}-{n + 1}, lc-lc-duplex-os2-3m\n"
...     for n in (1, 3, 5, 7)
... )
>>> agent = api.design_from_text(text)
>>> (
...     agent["ok"],
...     agent["design"].get("revision", 0),
...     "spaces" in agent["design"],
... )
(True, 0, False)
```

1. A second cabinet with one enclosure, after adding the room the text left out:

```pycon
>>> more = api.design_edit(
...     agent["design"],
...     [
...         {"op": "add-space", "name": "1TR3"},
...         {
...             "op": "add-rack",
...             "name": "AA02",
...             "space": "1TR3",
...             "rack_type": "generic-wall-cabinet-12u",
...         },
...         {
...             "op": "place",
...             "rack": "AA02",
...             "name": "AA02-12",
...             "device_type": "fiber-enclosure-1u",
...             "position": 12,
...         },
...     ],
... )
>>> more["ok"], api.design_check(more["design"])["problems"]
(True, [])
```

2. A `place` that names a rack that isn't there: nothing applies, and the design keeps its
   revision:

```pycon
>>> cords = [
...     {
...         "op": "connect",
...         "line": "AA01-10 9-10 to AA01-12 9-10, lc-lc-duplex-os2-3m",
...     },
...     {
...         "op": "place",
...         "rack": "AA09",
...         "name": "AA09-12",
...         "device_type": "fiber-enclosure-1u",
...         "position": 12,
...     },
... ]
>>> r = api.design_edit(agent["design"], cords)
>>> r["applied"], r["design"].get("revision", 0)
(0, 0)
>>> [(p["path"], p["message"]) for p in r["problems"]]
[('edits[1]', 'No rack “AA09”; the racks are AA01.')]
```

## Chapter 22 {#sec-answers-22}

The answers rebuild the chapter's room:

```pycon
>>> from ictdesign import design
>>> from ictdesign.spaces.floor import Pathway
>>> from ictdesign.spaces.netbox import from_netbox, to_netbox
>>> room = design.cross_connect(design.from_text(text))
>>> outline = rect(0, 0, 3000, 3400)
>>> def tr_room(*runways):
...     tr = Layout(
...         Floor("Room 1TR3", outline, code="1", ceiling_mm=3000),
...         [Space("telecommunications-room", "1TR3", outline)],
...     )
...     tr.row(room.racks, (1200, 0), facing="south")
...     tr.pathways += [
...         Pathway(
...             name,
...             points,
...             width_mm=300,
...             elevation_mm=2400,
...             product="generic:runway-12",
...         )
...         for name, points in runways
...     ]
...     return tr
>>> runway = ("Runway", ((300, 300), (2700, 300)))
>>> tr = tr_room(runway)
```

1. The cabinet 600 mm east in the NetBox data, read back; the room still checks clean:

```pycon
>>> data = to_netbox(tr, "building-1")
>>> data["racks"][0]["custom_fields"]["plan_x_mm"] += 600
>>> moved = from_netbox(data, tr.floor)
>>> moved.racks[0].x_mm
1800.0
>>> for problem in moved.check():
...     print(problem.message)
```

2. A second runway crossing the first, and the IFC classes the model gains:

```pycon
>>> from collections import Counter
>>> from ictdesign.ifc.model import ifc_model
>>> def classes(layout):
...     model = ifc_model(layout, room.plant)
...     return Counter(e.ifc_class for e in model.elements)
>>> cross = ("Cross runway", ((1500, 100), (1500, 3000)))
>>> sorted((classes(tr_room(runway, cross)) - classes(tr)).items())
[('IfcCableCarrierFitting', 1),
 ('IfcCableCarrierSegment', 3),
 ('IfcDiscreteAccessory', 4),
 ('IfcElementAssembly', 3),
 ('IfcMember', 9)]
```

3. A cord moved to other ports is a new cable, with a new name and GlobalId; every other
   element keeps its GlobalId, because each is made from the element's key:

```pycon
>>> def ids(xc):
...     model = ifc_model(tr, xc.plant)
...     return {e.name: e.global_id for e in model.elements}
>>> before = ids(room)
>>> changed = text.replace(
...     "AA01-10 7-8 to AA01-12 7-8", "AA01-10 9-10 to AA01-12 9-10"
... )
>>> after = ids(design.cross_connect(design.from_text(changed)))
>>> sorted(set(before) ^ set(after))
['AA01-10 front 7 to AA01-12 front 7', 'AA01-10 front 9 to AA01-12 front 9']
>>> sum(before[k] != after[k] for k in set(before) & set(after))
0
```
