--[[
The book's pandoc filter, for the print (Typst) and EPUB builds alike. It reads the chapter
conventions described in README.md:

  [term]{.index}                 an index entry; the words stay in the text
  [words]{.index term="a, b"}    an index entry under another term
  ![Caption](path){#fig-name}    a numbered figure
  : Caption {#tbl-name}          a numbered table (pandoc's table caption)
  # Title {#sec-name}            a numbered chapter or section
  [@fig-name]                    the number of a figure, table or section, linked

For Typst, index entries become in-dexter marks, figures call the template's `book-figure`,
and references become Typst references, which Typst numbers and links. For EPUB, index
marks are dropped, and this filter numbers figures, tables and sections itself (chapter
number from the order of the chapters' level-1 headings), so a reference reads
the same as in print.
]]

local target = "typst"
local chapter = 1
local chapters = math.huge -- how many chapters come before the appendices (EPUB only)
local numbers = {} -- id -> "1.2" (EPUB only)

local function typst_string(s)
  return '"' .. s:gsub("\\", "\\\\"):gsub('"', '\\"') .. '"'
end

local function typst_inlines(inlines)
  local doc = pandoc.Pandoc({ pandoc.Plain(inlines) })
  return (pandoc.write(doc, "typst"):gsub("%s+$", ""))
end

local function is_ref(id)
  return id:match("^fig%-") or id:match("^tbl%-") or id:match("^sec%-")
end

-- A chapter's number as printed: 1, 2… for chapters, then A, B… for the appendices.
local function label(n)
  if n > chapters then
    return string.char(64 + n - chapters)
  end
  return tostring(n)
end

-- EPUB: number sections (level 2 and below within the chapter), figures and tables.
local function number_all(doc)
  local section = {}
  local fig, tbl = 0, 0
  chapter = 0
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" then
      if block.level == 1 then
        chapter = chapter + 1
        section, fig, tbl = {}, 0, 0
        if block.identifier ~= "" then
          numbers[block.identifier] = label(chapter)
        end
      else
        local depth = block.level - 1
        section[depth] = (section[depth] or 0) + 1
        for i = depth + 1, 6 do
          section[i] = nil
        end
        local parts = { label(chapter) }
        for i = 1, depth do
          parts[#parts + 1] = tostring(section[i] or 0)
        end
        if block.identifier ~= "" then
          numbers[block.identifier] = table.concat(parts, ".")
        end
      end
    elseif block.t == "Figure" then
      fig = fig + 1
      if block.identifier ~= "" then
        numbers[block.identifier] = label(chapter) .. "." .. fig
      end
    elseif block.t == "Table" then
      tbl = tbl + 1
      if block.identifier ~= "" then
        numbers[block.identifier] = label(chapter) .. "." .. tbl
      end
    end
  end
end

local function Meta(meta)
  if meta.target then
    target = pandoc.utils.stringify(meta.target)
  end
  if meta.chapters then
    chapters = tonumber(pandoc.utils.stringify(meta.chapters))
  end
end

local function Span(el)
  if not el.classes:includes("index") then
    return nil
  end
  if target ~= "typst" then
    return el.content
  end
  local term = el.attributes.term or pandoc.utils.stringify(el.content)
  local args = {}
  for part in term:gmatch("[^,]+") do
    args[#args + 1] = typst_string((part:gsub("^%s+", ""):gsub("%s+$", "")))
  end
  local out = pandoc.List(el.content)
  out:insert(pandoc.RawInline("typst", "#index(" .. table.concat(args, ", ") .. ")"))
  return out
end

local function Cite(el)
  local id = el.citations[1].id
  if not is_ref(id) then
    return nil
  end
  if target == "typst" then
    return pandoc.RawInline("typst", "#ref(<" .. id .. ">, supplement: none)")
  end
  local n = numbers[id]
  if not n then
    io.stderr:write("book.lua: no figure, table or section named " .. id .. "\n")
    os.exit(1)
  end
  return pandoc.Link(n, "#" .. id)
end

local function Figure(el)
  local image
  pandoc.walk_block(el, {
    Image = function(img)
      image = image or img
    end,
  })
  if not image then
    return nil
  end
  local caption = pandoc.utils.blocks_to_inlines(el.caption.long)
  if target == "typst" then
    local alt = image.attributes.alt or pandoc.utils.stringify(caption)
    local src = image.src:match("^/") and image.src or ("/" .. image.src)
    local code = "#book-figure(" .. typst_string(src) .. ", alt: " .. typst_string(alt)
      .. ", caption: [" .. typst_inlines(caption) .. "])"
    if el.identifier ~= "" then
      code = code .. " <" .. el.identifier .. ">"
    end
    return pandoc.RawBlock("typst", code)
  end
  local n = numbers[el.identifier]
  if n then
    local long = pandoc.List({ pandoc.Strong({ pandoc.Str("Figure " .. n .. ".") }), pandoc.Space() })
    long:extend(caption)
    el.caption.long = { pandoc.Plain(long) }
  end
  return el
end

local function Table(el)
  if target == "typst" then
    return nil
  end
  local n = numbers[el.identifier]
  if n then
    local caption = pandoc.utils.blocks_to_inlines(el.caption.long)
    local long = pandoc.List({ pandoc.Strong({ pandoc.Str("Table " .. n .. ".") }), pandoc.Space() })
    long:extend(caption)
    el.caption.long = { pandoc.Plain(long) }
  end
  return el
end

return {
  { Meta = Meta },
  {
    Pandoc = function(doc)
      if target ~= "typst" then
        number_all(doc)
      end
      return doc
    end,
  },
  { Span = Span, Cite = Cite, Figure = Figure, Table = Table },
}
