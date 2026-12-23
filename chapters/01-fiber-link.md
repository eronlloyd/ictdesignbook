# A fiber link between two buildings {#sec-fiber-link}

Every network starts with a link. In this chapter you'll design one: a 10 Gb/s
[single-mode]{.index} fiber link between switches in two buildings of a campus. You'll describe
the cabling as it will be installed, work out how much light it loses, check that the
transceivers can live with that loss, and set the limit the installer's test must meet.

Along the way you'll meet the three ideas the rest of the book builds on. A design is a
model, written as code. Every number comes from a calculation the library can show you.
And every drawing is made from the same model, so it can't disagree with the numbers.

Each code block in this book is a Python session. Type it in, or copy it, and you'll see
the output shown here: every block is run when the book is built, so the output on the
page is exactly what the library gives.

## What we're building {#sec-what}

Switch A in building 1 connects to switch B in building 2:

- an [equipment cord]{.index} from switch A to a patch panel in building 1's main
  cross-connect;
- a [permanent link]{.index}: the installed cable, 1.2 km of OS2 fiber, from that panel to a
  panel in building 2's telecommunications room;
- another equipment cord from that panel to switch B.

Together these make the [channel]{.index}: everything between the two switches' ports.
Keeping the three parts apart matters, because they are bought, installed and tested
separately.

## The cords and the permanent link {#sec-cords}

The library comes with generic cable assemblies. A 3 m LC duplex OS2 patch cord will do for
both equipment cords:

```pycon
>>> from ictdesign.cabling.assemblies import assembly
>>> cord = assembly("lc-lc-duplex-os2-3m")
>>> cord.name, cord.type, cord.end_label("A")
('LC-LC duplex OS2, 3 m', 'smf-os2', '2 × LC/UPC')
```

The permanent link is the same kind of cable, only longer. Python's `replace()` copies the
cord with a new name and length:

```pycon
>>> from dataclasses import replace
>>> link = replace(cord, name="Permanent link, OS2, 1.2 km", length=1200)
>>> link.length_m
1200.0
```

Notice the name `length_m`. Every quantity in the library carries its unit in its name, so
you never have to guess whether a length is in meters or feet.

## Putting the channel together {#sec-channel}

A `Channel` lists everything from one switch port to the other, in order: the equipment at
each end, the cords and the link, and the [LC adapter]{.index}s in each patch panel. Each panel
is named by its [TIA-606]{.index} identifier:

```pycon
>>> from ictdesign.cabling.channels import Channel, Equipment, Part
>>> channel = Channel(
...     (
...         Equipment("Switch A", "lc", ports=2),
...         cord,
...         Part("lc-adapter", panel="1MC.AA01-10"),
...         link,
...         Part("lc-adapter", panel="2TR.AB01-40"),
...         cord,
...         Equipment("Switch B", "lc", ports=2),
...     ),
...     name="Building 1 to building 2",
... )
>>> channel.problems()
[]
>>> channel.length_m
1206.044
```

`problems()` checks that every plug fits the next part, that plugs meet sockets, and that
polishes match. An empty list means the channel goes together. Figure [@fig-channel] shows
it, drawn from the same model:

```pycon
>>> from ictdesign.cabling.channels import channel_drawing
>>> d = channel_drawing(channel, wavelength_nm=1310)
```

