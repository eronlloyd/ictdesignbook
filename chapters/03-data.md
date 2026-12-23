# Reference data and its sources {#sec-data}

Chapter [@sec-fiber-link] budgeted the link with 1.0 dB/km for the fiber and 0.75 dB for
each mated pair. Those numbers weren't made up, and they weren't typed into the chapter.
They came from the library's reference data, and each one says where it came from.

In this chapter you'll find those numbers, read their sources, and see how choosing a
different row changes the design. Then you'll add data of your own: a cabling supplier's
catalog of assemblies, checked as it's read.

## The problem {#sec-data-problem}

The campus's owner asks two questions about the link between the buildings. Where do the
loss figures in the design come from, and could a better cable or better connectors buy
more margin? And the cabling supplier has sent a list of the assemblies it can make. Can the
design use them, and will it notice if the list has a mistake?

## Where the numbers live {#sec-data-files}

The library keeps its numbers in [TOML]{.index} files, one per product family or published
table, in the `ictdesign.data` package. Every row names its `source`: the standard and
clause, or the data sheet, that the values came from.

```pycon
>>> from ictdesign.data import by_slug
>>> row = by_slug("fibers", "cabling")["smf-1310"]
>>> row["family"], row["nm"], row["db_per_km"]
('smf', 1310, 1.0)
>>> row["source"].split(", as ")[0]
'ANSI/TIA-568.3 maximum cabled fiber attenuation (premises)'
```

That's the 1.0 dB/km from chapter [@sec-fiber-link]: the [ANSI/TIA-568.3]{.index} maximum
for premises single-mode cable at 1310 nm. The rest of the source names the public table
the value was checked against, since the standard itself isn't free to read. The data files reference page on ictdesign.dev
shows every table of every file, with each row's source.

You don't usually read the files yourself. Each one belongs to a module, which reads it,
converts its units and gives you a function to ask:

```pycon
>>> from ictdesign.optical import media
>>> media.cabling_attenuation_db_per_km("smf", 1310)
1.0
>>> media.cabling_attenuation_db_per_km("smf-osp", 1310)
0.5
```

Outside plant cable has its own, lower maximum. Chapter 15 uses it for the campus's
underground routes.

The 0.75 dB for a mated pair comes from the same standard, through the part that makes the
connection. An LC adapter in a patch panel holds one mated pair:

```pycon
>>> from ictdesign.parts.joins import join
>>> adapter = join("lc-adapter")
>>> adapter.name, adapter.connections
('LC adapter', 1)
>>> from ictdesign.optical import components
>>> components.loss_allowance("tia-568-3-max")
(0.75, 0.3)
```

`loss_allowance` gives a mated pair's loss and a splice's: 0.75 dB and 0.3 dB.

## Rules for the data {#sec-data-rules}

The library holds its data to four rules, and so should yours:

- **Cite every row.** A value without a source can't be checked, so it isn't added.
- **Write values as published.** A row keeps the unit its source used in the key
  (`od_in`, `max_il_db`), and the module converts it, so the row is easy to check against
  the source.
- **Prefer public sources.** Where a value comes from a standard that isn't freely
  available, it's marked provisional until someone checks it.
- **Test every row.** The library's tests load every file and check every field, so a typo
  fails before it ships.

The library cites standards; it never copies them. A row holds a value and names the
document and clause it came from, and that's all. When a book or a report needs the
standard's own words, the reader goes to the standard.

## Better cable, better connectors {#sec-data-what-if}

The TIA figures are the most a compliant cable or connector may lose. They're the right
numbers to design with when you don't know which products will be installed. When you do,
the library has better rows to choose from.

Here is the channel from chapter [@sec-fiber-link] again, written as text this time.
Chapter [@sec-models] explains the form; for now, read it from top to bottom, port to port:

```pycon
>>> from ictdesign.cabling.chain import parse
>>> channel = parse(
...     """
... channel Building 1 to building 2
... equipment Switch A, 2 × LC/UPC
... lc-lc-duplex-os2-3m
... part lc-adapter, panel 1MC.AA01-10
... 2 × LC/UPC → 2 × LC/UPC, OS2, 1.2 km
... part lc-adapter, panel 2TR.AB01-40
... lc-lc-duplex-os2-3m
... equipment Switch B, 2 × LC/UPC
... """
... )
>>> round(channel.total_loss(1310), 2)
2.71
```

