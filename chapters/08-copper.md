# Copper and PoE {#sec-copper}

Fiber carries the campus between buildings. Inside each building, most of the cabling is
still copper: twisted-pair cable from the telecom room to each outlet, carrying Ethernet
and, more and more, the power for the device at the far end. An access point, a camera or
a door controller often has no other power than its network cable.

This chapter designs the copper side of building 1. You'll build a twisted-pair channel to
an office, see how its pairs are wired, power devices over it, size a switch's PoE budget,
and check that a bundle of powered cables doesn't run too hot.

## The problem {#sec-copper-problem}

Office 1-104 in building 1 has a data outlet 85 m of cable from the main cross-connect,
1MC, and an access point in its ceiling at the same distance. Switch SW-1 in cabinet AA01
will power five access points and four cameras. Its supply gives 370 W to PoE. Will that
be enough, and will 48 powered cables in one tray stay cool?

## A copper channel {#sec-copper-channel}

A copper channel is written like the fiber channel of chapter [@sec-data]: the switch, a
patch cord, the jack in the patch panel, the horizontal cable, the outlet's jack, and a cord
to the desk:

```pycon
>>> from ictdesign.cabling.chain import parse
>>> office = parse(
...     """
... channel Office 1-104
... equipment SW-1, RJ45
... cat6a-8p8c-3m
... part cat6a-jack, panel 1MC.AA01-6
... bulk Horizontal, Cat6A, 85 m
... part cat6a-jack, label 1-104-01
... RJ45 → RJ45, Cat6A, 2 m, color Blue
... equipment PC, RJ45
... """
... )
>>> office.length_m, office.problems()
(90.06, [])
```

At 90 m it's within the 100 m a [Category 6A]{.index} channel may be. Its
[insertion loss]{.index} grows with frequency. `loss()` with `mhz` gives it row by row, at
500 MHz, the top of Category 6A's range:

```pycon
>>> for row in office.loss(mhz=500):
...     print(f"{row.what}: {row.db:.2f} dB")
Cords, Category 6A, 5 m: 2.72 dB
Cable, Category 6A, 85 m: 38.47 dB
Connections, 2 × 0.45 dB: 0.89 dB
```

Cords lose more per meter than installed cable, which is why the standard limits their
total length as well as the channel's.

## Pins and pairs {#sec-copper-pins}

A twisted-pair cable has four pairs, eight conductors, landed on the eight pins of a jack.
Two wiring schemes are in use, [T568A]{.index} and [T568B]{.index}. They differ only in
which pairs go to pins 1, 2, 3 and 6:

```pycon
>>> from ictdesign.copper import pinouts
>>> [(p.pin, p.wire, p.pair) for p in pinouts.pinout("T568B")[:3]]
[(1, 'white-orange', 2), (2, 'orange', 2), (3, 'white-green', 3)]
>>> pinouts.crossover("T568A", "T568B")
(3, 6, 1, 4, 5, 2, 7, 8)
```

`crossover` says where each pin of one scheme goes in the other. A cable with T568A at one
end and T568B at the other crosses pins 1 and 2 with 3 and 6. Pick one scheme for a whole
project, and write it in the specification. Figure [@fig-pinout] shows both.

```pycon
>>> schemes = pinouts.pinout_drawing()
```

