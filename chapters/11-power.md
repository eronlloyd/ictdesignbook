# Power for ICT {#sec-power}

Every piece of network equipment ends at a plug, and every plug is the end of a circuit
someone else designs. The ICT designer still has to say what each rack draws, how it's fed,
how long it runs when the utility fails, and how much heat it leaves in the room. Those
numbers decide the electrical design, so they have to be right before it starts.

This chapter powers the cabinets of room 1TR2 from chapter [@sec-spaces]: their draw, their
A and B circuits, a UPS with its battery, and the −48 V plant that will feed the campus's
optical line terminals.

## The problem {#sec-power-problem}

Cabinet AA01 holds two 48-port PoE switches and a fiber enclosure. It's fed from two
20 A, 208 V circuits, one from panel PP-2A and one from PP-2B, so either can carry it alone.
A small UPS in the cabinet must hold it for 15 minutes. And building 1's main room needs a
−48 V DC plant for two OLTs. What does it all draw, and does each circuit, UPS and feed
pass?

## What a rack draws {#sec-power-draw}

A device type in the library carries its planned draw and its maximum. A rack's check adds
them up:

```pycon
>>> from ictdesign.spaces.racks import Device, Rack, device_type, rack_type
>>> from ictdesign.spaces.racks import check as check_rack
>>> aa01 = Rack(rack_type("generic-cabinet-42u-600x1070"), name="AA01")
>>> aa01.devices += [
...     Device(device_type("switch-48-poe-1u"), u, name=name)
...     for name, u in (("SW-1", 40), ("SW-2", 38))
... ]
>>> aa01.devices.append(
...     Device(device_type("fiber-enclosure-1u"), 42, name="AA01-42")
... )
>>> report = check_rack(aa01)
>>> report.allocated_w, report.maximum_w
(1400.0, 2200.0)
```

The switches are planned to draw 1400 W together, and can draw 2200 W at most, with every
PoE port at full power. Which one a circuit is sized for is a design decision. Here it's
the maximum, because the PoE budget in chapter [@sec-copper] can grow.

## A and B feeds {#sec-power-feeds}

A [`Feed`]{.index} is a circuit at a panel, shaped as NetBox keeps a power feed. It may carry
80 % of its rating, as the NEC's rule for continuous loads has it:

```pycon
>>> from ictdesign.power.circuits import Feed, rack_feeds
>>> a = Feed(
...     "PP-2A-1",
...     voltage_v=208,
...     amperage_a=20,
...     power_panel="PP-2A",
...     kind="redundant",
... )
>>> b = Feed(
...     "PP-2B-1",
...     voltage_v=208,
...     amperage_a=20,
...     power_panel="PP-2B",
...     kind="redundant",
... )
>>> a.available_w
3328
>>> [(f.feed.name, f.load_w) for f in rack_feeds(aa01, [a, b])]
[('PP-2A-1', 1400.0), ('PP-2B-1', 1400.0)]
```

With redundant feeds, each must carry the whole rack when the other fails, so each carries
the full 1400 W. Either feed has 3328 W available, more than the cabinet's maximum.

## The circuit's run {#sec-power-circuit}

Panel PP-2A is at the far end of the floor, 75 m of conductor away. A
[`Circuit`]{.index} adds the conductor and its length, and its check finds what fails:

```pycon
>>> from ictdesign.power.circuits import Circuit, Load
>>> from ictdesign.power.conductors import conductor
>>> run = Circuit(a, conductor("12 AWG Cu"), 75, loads=[Load("AA01", 2200)])
>>> result = run.check()
>>> result.current_a, result.drop_pct
(10.58, 3.97)
>>> for problem in result.failures:
...     print(problem)
PP-2A-1 drops 4 % over 75 m of 12 AWG Cu; NEC 210.19 advises at most 3 %.
```

The current is well within the breaker, but over 75 m the conductor drops almost 4 % of the
voltage. A larger conductor drops less:

```pycon
>>> run = Circuit(a, conductor("10 AWG Cu"), 75, loads=[Load("AA01", 2200)])
>>> run.check().drop_pct, run.check().passes
(2.5, True)
```

10 AWG passes. The check also holds the conductor's ampacity to its breaker and its load,
and a breaker rating to the standard ones of the NEC edition in use.

## A UPS and its battery {#sec-power-ups}

A [UPS]{.index} carries the load from its battery when the utility fails. Its runtime comes
from the battery maker's discharge table: the watts each cell gives for a time. The library
has no maker's data, so the table below has example numbers only. In a real design, it
comes from the battery's data sheet:

