# Project: a secured door and its cameras {#sec-secured-door}

A secured door is a small system of its own: a lock that the access control system can
release, a reader outside, a switch that knows whether the door is shut, a way out from
inside that never depends on the electronics, power for all of it, and the cables that join
it to a panel. And the building code has the last word on any door people must be able to
leave through.

This project secures the door of conference room 2-210 from chapter [@sec-meeting-room],
and puts a camera on the corridor outside it.

## The problem {#sec-secured-door-problem}

The owner wants room 2-210 locked outside meeting hours, opened by a card reader. The door is
915 mm by 2134 mm, on the corridor of floor 2, and the access control panel and its lock
power supply are in room 1TR2, 35 m of cable away. A camera on the corridor must recognize
anyone who comes to the door. Is the hardware set legal, does the lock get enough voltage,
and how far does the camera serve?

## The door's hardware {#sec-secured-door-hardware}

A door's hardware is a [hardware set]{.index}, as a door schedule lists it: hinges, the
power transfer that carries power into the door, an electrified lock, a door position switch
(DPS), a request-to-exit sensor (REX), and a power supply. An [`Opening`]{.index} is the door
itself:

```pycon
>>> from textwrap import fill
>>> from ictdesign.security.doors import Hardware, HardwareSet, Opening
>>> door = Opening("2-210", width_mm=915, height_mm=2134, hardware_set="12")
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

The lock is fail-secure: it stays locked from outside when the power fails. From inside, its
lever always opens it mechanically, so no one is ever locked in.

## Egress {#sec-secured-door-egress}

The [egress]{.index} rules need to know how the room is used: its occupancy group and its
occupant load, which chapter [@sec-meeting-room] found to be 31:

```pycon
>>> from ictdesign.security.egress import Use
>>> from ictdesign.security.egress import check as check_egress
>>> meeting = Use(occupancy="A", occupant_load=31)
>>> check_egress(door, secured, meeting)
[]
```

The set passes. The installer offers a cheaper option, a magnetic lock released by a motion
sensor:

```pycon
>>> maglock = HardwareSet(
...     "12M",
...     (
...         Hardware("hinge", quantity=3),
...         Hardware("electromagnetic-lock", fail="safe"),
...         Hardware("request-to-exit"),
...         Hardware("power-supply"),
...     ),
... )
>>> for problem in check_egress(door, maglock, meeting):
...     print(problem.source)
...     print(fill(problem.message, 75))
IBC 2021 1010.2.11
Opening 2-210: a sensor-released magnetic lock also needs a manual release
(push to exit) on the egress side.
IBC 2021 1010.2.11
Opening 2-210: a sensor-released lock must release on fire alarm or
sprinkler activation.
```

Each problem cites the clause it comes from. A magnetic lock can be made legal, with a push
button and a fire alarm release, but that's more hardware than it saves. The electrified
lock stays.

## Lock power {#sec-secured-door-power}

An access controlled door is an [`access.Door`]{.index}: the opening, its hardware set, and
a reader. `door_loads()` gives what each powered device draws at the lock voltage:

```pycon
>>> from ictdesign.security.access import Door
>>> from ictdesign.security.lock_power import (
...     Circuit,
...     Supply,
...     door_loads,
... )
>>> from ictdesign.security.lock_power import check as check_power
>>> controlled = Door(door, secured)
>>> loads = door_loads(controlled, voltage_v=24)
>>> [(load.category, load.current_a) for load in loads if load.current_a]
[('electrified-lock', 0.25), ('request-to-exit', 0.03), ('reader', 0.075)]
```

The lock power supply in 1TR2 is 24 V with a 7 Ah battery. Its check holds the voltage at the
door to 85 % of nominal, both while the lock moves and at the end of the battery's standby
time, here UL 294 level III:

```pycon
>>> supply = Supply(
...     "LPS-2", voltage_v=24, rated_a=4, outputs=2, output_a=2.0, battery_ah=7
... )
>>> check_power(supply, [Circuit(1, "18 AWG Cu", 35, loads)], standby="III")
[]
>>> far = check_power(
...     supply, [Circuit(1, "18 AWG Cu", 60, loads)], standby="III"
... )
>>> print(fill(far[0].message, 72))
LPS-2 output 1: the far end of 60 m of 18 AWG Cu gets 20.11 V on the
battery at the end of standby; electrified locks need at least 20.4 V
(85 % of 24 V).
```

At 35 m the lock gets enough. The second check shows why distance matters: a door 60 m away
would get too little on a tired battery, and would need 16 AWG.

## Cables and the wiring detail {#sec-secured-door-wiring}

Each device on the door takes its own conductors. `wiring.cables()` lists the cables from the
panel, and `wiring_detail()` draws the door in elevation with each device and its home run,
in figure [@fig-door-wiring]:

```pycon
>>> from ictdesign.security import wiring
>>> runs = wiring.cables(controlled, length_m=35)
>>> [(cable.tag, cable.groups[0].name) for cable in runs][:2]
[('2-210-1', 'Lock power'), ('2-210-2', 'Reader, OSDP')]
>>> len(runs)
4
>>> detail = wiring.wiring_detail(controlled)
```

<!-- output: detail as door-wiring.svg at fit -->
![Door 2-210 from the corridor: the reader, lock, power transfer, door position switch and
request-to-exit sensor, each wired to the junction box above the door and on to the panel and
lock power supply.](figures/19-secured-door/door-wiring.svg){#fig-door-wiring}

## A camera on the corridor {#sec-secured-door-camera}

A camera's [pixel density]{.index} on a target falls with distance, so each observation task
has a farthest distance. The DORI tasks are detect, observe, recognize and identify:

```pycon
>>> from ictdesign.security import video
>>> camera = video.Camera("CAM-2", h_px=2560, v_px=1440, hfov_deg=90)
>>> {task: round(m, 1) for task, m in video.dori(camera).items()}
{'detect': 51.2, 'observe': 20.5, 'recognize': 10.2, 'identify': 5.1}
```

Mounted 3 m up and tilted 20° down, the camera sees a standing person's face well enough to
recognize them over a stretch of the floor:

```pycon
>>> mount = video.Mount(height_m=3.0, tilt_deg=20)
>>> [round(m, 2) for m in video.task_range(camera, mount, "recognize")]
[1.03, 10.14]
```

From 1 m to 10 m in front of it. The camera goes 6 m down the corridor from door 2-210,
facing it, so the door is near the middle of that stretch.

## Recording {#sec-secured-door-recording}

Each camera's stream fills disk over the days it's kept. Floor 2 has eight cameras, each
recording 4 Mbit/s continuously for 30 days:

```pycon
>>> from ictdesign.security.recording import Stream, total_mbps, total_tb
>>> streams = [
...     Stream(f"CAM-{n}", mbps=4.0, retention_days=30) for n in range(1, 9)
... ]
>>> round(total_tb(streams), 2), total_mbps(streams)
(10.37, 32.0)
```

Over 10 TB of storage, and 32 Mbit/s on the recorder's uplink: numbers the network design
of chapter [@sec-backbone] and the recorder's specification both need.

## Summary {#sec-secured-door-summary}

- A door's `HardwareSet` lists its hardware as a door schedule does, and `egress.check()`
  holds it to the building code, citing each clause.
- `door_loads()` gives what each device draws, and `lock_power.check()` tests the supply,
  the voltage at the door and the battery's standby.
- `wiring.cables()` lists each door's cables, and `wiring_detail()` draws them.
- `video.dori()` and `task_range()` say how far a camera serves each task, and `recording`
  sizes the storage and bandwidth.

## Exercises {#sec-secured-door-exercises}

1. Make room 2-210 hold 60 people. What does the egress check ask for?
2. Put four doors on one supply output. What size conductor do they need at 35 m?
3. Which lens gives the corridor camera an identify range of 8 m?
4. Record the cameras on motion only, a quarter of the time. How much storage is left?
