# Project: a meeting room with A/V {#sec-meeting-room}

A meeting room looks simple: a table, a screen, a way to plug in a laptop. But every part of
it has a rule. The room must hold the people it's booked for, the screen must be big enough
to read from the back seat, the room must not ring, the loudspeakers must reach every chair,
and the laptop's picture has to get to the screen over a cable that's long enough.

This project designs conference room 2-210, the room chapter [@sec-backbone] found without
outlets. Its secured door and cameras are the next chapter's.

## The problem {#sec-meeting-room-problem}

The architect drew room 2-210 as 6 m by 5 m, for eight people at a U-shaped table facing a
display on the north wall. The floor is carpeted, the walls are gypsum board, the north
wall is glass, and the ceiling is acoustic tile. How big must the display be, does the room
sound right, and how is the laptop connected?

## The room and its seats {#sec-meeting-room-seats}

An A/V [`Room`]{.index} is an outline, a room type, the seats it's designed for, its
openings, and the finish of each surface. `arrange()` lays out a seating layout in it,
facing the front wall:

```pycon
>>> from textwrap import fill
>>> from ictdesign.av.rooms import Opening, Room
>>> from ictdesign.av.seating import arrange
>>> from ictdesign.av.seating import check as check_seats
>>> from ictdesign.spaces.floor import rect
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
>>> def conference(width_mm, depth_mm, finishes=finishes):
...     return Room(
...         "Conference 2-210",
...         rect(4000, 4000, width_mm, depth_mm),
...         type="conference",
...         seats=8,
...         openings=(door,),
...         number="2-210",
...         finishes=finishes,
...     )
>>> drawn = conference(6000, 5000)
>>> for problem in check_seats(arrange(drawn, "u-shape", seats=8)):
...     print(fill(problem.message, 75))
Conference 2-210: the u-shape (tables on three sides, open to the front)
layout seats 5, not the 8 the room is designed for.
```

A U-shaped table needs room around it: a chair's depth, and space to walk behind it. In a
6 m by 5 m room, that leaves seats for five. The architect enlarges the room to 7 m by 6 m:

```pycon
>>> room = conference(7000, 6000)
>>> seats = arrange(room, "u-shape", seats=8)
>>> seats.capacity, check_seats(seats), room.occupant_load
(8, [], 31)
```

Eight seats, and the building code's occupant load for the room, from its area, is 31.

## The display {#sec-meeting-room-display}

AVIXA's DISCAS method sizes an image from its farthest viewer. For reading a slide, the
smallest text, here 3 % of the image's height, must be readable from the back seat:

```pycon
>>> from ictdesign.av.display import Display, Image
>>> from ictdesign.av.display import check as check_display
>>> for diagonal_in in (65, 75):
...     tv = Display("D1", Image.from_diagonal(diagonal_in=diagonal_in))
...     print(diagonal_in, [p.kind for p in check_display(seats, tv)])
65 ['image-size']
75 []
```

A 65 inch display is too small for the seat at the back of the U, 5.2 m away. A 75 inch
display passes. Figure [@fig-room-plan] draws the room, its seats, the display and the area
from which the display can be seen.

```pycon
>>> from ictdesign.av.drawings import plan
>>> display = Display("D1", Image.from_diagonal(diagonal_in=75))
>>> room_plan = plan(room, seats, [display])
```

<!-- output: room_plan as room-plan.svg at fit -->
![Conference room 2-210: the U-shaped table and its eight seats, the 75 inch display D1 on
the north wall with its viewing area, and the door.](figures/18-meeting-room/room-plan.svg){#fig-room-plan}

## How it sounds {#sec-meeting-room-acoustics}

A room's [reverberation time]{.index}, RT60, is how long a sound takes to die away by 60 dB.
Too long, and speech smears; a video call's far end hears it worst. The library works it
out from each surface's finish and the people in the room:

```pycon
>>> from ictdesign.av import acoustics
>>> round(acoustics.mid_rt60_s(room, people=8), 2)
0.38
>>> acoustics.check(room, people=8)
[]
```

0.38 seconds is inside the 0.3 to 0.6 seconds a conference room aims for. The acoustic
ceiling does most of that work. Value engineering suggests a plain gypsum ceiling instead:

```pycon
>>> hard = conference(
...     7000, 6000, {**finishes, "ceiling": "Gypsum board ceiling"}
... )
>>> for problem in acoustics.check(hard, people=8):
...     print(fill(problem.message, 75))
Conference 2-210: 0.88 s mid-frequency reverberation (Sabine), over the 0.6
s a conference room aims for. Add about 9.1 m² of absorption at 500 to 1000
Hz.
```

The check says what the saving costs, and what would fix it. The acoustic ceiling stays.

## Loudspeakers {#sec-meeting-room-audio}

Ceiling loudspeakers are laid out on a grid, spaced so their coverage overlaps at ear height.
`audio.layout()` places them, and `audio.check()` finds seats they don't reach evenly:

```pycon
>>> from ictdesign.av import audio
>>> speakers = audio.layout(room, audio.speaker("ceiling-6in"))
>>> [s.name for s in speakers]
['SPK-1', 'SPK-2', 'SPK-3', 'SPK-4', 'SPK-5', 'SPK-6']
>>> audio.check(room, speakers, seats=seats)
[]
```

## The laptop to the display {#sec-meeting-room-signal}

The laptop plugs in at a floor box under the table. Its HDMI goes to a switcher in the
credenza, and from there to the display, 12 m of cable away by the route the cable takes.
A [`SignalGraph`]{.index} holds the devices, their ports and the links between them:

```pycon
>>> from ictdesign.av.signal import Device, Link, Port, SignalGraph, check
>>> laptop = Device("FB-1", "source", (Port("HDMI", "hdmi", "out"),))
>>> switcher = Device(
...     "SW-1",
...     "switcher",
...     (Port("HDMI IN 1", "hdmi", "in"), Port("HDMI OUT 1", "hdmi", "out")),
... )
>>> screen = Device("D1", "display", (Port("HDMI 1", "hdmi", "in"),))
>>> graph = SignalGraph(
...     (laptop, switcher, screen),
...     (
...         Link("FB-1", "HDMI", "SW-1", "HDMI IN 1", "hdmi-passive", 4),
...         Link("SW-1", "HDMI OUT 1", "D1", "HDMI 1", "hdmi-passive", 12),
...     ),
... )
>>> for problem in check(graph):
...     print(fill(problem.message, 75))
C-002 SW-1 HDMI OUT 1 to D1 HDMI 1: 12 m of HDMI cable, passive, past the 5
m it plans on. Use a longer-reach transport, such as HDMI active optical
cable.
```

A passive HDMI cable is planned to 5 m. The fix is one argument:

```pycon
>>> check(graph.relink(1, transport="hdmi-aoc"))
[]
```

## Summary {#sec-meeting-room-summary}

- A `Room` holds its outline, type, seats, openings and finishes; `arrange()` lays out its
  seating and `seating.check()` finds a layout that doesn't fit.
- `display.check()` sizes the image from the farthest seat, by AVIXA's DISCAS method.
- `acoustics` works out reverberation from the finishes, and says how much absorption fixes
  a room that rings.
- `audio.layout()` places ceiling loudspeakers, and `audio.check()` tests their coverage.
- A `SignalGraph` checks each link's signal, direction and transport length.

## Exercises {#sec-meeting-room-exercises}

1. The room is booked for ten. What size must it be?
2. What's the smallest display that passes if the text is 4 % of the image's height?
3. Replace the glass wall with gypsum board. What's the reverberation time now?
4. Add a ceiling microphone array and a video bar to the signal graph, and check it.
