---
name: pptx-design-system
description: Design system for the PowerPoint decks in this repo (HUST template, Quicksand font, red/orange palette, airy layout, SVG Repo icons). Use when creating, editing or reviewing .pptx slides, picking fonts, spacing or icons, or adding slides to the M0/M1 decks.
---

# PowerPoint design system (HUST template, Quicksand)

Rules distilled from `Documents/EE6423_M1_MiniProposal_D203S.pptx` and `M0/EE6423_M0_MoTaBaiToan_Slide.pptx`. A new slide must look like it belongs to the same deck. **Edit existing slides by keeping the formatting of the objects already on them**; don't rebuild from a blank slide (see "Workflow").

## 1. Foundations

- 16:9, 12192000 x 6858000 EMU (13.33 x 7.5 in). All measures below are EMU; 914400 EMU = 1 inch.
- HUST template: the red band at the top, the amber rule, the logo and the red line at the bottom are **drawn by the layout**. Don't redraw or cover them. Layouts in use: `Section Header` (content slides), `Title and Content` (cover), `Content with Caption` (agenda, thank-you).
- One main idea per slide. Slide titles are numbered section names in capitals, e.g. `1. BÀI TOÁN`, `2. NGUỒN BẤT ĐỊNH`. The slide text itself is Vietnamese, with English terms added where needed.

## 2. Typography (key point)

**Use Quicksand only, for both headers and body text.** The file's theme fonts are Calibri/Lato, so **set `latin typeface="Quicksand"` on every run**, otherwise newly added text falls back to Lato/Calibri. No second font, no italics, no underline.

| Role | Size | Style | Colour |
|---|---|---|---|
| Slide title (placeholder) | 28 pt | bold | white, on the red band (from the layout) |
| Sub-title / text-block header | 20 pt | **bold** | red `C00000` |
| Body, bullets | 20 pt | regular | default black |
| Table text | 18 pt | label column bold, rest regular | black |
| Highlighted formula | 24 pt | bold | black |
| Caption under a figure/table | 16 pt | regular, centred | navy `031739` |
| Diagram labels (text in boxes, arrow labels) | 14 pt | box text bold; arrow labels regular navy | noise label red |
| Cover | 40 pt (title), 28 pt (details) | from the layout | red |

Companion rules:
- Hierarchy comes from **bold + red** (block headers) and **size**. Don't introduce other colours for emphasis.
- Bullets are a dash `-` with a 342900 hanging indent and 150% line spacing.
- Subscripts/superscripts (fₛ, Aₘ, x²) use the run's `baseline` attribute (`-25000` subscript, `30000` superscript). No Unicode subscript characters and no equation objects. Type Greek letters (ω, Φ, ρ, σ, π) directly, Quicksand has them. Avoid combining marks such as x̂.

## 3. Airy layout (key point)

Principle: **every object gets room to breathe**. Never put components against each other; cut words rather than shrink the text.

**Margins and content area**
- Left margin of text blocks: 411480 (0.45 in). Right margin >= 350520. Tables are centred with 722376 on both sides.
- Content area: from y = 868680 (below the red band) down to y <= 6200000. The footer starts at about 6490000, so leave roughly 0.3 in free above it.
- Minimum gap between any two components: **0.15 in (137160)**; between two columns: **0.30 in (274320)**.

**Text blocks**
- 150% line spacing at 20 pt. At most ~9 lines per block, header included.
- Two columns side by side: **one header + 3 bullets** each, every bullet fitting on **one line** (about 40-44 characters in a ~6 in column). If a bullet is longer, cut the idea rather than letting it wrap.
- No more than 2 text blocks + 1 figure/table per slide.

**Tables**
- Width 10744200 at x = 722376, y = 1371600. Row height 457200 (0.5 in). At most 6 rows including the header; more than that, split into slides (1/2, 2/2).
- First column bold, description cells one line (about 55-60 characters). Style `Medium Style 2 - Accent 2` (orange `ED7D31` header row, light banded rows).
- Caption under a table at least 0.1 in below it.

**Figures and charts**
- Right half: x about 6263640, width about 5577840, 274320 away from the left text block. Charts have no border, light grey gridlines `D9D9D9`, grey axes `A6A6A6`, Quicksand 14 pt, lines about 1.75 pt, colours from the table below.
- Caption 16 pt navy, centred, 0.1-0.15 in below the figure.

**Colours**