```pycon
>>> from ictdesign.power.batteries import Battery, DischargeTable
>>> table = DischargeTable(
...     minutes=(5, 10, 15, 30, 60),
...     watts_per_cell=(420, 290, 225, 140, 80),
...     end_v_per_cell=1.75,
... )
>>> from ictdesign.power.ups import Ups, check as check_ups
>>> ups = Ups(
...     "UPS-AA01",
...     module_kw=3,
...     module_kva=3,
...     mode="line-interactive",
...     battery=Battery("BAT-AA01", cells=12, table=table),
...     efficiency=((0.5, 0.94), (1.0, 0.95)),
... )
>>> held = check_ups(ups, [aa01], runtime_target_min=15)
>>> held.load_w, held.utilization_pct, held.passes
(1400.0, 46.7, True)
>>> round(held.runtime_min, 1), round(held.runtime_aged_min, 1)
(34.8, 25.8)
```

`check()` takes the rack itself and reads its draw. The battery holds the cabinet for
34.8 minutes new and 25.8 minutes at the end of its life, when it has lost a fifth of its
capacity: both over the 15 minute target.

## Heat {#sec-power-heat}

Every watt the equipment draws becomes heat in the room, and the UPS adds its own losses.
The result gives both:

```pycon
>>> held.input_w, held.heat_btu_per_h
(1489.36, 304.9)
```

The UPS draws 1489 W from its circuit to deliver 1400 W, and the difference, 305 BTU an
hour, is the UPS's own heat. The cooling design for room 1TR2 takes all of it: the
equipment's 1400 W and the UPS's losses.

## A −48 V plant {#sec-power-dc}

Telecom equipment, such as the OLTs in chapter 16, often runs on −48 V DC from a
[DC plant]{.index}: rectifiers that charge a battery string and feed the load through fuses.
A `Plant` knows its highest and lowest voltage:

```pycon
>>> from ictdesign.power import dc
>>> plant = dc.Plant("PL-1", rectifiers=3, rectifier_a=50)
>>> plant.max_v, plant.min_v, plant.capacity_a
(54.0, 42.0, 100)
```

Three 50 A rectifiers with one spare give 100 A. The lowest voltage, 42 V, is the battery at
the end of its discharge, and the equipment at the end of each feed must still get at
least 40.5 V. `feed()` checks it, worst case:

```pycon
>>> olt = [Load("OLT-1", 900)]
>>> near = dc.feed(plant, "F-1", 30, conductor("6 AWG Cu"), 15, olt)
>>> near.current_a, near.end_v, near.passes
(21.43, 41.15, True)
>>> thin = dc.feed(plant, "F-1", 30, conductor("10 AWG Cu"), 15, olt)
>>> thin.failures
('OLT-1 gets 39.9 V at the far end; it needs at least 40.5 V.',)
```

At −48 V, a volt is a lot. A conductor that would be fine on a 208 V circuit leaves the OLT
under its lowest voltage. Figure [@fig-dc-plant] draws the plant as a single line.

```pycon
>>> from ictdesign.schematic import BDFB, Box, Breaker, Fuse, Rectifier
>>> from ictdesign.schematic import Schematic
>>> sld = Schematic("-48 V plant PL-1")
>>> sld += Breaker().down().label("PP-1 30 A")
>>> sld += Rectifier(
...     count=3, amps_a=50, redundancy="N+1", volts="-48 V", label="PL-1"
... ).down()
>>> sld += (bay := BDFB("BDFB-1", taps=2, volts="-48 V", bus_a=100)).down()
>>> for tap, name in (("tap1", "OLT-1"), ("tap2", "OLT-2")):
...     sld += Fuse().down().at(bay.anchors[tap]).length(12).label("30 A")
...     sld += Box(name)
>>> plant_drawing = sld.drawing()
```

<!-- output: plant_drawing as dc-plant.svg at 1:1 -->
![The −48 V plant: an AC breaker, three rectifiers, the battery distribution fuse bay, and a
30 A fuse to each OLT.](figures/11-power/dc-plant.svg){#fig-dc-plant}

## Summary {#sec-power-summary}

- A rack's check adds up its devices' planned and maximum draw.
- A `Feed` is a circuit at a panel, as NetBox keeps it. Redundant A and B feeds each carry
  the whole rack.
- A `Circuit`'s check finds voltage drop, ampacity and rating problems.
- A UPS's check gives its load, runtime new and aged, input power and heat.
- A DC plant's `feed()` checks that the far end stays inside the voltage window.

## Exercises {#sec-power-exercises}

1. How far can panel PP-2A be from AA01 on 12 AWG before the drop passes 3 %?
2. Add a third switch to AA01. Does the UPS still hold it for 15 minutes at the end of its
   life?
3. How many battery cells does the UPS need to hold AA01 at its maximum draw for 15 minutes?
4. What's the smallest conductor that feeds OLT-1 from 30 m away?
