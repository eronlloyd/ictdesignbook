# Models you can check {#sec-models}

So far each example has built one thing, a channel or a catalog, and asked it questions. A
real design holds many things at once: rooms, the racks in them, the panels in the racks,
and the cables between them. It changes every day, and every change can break something.

This chapter introduces the [`Design`]{.index}: a whole design as one plain document that
you edit one step at a time. You'll see that every edit gives a new revision and leaves the
old one alone, that a check points to the exact field at fault, and that the same design can
be written as text, saved as JSON and drawn.

## The problem {#sec-models-problem}

The link from chapter [@sec-fiber-link] ends in building 1's main cross-connect, room 1MC.
It's a small room: one 12U wall cabinet, AA01, with two fiber enclosures. The enclosure at
U10 takes the link from building 2. The one at U8 serves the building's own equipment. A
3 m duplex cord patches one to the other, with a cable manager between them. We'll model
the room, check it, and keep a record of every change.

## A design, one edit at a time {#sec-models-edits}

A design starts with a name. Each edit is a function that takes the design and returns a new
one:

```pycon
>>> from ictdesign.design import Design, add_rack, add_space, place
>>> d = Design("Building 1 main cross-connect")
>>> d = add_space(d, "1MC", kind="equipment-room")
>>> d = add_rack(d, "AA01", "generic-wall-cabinet-12u", space="1MC")
>>> d = place(d, "AA01", "fiber-enclosure-1u", 10, name="AA01-10")
>>> d = place(d, "AA01", "cable-manager-1u", 9)
>>> d = place(d, "AA01", "fiber-enclosure-1u", 8, name="AA01-8")
>>> d.revision
6
```

The enclosures are named by their [TIA-606]{.index} identifiers: rack AA01, unit 10. The
rack and devices are named by type, from the same data files as chapter [@sec-data]. Each
edit moved the [revision]{.index} on by one, so six edits give revision 6.

Now the cord. A cable is written as one line: its A end's device and ports, `to`, its B
end's, and the assembly:

```pycon
>>> from ictdesign.design import check, connect
>>> d = connect(d, "AA01-10 1-2 to AA01-8 1-2, lc-lc-duplex-os2-3m")
>>> d.revision, check(d)
(7, [])
```

`check()` returns a list of problems, and an empty list means the room goes together: the
devices fit the rack, nothing overlaps, and every plug fits the port it lands on.

## Edits don't change the past {#sec-models-immutable}

A design is [immutable]{.index}: an edit never changes the design you gave it. That sounds
like a detail, but it's what makes a what-if safe. Keep the checked design, and try a change
on a copy:

```pycon
>>> from ictdesign.design import move
>>> tried = move(d, "AA01-8", 10)
>>> d.revision, tried.revision
(7, 8)
>>> d.racks[0].devices[2].position, tried.racks[0].devices[2].position
(8, 10)
```

`d` is still revision 7, with the enclosure at U8. `tried` is revision 8, with the enclosure
moved to U10, where the other one already is.

## Checks that point to the field {#sec-models-checks}

Checking the tried design finds the mistake:

```pycon
>>> [p] = check(tried)
>>> p.kind, p.path
('overlap', 'racks[0].devices[2]')
>>> p.message
'AA01-8 overlaps AA01-10 on the front.'
>>> p.hint
'Move it to a free unit.'
```

Every check in the library reports a [`Problem`]{.index} with the same fields. `kind` is a
short word for what's wrong, `message` says what, and `hint` says what to change. `path`
points to the field in the design at fault: the third device of the first rack. A script, a
web form or an agent can go straight to that field.

A mistake in a cable line points to the line, and to the words in it:

```pycon
>>> bad = connect(d, "AA01-10 3 to AA01-8 3, lc-lc-duplex-os2-3m")
>>> [p] = check(bad)
>>> p.path, p.message
('cables[1]', 'The cable has 2 plugs on end A but lands on 1 port.')
>>> p.hint
'Land it on 2 ports, as 3-4.'
>>> p.text[slice(*p.span)]
'AA01-10 3'
```

A duplex cord has two plugs at each end, so it needs two ports. The hint says how to write
it.

## The design as text {#sec-models-text}

`to_text()` writes the design the way a person would describe it: the rack, a line for each
device, then a line for each cable.

```pycon
>>> from ictdesign.design import to_text
>>> print(to_text(d))
cross-connect Building 1 main cross-connect
rack AA01, generic-wall-cabinet-12u
U10 AA01-10, fiber-enclosure-1u
U9 cable-manager-1u
U8 AA01-8, fiber-enclosure-1u
AA01-10 1-2 to AA01-8 1-2, lc-lc-duplex-os2-3m
```

`from_text()` reads such text back into a design, so a design can be written by hand, or by
an agent, and checked the same way. Text is also easy to review: a change to the room is a
changed line in a pull request.

The other text forms in the library work the same way. Chapter [@sec-data] wrote a channel
as text, and racks, splice plans and assemblies each have a form of their own.

## The design as JSON {#sec-models-json}

To save a design, or send it to another program, [`serialize`]{.index} writes it as
[JSON]{.index}. The document names its format and schema version, so a reader knows what
it holds:

```pycon
>>> from ictdesign import serialize
>>> data = serialize.to_dict(d)
>>> data["format"], data["schema"], data["revision"]
('ictdesign.design', 1, 7)
>>> data["racks"][0]["devices"][0]
{'device_type': 'fiber-enclosure-1u', 'position': 10, 'name': 'AA01-10'}
>>> data["cables"]
['AA01-10 1-2 to AA01-8 1-2, lc-lc-duplex-os2-3m']
```

The JSON keeps each cable as its line of text, so even the saved file is readable.
`dumps()` writes it as a string and `loads()` reads it back to an equal design:

```pycon
>>> text = serialize.dumps(d)
>>> serialize.loads(text) == d
True
```

## Drawing the design {#sec-models-drawing}

The design draws as the cabinet's front elevation, with the cord routed between the ports,
as figure [@fig-cabinet] shows:

```pycon
>>> from ictdesign.design import cross_connect
>>> elevation = cross_connect(d).drawing()
```

<!-- output: elevation as cabinet.svg at fit -->
![Cabinet AA01 in room 1MC, drawn from the design: two fiber enclosures with the cord
between them, and a cable manager.](figures/04-models/cabinet.svg){#fig-cabinet}

The drawing is made from revision 7, the design that passed its checks. Make a change, and
the next drawing shows it.

## Summary {#sec-models-summary}

- A `Design` holds the rooms, racks, devices and cables of a design, as plain data.
- Every edit returns a new design one revision on, and leaves the old one as it was.
- `check()` returns problems, each with a message, a hint and the path of the field at
  fault.
- The same design is text for people, JSON for programs, and a drawing for the installer.

## Exercises {#sec-models-exercises}

1. Add a second cord between ports 3-4 of each enclosure. What revision is the design now?
2. Place a `patch-panel-24-1u` at U9. What does `check()` say, and what is its path?
3. Write a design for building 2's telecommunications room, 2TR, as text, and read it with
   `from_text()`.
4. Open-ended: list the checks you'd want to run on a room before it's built. Which does the
   library already have?