<!-- output: d as channel.svg -->
![The channel from switch A to switch B, with its loss budget at 1310 nm. Lengths are
true; the long run is coiled so it fits the page.](figures/01-fiber-link/channel.svg){#fig-channel}

## The loss budget {#sec-loss}

Light fades as it travels down the fiber, and it loses a little more at every place two
connectors meet. The [loss budget]{.index} adds these up. `loss()` uses the worst-case values
of [ANSI/TIA-568.3]{.index}: 1.0 dB/km for indoor single-mode cable at 1310 nm, and 0.75 dB
for each [mated pair]{.index} of connectors inside the channel. The switches' own ports aren't
counted: they belong to the transceivers' budget.

```pycon
>>> for row in channel.loss(1310):
...     print(f"{row.what}: {row.db:.2f} dB")
Fiber, 1206 m: 1.21 dB
Mated pairs, 2 × 0.75 dB: 1.50 dB
>>> loss = channel.total_loss(1310)
>>> round(loss, 2)
2.71
```

Table [@tbl-loss] sets the same rows out as they'd appear in a design report.

| Contribution | Count | Each | Loss (dB) |
| --- | --- | --- | --- |
| Fiber, OS2 at 1310 nm | 1.206 km | 1.0 dB/km | 1.21 |
| Mated pairs | 2 | 0.75 dB | 1.50 |
| **Channel** | | | **2.71** |

: The channel's loss at 1310 nm, from ANSI/TIA-568.3 maxima. {#tbl-loss}

The fiber's share is a simple product of attenuation and length. The library can set the
working out the way a textbook would, as in figure [@fig-fiber-loss]:

```pycon
>>> from ictdesign.draw.equations import Op, Row, Sub, Sym, Unit, worked
>>> e = worked(
...     Sub("L", "fiber"),
...     Row(Sym("α"), Op("×"), Sym("ℓ")),
...     Row(Unit("1.0", "dB/km"), Op("×"), Unit("1.206", "km")),
...     Unit("1.21", "dB"),
... )
>>> e.alt
'L sub fiber equals α times ℓ; equals 1.0 dB/km times 1.206 km; equals 1.21 dB'
```

<!-- output: e as fiber-loss.svg -->
![The fiber's loss: attenuation times length.](figures/01-fiber-link/fiber-loss.svg){#fig-fiber-loss}

Two mated pairs cost more than 1.2 km of fiber. That's typical of short links: connectors,
not distance, use most of the budget.

## The power budget {#sec-power-budget}

The transceivers decide how much loss the link can take. A [10GBASE-LR]{.index} module
launches at least −8.2 dBm and needs at least −14.4 dBm at the receiver (typical data sheet
figures; check your own module's). `calculate_power()` sets the [power budget]{.index}
against the channel's loss:

```pycon
>>> from ictdesign.optical.budget import PowerInput, calculate_power
>>> lr = PowerInput.from_preset(
...     "10gbase-lr", attenuation_max_db=round(loss, 2)
... )
>>> budget = calculate_power(lr)
>>> round(budget.max_attenuation_db, 2), round(budget.min_attenuation_db, 2)
(6.2, 0.0)
>>> budget.rx_power_min_dbm, budget.passes
(-10.91, True)
>>> round(budget.sensitivity_margin_db, 2), round(budget.used_pct)
(3.49, 44)
```

The link works. The receiver sees at least −10.91 dBm, 3.49 dB above its sensitivity, and
the channel uses 44 % of the 6.2 dB the transceivers allow.

## What if the buildings were farther apart? {#sec-what-if}

Because the design is code, a what-if is one line. Move building 2 to 5 km away:

```pycon
>>> far = replace(link, length=5000)
>>> far_channel = Channel(channel.items[:3] + (far,) + channel.items[4:])
>>> far_loss = round(far_channel.total_loss(1310), 2)
>>> far_budget = calculate_power(
...     PowerInput.from_preset("10gbase-lr", attenuation_max_db=far_loss)
... )
>>> far_loss, far_budget.passes, round(far_budget.sensitivity_margin_db, 2)
(6.51, False, -0.31)
```

At 6.51 dB the channel is 0.31 dB over budget. But the TIA figures are worst cases.
Specifying connectors to [IEC 61753-1]{.index} grade B, at most 0.25 dB a mated pair,
brings it back:

```pycon
>>> graded = round(far_channel.total_loss(1310, grade="B"), 2)
>>> graded_budget = calculate_power(
...     PowerInput.from_preset("10gbase-lr", attenuation_max_db=graded)
... )
>>> graded, graded_budget.passes
(5.51, True)
```

This is how a design decision gets made: the numbers show that a 5 km link needs better
connectors, or lower-loss cable, and by how much.

## The acceptance test limit {#sec-test}

When the link is installed it will be tested with a light source and power meter. The
[Tier 1]{.index} loss limit for a one-cord reference adds the two test connections at the
ends to the channel's loss:

```pycon
>>> from ictdesign.optical.testing import loss_limit
>>> limit = loss_limit(channel, 1310)
>>> round(limit.limit_db, 2)
4.21
```

A measured loss above 4.21 dB at 1310 nm means something was installed badly. The installer
gets this number before they start, and the same model that set it made the drawing in
figure [@fig-channel] and the budget in section [@sec-loss].

## Summary {#sec-summary}

- A channel is the cords, the permanent link and the connections between them, listed in
  order from port to port.
- The loss budget adds the fiber's loss to the loss at each mated pair; on short links the
  connectors dominate.
- The power budget compares that loss with what the transceivers allow, and a what-if is a
  one-line change to the model.
- The test limit for the installer comes from the same model as the drawing and the budget.

## Exercises {#sec-exercises}

1. Change the permanent link to 2.5 km. How much margin is left at 1310 nm?
2. Replace both equipment cords with 10 m cords. Does the loss budget change much? Why?
3. Find the longest permanent link, in whole meters, that still passes with grade B
   connectors.