| Use | Code |
|---|---|
| Main accent (block headers, primary series) | `C00000` |
| Captions, labels | `031739` |
| Tables, secondary series | `ED7D31` |
| Third series, axes | `595959`, `A6A6A6`, `D9D9D9` |
| Fifth series in multi-channel charts | `FFC000` |

**Layout recipes already in use** (x, y, width):
- *Text left + figure/chart right:* text (411480, 868680, 5577840); figure (6263640, ~1325880, 5577840); caption under the figure.
- *Table:* sub-title (312162, 730678); table (722376, 1371600, 10744200).
- *Block diagram + two text columns:* boxes 1920240 x 594360 at y = 2331720, x = 548640 / 3611880 / 6675120 / 9738360 (1143000-long arrows between them); icons above the boxes; two text columns at y = 3886200 (x = 411480 and x = 6355080).
- *Formula + bullets + chart:* 24 pt formula at y = 1371600; bullets from y = 1965960; chart on the right.

## 4. Icons (key point)

**Source: SVG Repo (svgrepo.com).** The SVG files in the deck carry the header "Uploaded to: SVG Repo". The five icons in use, named after their files: `man-sensor` (person in front of a sensor), `sinusoid` (sine wave), `chip` (microcontroller), `laptop` (digital processing), `power-plug` (mains noise).

**Characteristics to keep when choosing a new icon**
- **A single colour**: black `#000000` or dark grey `#323232`. No gradients, no other colours, no text inside the icon.
- **Simple shapes with thick strokes** and round caps. Two styles are in use: *solid glyph* (person, plug) or *thick outline on a 10% light-grey fill* (chip, laptop). Icons side by side should share a style, or mix the two as the current diagram does.
- **Literal symbols** of the concept (person, wave, chip, laptop, plug), readable without a caption.
- Square 1:1. SVG source 800 x 800 (viewBox 24, 48, 76 or 20), PNG fallback 512 x 512.

**Placement**
- Displayed at 0.7-1 in (640080-914400 EMU). For icons with a lot of white margin use a larger frame (the person is 1325880) so the visible glyph is about 0.8 in.
- Place it **directly above its box, centred horizontally**, about **0.15 in (137160)** from the box. A secondary icon (plug = noise) goes below the arrow it acts on, with a 14 pt red label.
- Alt text is the file name, e.g. `chip.png`.
- Store it the way PowerPoint stores SVG icons: a PNG picture plus an `svgBlip` extension, so it stays sharp when scaled. Use `add_icon` in `scripts/pptx_helpers.py`.

**Choosing a new icon**
1. Search svgrepo.com with English keywords (`chip`, `laptop`, `sensor`, ...) and filter for monochrome sets.
2. **Check the licence of each icon** on its page (SVG Repo hosts CC0, MIT, CC BY and other licences depending on the author). If attribution is required, credit it on the references slide. The licences of the five existing icons have not been verified; check them before submitting.
3. Download the SVG, export a 512 x 512 PNG with a transparent background, and place both with `add_icon`.

## 5. Workflow

- **Prefer cloning an existing slide** (`clone_slide`) and replacing its content (`fill`, `text`, `set_table`): font, size, colour, line spacing and icons are inherited. Don't create new text boxes with python-pptx defaults.
- `scripts/pptx_helpers.py` provides `fill` (text block), `text` (single line), `set_table`, `clone_slide`, `move_slide`, `delete_slide`, `add_icon`, and the design constants. It has been tested on the M1 deck.
- **Check visually.** Export the slides to PNG with PowerPoint (COM `Presentation.Export`) and look at them. If the user's PowerPoint is already running, **do not call `Quit()`**; close only your own presentation.
- A file open in PowerPoint can't be overwritten (`PermissionError`). Work on a copy, ask the user to close the file, and overwrite only if the file is unchanged since you read it (compare with `cmp`). The user may edit the deck between your turns.
- Technical content must stay consistent with M0 (`M0/EE6423_M0_MoTaBaiToan.tex`) and CLAUDE.md.

## 6. Checklist before delivering

- [ ] All text is Quicksand; block headers red bold 20 pt, body 20 pt, tables 18 pt, captions 16 pt navy.
- [ ] No text touches the footer or overlaps a figure; every block has >= 0.15 in of space from its neighbours.
- [ ] Each text column has <= 1 header + 3-4 bullets, each bullet on one line.
- [ ] Tables have <= 6 rows, first column bold.
- [ ] Icons are one family (monochrome, thick strokes), centred above their box, 0.15 in from it, with source/licence noted.
- [ ] Math uses baseline sub/superscripts; titles are numbered by section.
- [ ] Every edited slide has been exported to PNG and looked at.