The cable specified is [ITU-T G.652.D]{.index} fiber. Its Recommendation sets a lower
maximum for the fiber itself than TIA sets for any premises cable:

```pycon
>>> g652d = media.fiber("G.652.D")
>>> g652d.attenuation[0]
Band(from_nm=1310, to_nm=1625, db_per_km=0.4)
```

And connectors bought to [IEC 61753-1]{.index} grade B lose at most 0.25 dB a mated pair:

```pycon
>>> b = components.grade("B")
>>> b.max_db, b.mean_db
(0.25, 0.12)
```

`loss()` takes both choices, and names the row it used in each line:

```pycon
>>> for row in channel.loss(1310, fiber="G.652.D", grade="B"):
...     print(f"{row.what}: {row.db:.2f} dB")
Fiber, ITU-T G.652.D, 1206 m: 0.48 dB
Mated pairs, grade B, 2 × 0.25 dB: 0.50 dB
>>> round(channel.total_loss(1310, fiber="G.652.D", grade="B"), 2)
0.98
```

The same link now budgets at 0.98 dB instead of 2.71 dB. Neither number is more correct.
The first says what any compliant installation must meet; the second says what these
products should do. A design report shows which one it used, and the source of each row
says why.

## Your own data: a supplier's catalog {#sec-data-catalog}

The library's rows describe generic parts. A real project buys from a supplier, and the
supplier's assemblies have part numbers. A [catalog]{.index} is a TOML table with a row per
[SKU]{.index}: a part number, or the fields that make one. The library reads each part
number back into an assembly, and refuses any it can't build:

```pycon
>>> from ictdesign.cabling import catalog
>>> skus = """
... [catalog]
... title = "Campus single-mode assemblies"
... company = "Example Cabling Co."
... date = "2026-12-21"
...
... [[sku]]
... part_number = "2LCU-2LCU-OS2-3M-B"
...
... [[sku]]
... part_number = "2LCU-2LCU-OS2-1.2KM-B"
... name = "Permanent link, OS2, 1.2 km"
...
... [[sku]]
... part_number = "2LCA-2LCU-OM4-2M-B"
... """
>>> cat = catalog.read(skus)
>>> [a.part_number for a in cat.assemblies]
['2LCU-2LCU-OS2-3M-B', '2LCU-2LCU-OS2-1.2KM-B']
>>> for p in cat.problems:
...     print(p.kind, *p.refs, p.message)
sku 3 2LCA-2LCU-OM4-2M-B End A: APC is for single-mode fiber, not mmf-om4.
```

The third SKU asks for an angled (APC) polish on multimode fiber, which no one makes. The
catalog leaves it out and says why, rather than guessing what was meant.

Each assembly it read carries its performance, from the same rows you've just met, and can
draw its own spec sheet, shown in figure [@fig-spec-sheet]:

```pycon
>>> cord = cat.assemblies[0]
>>> for line in catalog.performance(cord)[:4]:
...     print(*line, sep=": ")
Insertion loss, per mated pair: ≤ 0.50 dB, mean ≤ 0.25 dB (grade C)
Return loss, end A: ≥ 45 dB (grade 2)
Return loss, end B: ≥ 45 dB (grade 2)
Cable attenuation: 1 dB/km at 1310 and 1550 nm
>>> sheet = catalog.spec_sheet(cord, cat, sheet="1 of 2")
```

<!-- output: sheet as spec-sheet.svg at width -->
![The supplier's spec sheet for the 3 m cord, drawn from its part number and the library's
data.](figures/03-data/spec-sheet.svg){#fig-spec-sheet}

## Summary {#sec-data-summary}

- The library's numbers live in TOML files, one per table, and every row names its source.
- Modules read the files for you: ask `media`, `components` or `joins`, not the file.
- A standard's maximum and a product's grade are different rows; a design says which it
  used.
- A supplier's catalog is data too. It's checked as it's read, and a SKU that can't be
  built is reported, not guessed.

## Exercises {#sec-data-exercises}

1. What does the channel lose at 1550 nm with G.652.D fiber and grade C connectors?
2. Find the row behind a fusion splice's 0.3 dB. Which standard does its source name?
3. Add a 10 m cord to the supplier's catalog by its part number. What does `performance()`
   give for its cable attenuation?
4. Open-ended: list three numbers in a design you've worked on that came from a data sheet.
   How would you write each as a row with a source?