<!-- output: schemes as pinout.svg at width -->
![T568A and T568B side by side: the plug's pins, the wire colors on each, and the
1000BASE-T signal on each pin.](figures/08-copper/pinout.svg){#fig-pinout}

## Power over Ethernet {#sec-copper-poe}

[Power over Ethernet]{.index} (PoE) sends DC power down the same pairs. The switch is the
power sourcing equipment, the PSE, and the access point is the powered device, the PD. IEEE
802.3 defines PSE types 1 to 4 and power classes 1 to 8. A class says how much the device
may draw:

```pycon
>>> from ictdesign.copper.poe import Port, power_class
>>> c6 = power_class(6)
>>> c6.pd_w, c6.pse_w, c6.four_pair
(51.0, 60.0, True)
```

A class 6 device may draw 51 W, and the switch sets aside 60 W for it, because the cable's
resistance turns some of the power into heat. `port()` works a port out over its real
cable:

```pycon
>>> from ictdesign.power.poe import port
>>> ap = Port("AP-1-104", pd_class=6, length_m=85, cord_m=5)
>>> r = port(ap, "Type 3")
>>> r.passes, r.pairs, r.channel_ohm
(True, 4, 3.79)
>>> r.pse_w, r.cable_loss_w
(55.7, 4.7)
```

Over this 90 m channel the switch sends 55.7 W, and 4.7 W of it warms the cable. A port
that can't work says why:

```pycon
>>> for problem in port(Port("CAM-1-01", pd_class=5), "Type 2").failures:
...     print(problem)
A Type 2 PSE assigns classes up to 4, not 5.
Class 5 needs four-pair power; a Type 2 PSE powers two pairs.
```

## The switch's budget {#sec-copper-budget}

A switch has a PoE budget: the most its power supply gives to all its ports together.
`budget()` adds the ports up by the power each class reserves. When the budget is short,
the switch denies the lowest-priority ports:

```pycon
>>> from ictdesign.copper.poe import Switch
>>> from ictdesign.power.poe import budget
>>> sw1 = Switch("SW-1", budget_w=370, pse="Type 3", base_w=60)
>>> aps = [Port(f"AP-{i}", pd_class=6, priority=1) for i in range(1, 6)]
>>> cams = [Port(f"CAM-{i}", pd_class=4) for i in range(1, 5)]
>>> by_class = budget(sw1, aps + cams)
>>> by_class.demand_w, by_class.headroom_w, by_class.denied
(420.0, -50.0, ('CAM-4', 'CAM-3'))
```

Five access points at 60 W and four cameras at 30 W reserve 420 W, 50 W more than the
switch has. The access points have priority, so two cameras would go dark.

## What if we budget by draw? {#sec-copper-what-if}

Many switches allocate by what each device actually draws over its cable, not by its
class. That's the `draw` method:

```pycon
>>> by_draw = budget(sw1, aps + cams, method="draw")
>>> by_draw.demand_w, by_draw.headroom_w, by_draw.denied
(394.43, -24.43, ('CAM-4',))
```

Even by draw, the switch is 24 W short and one camera is denied. The answer is a larger
supply or a second switch, and the numbers say which ports are at risk until then.

## Hot bundles {#sec-copper-bundles}

Every powered cable is a small heater. Bundle many together, and the ones in the middle
can't shed their heat. TIA TSB-184-A recommends that the center of a bundle rise no more
than 15 °C. `bundle()` works out the rise, and `max_bundle()` finds the most cables that
stay within it:

```pycon
>>> from ictdesign.power.poe import bundle, max_bundle
>>> r.current_per_pair_set_a
0.557
>>> tray = bundle(48, r.current_per_pair_set_a, awg=23)
>>> tray.rise_c, tray.conductor_c, tray.failures
(2.88, 32.9, ())
>>> max_bundle(0.96, awg=23), max_bundle(0.96, awg=23, installed_in="conduit")
(80, 48)
```

At the access points' 0.56 A a pair, 48 cables rise only 2.88 °C. At 0.96 A, the most a
Type 4 PSE sends, 80 cables may share a tray but only 48 a conduit, where the heat has
nowhere to go.

## Summary {#sec-copper-summary}

- A copper channel is listed port to port like a fiber one; its loss grows with frequency.
- T568A and T568B differ in which pairs land on pins 1, 2, 3 and 6; pick one per project.
- A PoE class sets what a device may draw; `port()` works out the power over its real
  cable.
- A switch's budget is checked by class or by draw, and the lowest-priority ports are
  denied first.
- Powered bundles heat up; `max_bundle()` keeps them within TSB-184-A's 15 °C rise.

## Exercises {#sec-copper-exercises}

1. Shorten office 1-104's horizontal cable to 40 m. How does the loss at 500 MHz change?
2. Which PSE budget, in whole watts, lets SW-1 power every port by class?
3. Make the access points class 8 on a Type 4 PSE. How much does the cable take?
4. Open-ended: list the devices on one floor you know. Which need PoE, and of what class?
