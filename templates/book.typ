// The book's page design: trim size, type, running heads, numbering, front and back matter.
// tools/build.py writes build/book.typ, which imports this file and calls `book` with the
// metadata from book.toml and the chapters pandoc wrote.

#import "@preview/in-dexter:0.7.2": index, make-index

#let ink = black
#let rule = 0.4pt

// A figure: the image at its own size, or scaled down to the text width when wider.
#let book-figure(src, alt: none, caption: none) = figure(
  layout(size => {
    let natural = image(src, alt: alt)
    let w = measure(natural).width
    if w > size.width { image(src, width: 100%, alt: alt) } else { natural }
  }),
  caption: caption,
)

// The title of the chapter a page is in, for the running head.
#let chapter-title() = {
  let here = here().page()
  let starts = query(heading.where(level: 1)).filter(h => h.location().page() <= here)
  if starts.len() == 0 { none } else { starts.last().body }
}

// Whether the pages are in the appendices, which are lettered instead of numbered.
#let in-appendix = state("in-appendix", false)

#let is-chapter-start() = {
  query(heading.where(level: 1)).any(h => h.location().page() == here().page())
}

#let book(
  title: "",
  subtitle: "",
  author: "",
  notice: "",
  license: "",
  license-url: "",
  library: "",
  keywords: (),
  chapters: (),
  appendices: (),
) = {
  set document(title: title, author: author, keywords: keywords, description: notice)
  set text(font: "Libertinus Serif", size: 10pt, lang: "en", region: "us", fill: ink)
  set par(justify: true, leading: 0.62em, first-line-indent: (amount: 1.2em, all: false))
  show raw: set text(font: "DejaVu Sans Mono", size: 8pt)
  show raw.where(block: true): block.with(
    width: 100%, inset: (x: 6pt, y: 5pt), stroke: (left: 1.5pt + luma(60%)),
  )

  // Front matter: no page numbers until the first chapter.
  set page(width: 7in, height: 9.25in, margin: (inside: 0.9in, outside: 0.7in, top: 0.85in, bottom: 0.8in))

  // Title page
  page(numbering: none, header: none, footer: none)[
    #set par(first-line-indent: 0em, justify: false)
    #v(30%)
    #text(size: 26pt, weight: "bold")[#title]
    #v(0.6em)
    #text(size: 14pt)[#subtitle]
    #v(1fr)
    #text(size: 11pt)[#author]
  ]

  // Copyright page
  page(numbering: none, header: none, footer: none)[
    #v(1fr)
    #set text(size: 8.5pt)
    #set par(first-line-indent: 0em, justify: false)
    *#title* \
    #notice

    This work is licensed under the #link(license-url)[#license] license. You may share
    and adapt it for any purpose, as long as you credit ictdesign.dev, link to the
    license, and say what you changed.

    Every code example was run against #library when this book was built, and every figure
    was drawn by that run.
  ]

  // Contents, figures, tables
  set page(numbering: "i", footer: context align(if calc.odd(here().page()) { right } else { left }, counter(page).display()))
  counter(page).update(1)
  outline(title: [Contents], depth: 2, indent: 1.2em)
  pagebreak(weak: true)
  outline(title: [Figures], target: figure.where(kind: image))
  v(1.5em)
  outline(title: [Tables], target: figure.where(kind: table))

  // Body
  set heading(numbering: "1.1")
  set figure(numbering: n => {
    let style = if in-appendix.get() { "A.1" } else { "1.1" }
    numbering(style, counter(heading).get().first(), n)
  })
  set figure.caption(separator: [. ])
  show figure.caption: set text(size: 9pt)
  show figure.where(kind: table): set figure.caption(position: top)
  show heading.where(level: 1): it => {
    pagebreak(weak: true, to: "odd")
    counter(figure.where(kind: image)).update(0)
    counter(figure.where(kind: table)).update(0)
    v(18%)
    if it.numbering != none {
      let label = if in-appendix.get() { [Appendix] } else { [Chapter] }
      text(size: 11pt, fill: luma(35%))[#label #counter(heading).display(it.numbering)]
      v(0.3em)
    }
    block(text(size: 22pt, weight: "bold", it.body))
    v(2.2em)
  }
  show heading.where(level: 2): it => block(above: 1.6em, below: 0.8em, text(size: 12pt, weight: "bold", it))
  show heading.where(level: 3): it => block(above: 1.3em, below: 0.6em, text(size: 10.5pt, weight: "bold", it))

  set page(
    numbering: "1",
    header: context {
      if is-chapter-start() { return }
      set text(size: 8.5pt, style: "italic")
      if calc.odd(here().page()) { align(right, chapter-title()) } else { align(left, title) }
      v(-0.4em)
      line(length: 100%, stroke: rule)
    },
    footer: context {
      set text(size: 8.5pt)
      align(if calc.odd(here().page()) { right } else { left }, counter(page).display())
    },
  )
  pagebreak(weak: true, to: "odd")
  counter(page).update(1)

  for c in chapters { c }

  // Back matter: the appendices, lettered
  if appendices.len() > 0 {
    in-appendix.update(true)
    counter(heading).update(0)
    set heading(numbering: "A.1")
    for a in appendices { a }
  }

  // Back matter: the index
  pagebreak(weak: true, to: "odd")
  heading(level: 1, numbering: none)[Index]
  set text(size: 8.5pt)
  set par(justify: false, first-line-indent: 0em)
  columns(2, make-index(title: none, use-page-counter: true))
}
