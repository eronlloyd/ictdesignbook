# Designing with an agent {#sec-agent}

An AI agent can write the text of a design as easily as a person can, and faster. What it
can't do on its own is know whether the design is right. A language model that writes a
cross-connect from memory will name a device type that doesn't exist, or land a duplex cord
on one port, and say it's done.

The library's answer is to give the agent the same checks a person uses, as tools it can
call. This chapter shows the tools, runs an agent's session through them call by call, and
explains why the agent can call them safely. The session is the transcript of the calls; the
model that made them could be any model that speaks the protocol.

## The problem {#sec-agent-problem}

Room 1TR3 on level 3 of building 1 gets its fiber cross-connect: a 12U wall cabinet, AA01,
with a fiber enclosure at the top for the riser from the main cross-connect, chapter
[@sec-backbone]'s 1MC, and a second enclosure for the room's equipment. Four duplex
single-mode cords patch the riser's first eight fibers to the equipment enclosure. The
designer asks an agent to set it up and to show the cabinet when it's done.

## The tools {#sec-agent-tools}

The library's [MCP]{.index} server, `ictdesign-mcp`, offers its tools over the Model
Context Protocol, which desktop agents and code editors speak. It comes with the `mcp`
extra (`pip install "ictdesign[mcp]"`), and an agent's settings start it as a program:

```json
{
  "mcpServers": {
    "ictdesign": {
      "command": "uvx",
      "args": ["--from", "ictdesign[mcp]==0.6.0", "ictdesign-mcp"]
    }
  }
}
```

The version is pinned, as chapter [@sec-pipeline] pinned it, so the agent's checks are the
same checks the pipeline runs. Each tool is a function of `ictdesign.api`, and
`mcp.TOOLS` maps each tool's name to its function and to what the agent is told it does:

```pycon
>>> from ictdesign.mcp import TOOLS
>>> for name in TOOLS:
...     print(name)
lookup
check_assembly
check_channel
check_rack
check_cross_connect
power_budget
plan_ip
check_ip
render
design_edit
design_check
design_from_text
>>> from textwrap import fill
>>> function, about = TOOLS["design_edit"]
>>> print(fill(about, 75))
Apply edits to a design document (null to start one) and check it: returns
the new design, its cross-connect text and its problems. Edits apply all
or none.
```

Because each tool is a plain function, this chapter can run the agent's calls itself. A
small helper calls a tool by name, as the server would, and prints what the agent reads back:
whether the result is `ok`, and each problem with its hint:

```pycon
>>> def call(tool, **arguments):
...     result = TOOLS[tool][0](**arguments)
...     print("ok" if result["ok"] else "not ok")
...     for problem in result["problems"]:
...         print(fill(f"{problem['path']}: {problem['message']}", 75))
...         print(f"  hint: {problem['hint']}")
...     return result
```

## The session {#sec-agent-session}

The agent starts a design with `design_edit`, passing no design and a list of edits: the
room, the cabinet, and its two enclosures, at units 12 and 10. Each edit names one of the
functions of chapter [@sec-models], `add_space`, `add_rack` and `place`, and its arguments:

```pycon
>>> start = [
...     {"op": "add-space", "name": "1TR3"},
...     {
...         "op": "add-rack",
...         "name": "AA01",
...         "space": "1TR3",
...         "rack_type": "generic-wall-cabinet-12u",
...     },
... ]
>>> enclosures = [
...     {
...         "op": "place",
...         "rack": "AA01",
...         "name": f"AA01-{unit}",
...         "device_type": "fiber-enclosure",
...         "position": unit,
...     }
...     for unit in (12, 10)
... ]
>>> r = call("design_edit", design=None, edits=start + enclosures)
not ok
racks[0].devices[0]: “fiber-enclosure” is not a device type.
  hint: Did you mean fiber-enclosure-1u?
racks[0].devices[1]: “fiber-enclosure” is not a device type.
  hint: Did you mean fiber-enclosure-1u?
```

The agent guessed a device type's name, as a model writing from memory does. The problem
says where in the document it is, `racks[0].devices[0]`, and the hint names the type it
probably meant. The agent can confirm with `lookup`, which searches the library's tables:

```pycon
>>> found = TOOLS["lookup"][0]("device-types", "fiber")
>>> [row["slug"] for row in found["rows"]]
['fiber-enclosure-1u', 'fiber-enclosure-4u']
```

It fixes both edits and calls again. The result is a design document, plain JSON data with
a `revision` that counts the edits:

```pycon
>>> for edit in enclosures:
...     edit["device_type"] = "fiber-enclosure-1u"
>>> r = call("design_edit", design=None, edits=start + enclosures)
ok
>>> design = r["design"]
>>> design["revision"], design["format"]
(5, 'ictdesign.design')
```

Now the cords. The agent writes a cord for each pair of fibers, from the equipment enclosure
to the riser's, the way chapter [@sec-telecom-room] wrote copper cords, one port a cord:

