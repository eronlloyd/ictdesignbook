# Standards cited {#sec-standards}

The book cites standards and codes by document and clause, and never quotes them: each rule
the library checks is the library's own wording of what a clause requires, with the
clause named in its data's `source`. A designer who needs the rule itself reads the
standard. This appendix lists each document the book cites, what the book uses it for, and
where.

Codes are adopted by each jurisdiction in an edition of its choosing, often with local
amendments. Where the library checks a code, it names the edition it was written against
(the IBC and IFC of 2021); a project should confirm the edition its authority enforces.

| Document | What the book uses it for | Chapters |
|----------|---------------------------|----------|
| ANSI/TIA-568 | Backbone and horizontal lengths by medium | 13 |
| ANSI/TIA-568.3 | Fiber loss limits: cable, mated pairs, splices; polarity methods; bend radius | 1, 3, 7, 9 |
| ANSI/TIA-569 | Telecommunications room size and clearances, conduit and tray fill | 9, 10 |
| ANSI/TIA-598 | The fiber color code | 7 |
| ANSI/TIA-606 | Identifiers for spaces, racks, panels, ports and cables; labels | 1, 4, 12 |
| ANSI/TIA-607 | Bonding and grounding: busbars and the TBB | 13 |
| TIA TSB-184-A | Temperature rise in bundles of cables that carry power | 8 |
| IEC 61753-1 | Connector performance grades | 1, 3 |
| ITU-T G.652 | Single-mode fiber attenuation (G.652.D) | 3 |
| ITU-T G.694.2 | The CWDM wavelength grid | 7 |
| ITU-R P.2040 | Building materials' loss to radio waves | 17 |
| IEEE 802.3 | Power over Ethernet: PSE types and power classes | 8 |
| NFPA 70 (NEC) | Working space (110.26), branch circuit voltage drop (210.19), burial depth (Table 300.5), unlisted cable at the entrance (Article 770) | 9, 10, 11, 15 |
| NFPA 1225 | Emergency responder radio coverage | 17 |
| International Fire Code 2021 | Emergency responder radio coverage (section 510) | 17 |
| International Building Code 2021 | Means of egress: door locking and electrified hardware (1010) | 19 |
| UL 294 | Access control equipment performance levels | 19 |
| BICSI 002 | Data center availability classes | 14 |
| AVIXA DISCAS | Display image size from the farthest viewer | 18 |
| ISO 16739 | IFC, the open format of building models | 22 |

: The documents the book cites. {#tbl-standards}

The library's data files keep a `source` on every row, so the clause behind any number a
check uses can be found from Python, as chapter [@sec-data] shows. Where a source says
*needs validation*, the row is the library's reading of the clause and hasn't yet been
checked against the document by a reviewer; treat it as a draft.