```pycon
>>> cords = [
...     {
...         "op": "connect",
...         "line": f"AA01-10 {n} to AA01-12 {n}, lc-lc-duplex-os2-3m",
...     }
...     for n in (1, 3, 5, 7)
... ]
>>> r = call("design_edit", design=design, edits=cords)
not ok
cables[0]: The cable has 2 plugs on end A but lands on 1 port.
  hint: Land it on 2 ports, as 1-2.
cables[1]: The cable has 2 plugs on end A but lands on 1 port.
  hint: Land it on 2 ports, as 3-4.
cables[2]: The cable has 2 plugs on end A but lands on 1 port.
  hint: Land it on 2 ports, as 5-6.
cables[3]: The cable has 2 plugs on end A but lands on 1 port.
  hint: Land it on 2 ports, as 7-8.
```

A copper cord has one plug at each end; a duplex fiber cord has two, one for each fiber. The
library knows the cord from its slug, counts its plugs, and says how to land it. The agent
follows the hints:

```pycon
>>> cords = [
...     {
...         "op": "connect",
...         "line": f"AA01-10 {n}-{n + 1} to AA01-12 {n}-{n + 1}, "
...         "lc-lc-duplex-os2-3m",
...     }
...     for n in (1, 3, 5, 7)
... ]
>>> r = call("design_edit", design=design, edits=cords)
ok
>>> design = r["design"]
>>> design["revision"]
9
>>> print(r["text"])
rack AA01, generic-wall-cabinet-12u
U12 AA01-12, fiber-enclosure-1u
U10 AA01-10, fiber-enclosure-1u
AA01-10 1-2 to AA01-12 1-2, lc-lc-duplex-os2-3m
AA01-10 3-4 to AA01-12 3-4, lc-lc-duplex-os2-3m
AA01-10 5-6 to AA01-12 5-6, lc-lc-duplex-os2-3m
AA01-10 7-8 to AA01-12 7-8, lc-lc-duplex-os2-3m
```

The design comes back with its cross-connect text, the same text a person would write. Last,
the designer asked to see the cabinet. `render` draws it and returns the drawing as SVG text,
which the agent shows; here the same text is drawn with `patching`, as in chapter
[@sec-telecom-room], for figure [@fig-agent-cabinet]:

```pycon
>>> picture = TOOLS["render"][0]("cross-connect", r["text"])
>>> picture["ok"], picture["svg"].startswith("<svg")
(True, True)
>>> from ictdesign.cabling.patching import parse
>>> cabinet = parse(r["text"]).drawing()
```
<!-- output: cabinet as agent-cabinet.svg at fit -->

![The cabinet the agent set up in room 1TR3: the riser's enclosure at U12, the equipment
enclosure at U10, and four duplex cords between them.](figures/21-agent/agent-cabinet.svg){#fig-agent-cabinet}

Two of the calls came back with problems, six in all, and each was fixed from its hint. The
agent never had to be right the first time; it had to read the problems.

## Why the agent can call them safely {#sec-agent-safety}

An agent decides for itself which tools to call and with what. The server is built so that
no call can do harm, whatever the agent sends:

- **Every tool only reads.** No tool writes a file, opens a network connection or changes
  anything outside its answer, so every tool is marked read-only to the agent.
- **No tool keeps state.** The design goes in with each call and comes back changed; the
  agent keeps it. The same call always gives the same answer.
- **Edits apply all or none.** A list of edits with one that can't apply returns the design
  unchanged, with a problem at that edit, so a design is never half edited.
- **Inputs are capped.** A call can't ask for unbounded work:

```pycon
>>> from ictdesign import api
>>> api.MAX_TEXT_CHARS, api.MAX_ITEMS, api.MAX_SECONDS
(64000, 2000, 30.0)
```

The last guard is the design itself. What the agent produced is a document of plain data and
text, so it goes into the repository like any other change, and chapter [@sec-pipeline]'s
pipeline checks it again before it merges. The agent is one more designer, held to the same
checks.

## Summary {#sec-agent-summary}

- `ictdesign-mcp` serves the library's checks, data and drawings as tools over the Model
  Context Protocol; each tool is a function of `ictdesign.api`.
- Every result has `ok` and `problems`, and each problem has its path in the design and a
  hint, so an agent can fix its own mistakes.
- `design_edit` builds a design document one list of edits at a time, all or none, and
  returns its cross-connect text.
- The tools read only, keep no state and cap their inputs, so an agent can call them freely.
- An agent's design goes through the same pipeline as a person's.

## Exercises {#sec-agent-exercises}

1. Write the edits that add a second cabinet, AA02, to room 1TR3, with one 1U fiber
   enclosure. What does `design_check` say about the design?
2. Call `design_edit` with the cords and a `place` that names a rack that isn't there. What
   comes back, and what is the design's revision?
3. Read the `review_rack` prompt in `ictdesign.mcp` and run its steps on the rack of
   chapter [@sec-models] by hand.
4. Connect `ictdesign-mcp` to an agent you use, and ask it for this chapter's cabinet. Keep
   the transcript: which problems did it meet, and did it follow the hints?
