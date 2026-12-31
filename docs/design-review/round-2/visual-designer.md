> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the Visual / UI design report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# Visual / UI design review, round 2: EverQuest Patch Archive

Reviewer: visual / UI designer (prefix VIS-). Date: December 31, 2026. Server: http://127.0.0.2:8765 (development copy
of the database; any counts quoted are dev-copy observations). Method: the 54 brief screenshots, extra tall and
scrolled captures (prefixed `vis-` in (review scratch files, not kept)), and computed-style measurements with the WebDriver BiDi driver
at 1440, 1024, 768, 390 and 320 px. I computed contrast ratios from the computed colours, compositing backgrounds as
WCAG requires. My scratch files and job scripts are in (review scratch files, not kept).

## Overall assessment

The archive looks much better than in round 1. The front page is short and scannable. The year, topic and source
pages are clean single tables, and they stack well on phones. The release line on the 1999 page is the best new piece
of visual design in the app. Line selection, the dagger notes and the citation box hang together. Colour contrast is
still strong almost everywhere: body text 17.4:1, gold headings 11.05:1, gold links 8.99:1, and the faintest text
(line numbers) 4.83:1. No page scrolls sideways at 390, 768 or 1440 px (scrollWidth equals the viewport on all 22
pages measured).

What's left is mostly **consistency between pages**, and the owner's observation is the clearest case of it.

- **The owner's width problem is confirmed, and it's wider than one page.** The patch pages use five content widths
  at 1440 px (900, 1000, 1100, 1320 and 1380 px) and three page surfaces. Going from the front page to a search
  changes the width from 1000 to 1320 px, the card fill from flat to gradient, and the layout of the form itself (VIS-1).
- **Two new elements fail contrast or link marking:**
  - the "posted"/"went live" tag on the active sidebar item is 1.02:1 (VIS-2);
  - the new header summary's "Sources and notes" link has no underline, which brings back the round 1 problem that
    B15 fixed (VIS-3).
- **The listing tables' columns jump** from one month's table to the next, by up to 192 px (VIS-4).
- **The search-results page is the one place that still feels like the old app:** a four-column card wall, a header
  squeezed to 89 px on phones, and dates shown twice (VIS-5, VIS-6).

Everything else is Low: polish and items already on the round 1 roadmap. In each case I say whether it's worth doing.

---

## Findings

### VIS-1: The front page and the search page are different widths and surfaces, and so are four other page types (owner-reported, confirmed)

- **Finding:** at 1440 px, `/patch/` is 1000 px wide and the same form on `/patch/?q=…` is 1320 px wide. The rest of
  the archive uses three more widths. The page surface and card fill also change between page types, so one journey
  (front page → search → message → year page) passes through four different-looking frames.
- **Location:**
  - `patch/templates/patch/front.html` (`container py-4 listing-page front-page`) and `patch/index.html`
    (`container py-4`, no width cap);
  - `includes/listing_style.html` (`.listing-page { max-width: 1000px; }`);
  - `includes/index_style.html` lines 4–14 (`.container.py-4` background `--bg-primary`; gradient `.card`);
  - `view_patch_message.html` (`container-fluid`);
  - the per-page `.topics-page`, `.coverage-page`, `.trends-page` and `.compare-page` rules;
  - `static/css/main.css` lines 131–143 (`.container` and `.container-fluid` drawn as a #2d2d2d panel).
- **Evidence:** measured content box at 1440 px (left edge, width):

  | Page | Width | Surface behind the cards | Card fill |
  |---|---|---|---|
  | `/patch/` (front) | 1000 (L220) | #0f0f0f (looks like no panel) | flat #1a1a1a, radius 8 |
  | `/patch/?q=…`, `?source=none`, `?scope=context` | **1320** (L60) | #0f0f0f | **gradient** #1a1a1a→#2d2d2d |
  | year index, year, topic, source | 1000 (L220) | **#2d2d2d panel** | flat #1a1a1a, radius 6 |
  | topics (how assigned) | **900** | #2d2d2d panel | flat, radius 6 |
  | coverage, trends | **1100** | #2d2d2d panel | flat, radius 6 |
  | message | 1380 fluid (card 896 + sidebar) | #2d2d2d panel | gradient, radius 8 |
  | compare | 1380 | #2d2d2d panel | flat, radius 6 |

  The search form's own layout reflows between the front page and a search (see `front-1440.png` and
  `search-1440.png`):
  - the input grows from 940 to 1260 px;
  - the help line goes from two lines to one;
  - the Search button moves from x 887–1190 to x 941–1350;
  - the 430-character collection paragraph goes from about 120 to about 170 characters per line.

  Front-page card headings also sit 42 px below the card's top edge, against 18 px for "Search Results" (see VIS-10).
  At 768 px the shift is smaller (L16/W736 on the front page, L24/W720 on search) but still there.
- **User impact:** the first thing every searcher sees is the page jumping wider, with the Search button they just
  pressed somewhere else. Lines of 170 characters are hard to read. Moving between the front page, a year page and a
  message also changes the background, which makes the archive look stitched together from separate apps. The
  front-to-year-page switch from black to a grey panel is the most visible case.
- **Severity:** Medium
- **Recommendation:** define one page shell in `static/css/patch.css` and use it on every patch page:
  - **Width tokens:** one width for single-column pages (front, search results, years, year, topic, source, topics,
    coverage, trends). 1000 px fits all of them: the coverage grid's 14 columns fit at 1000, and the search cards
    would become three columns. A wide variant for the two pages that need two columns: the message page with its
    sidebar, and compare.
  - **One surface and one card:** pick either the #2d2d2d panel or no panel, and use one card fill and radius.
  - **Drop the per-page overrides:** in `index_style.html`, remove the `.container.py-4` background and the gradient
    `.card` rules, so the search page draws the same frame as the front page.

  This is the C19 "patch design system" from round 1, scoped to the one thing visitors notice.
- **Confidence:** High (measured on 22 URLs at three widths).
- **Kind:** Defect

### VIS-2: The "posted" / "went live" tag is invisible on the active sidebar item (1.02:1)

- **Finding:** in the message page's year sidebar, the current message's item is gold (#fcc721). Its date-basis tag
  keeps its normal colour, #ccc, so it sits #ccc on #fcc721.
- **Location:**
  - `view_patch_message.html` lines 292–301 (`.list-group-item.active` recolours only `time`, not `.date-basis`);
  - `static/css/patch.css`, `.date-basis` (`color: var(--text-secondary)`).
- **Evidence:** measured on `/patch/view/2000-05-31-1`: `.date-basis` inside `.list-group-item.active` is
  rgb(204,204,204) on rgb(252,199,33), 11.5 px, **1.02:1**. You can see it in `context-1440.png`: the "posted" box on
  "May 31, 2000" in the sidebar is an empty outline. This affects every message with a known date basis (18 on the
  dev copy) whenever it is the active item, which is always the case on its own page.
- **User impact:** the one place the date basis appears in the sidebar can't be read. This fails WCAG 1.4.3. The header
  states it in words ("Dated the day the message was posted."), so no information is lost, but the tag looks broken.
- **Severity:** Medium
- **Recommendation:** add `.list-group-item.active .date-basis { color: var(--bg-dark); border-color: rgba(0,0,0,.45); }`.
  Black on gold is 13.3:1, the same as the item's own text.
- **Confidence:** High
- **Kind:** Defect

### VIS-3: Regression of B15: the new header summary's link is marked by colour alone

- **Finding:** in the provenance summary line ("Earliest copy found: **Usenet: alt.games.everquest** · 3 other copies ·
  notes · Sources and notes"), "Sources and notes" is gold with no underline, sitting in white text. The same goes
  for "All messages from 1999 · This date in the timeline" and "How topics are assigned" in the header.
- **Location:**
  - `view_patch_message.html` lines 487–490 and 509–520 (links in a `<div>` and a `<p>` inside `<header>`, in a card
    whose styles override patch.css);
  - `static/css/patch.css` lines 13–20, which underline `.container p a`, but `.provenance-summary a` computes as
    `text-decoration: none`.
- **Evidence:** computed on `/patch/view/1999-10-28-1`: `.provenance-summary a` is rgb(212,184,102), with
  `text-decoration-line: none`. Against the surrounding #fff text that is **1.94:1**, below the 3:1 that WCAG 1.4.1's
  technique needs when colour is the only cue. Round 1's B15 fixed exactly this ("one link colour, underlined in
  text"). The summary line is new since then, so it's a regression in a new element. The "Sources and notes" section
  further down does underline its links (`vis-prov-1440.png`), so the header is the odd one out.
- **User impact:** "Sources and notes" is the main way into the provenance from the header, and it reads as plain gold
  text. It also contradicts the rule the rest of the patch pages follow.
- **Severity:** Medium
- **Recommendation:** underline links inside the header the same way patch.css does elsewhere: add `header a`, or the
  `.provenance-summary a` selector, to the patch.css rule. Leave the topic badges as badges.
- **Confidence:** High
- **Kind:** Defect (regression)

### VIS-4: Table columns jump sideways between consecutive tables on year, topic and source pages

- **Finding:** each month (on year pages) or year (on topic and source pages) is its own `<table>` with automatic
  layout, so each table sizes its columns to its own content. Title, Type and "Earliest copy found" start at a
  different x in every section.
- **Location:** `includes/listing_table.html`, and `.listing-table` in `includes/listing_style.html` (no
  `table-layout`, no column widths).
- **Evidence:** column start x at 1440 px, from the smallest to the largest across one page's tables:

  | Page | Tables | Title | Type | Earliest copy found |
  |---|---|---|---|---|
  | `/patch/year/1999/` | 12 | 406–537 (131 px) | 706–898 (**192 px**) | 824–1004 (180 px) |
  | `/patch/year/2010/` | 12 | 444–501 | 727–840 | 860–944 |
  | `/patch/topic/spells/` | 29 | 373–533 (160 px) | 742–913 (171 px) | 841–1015 (174 px) |
  | `/patch/source/eqic-net/` | 2 | 373–435 | 772–868 | 956–1041 |

  It's visible in `vis-release-1440.png`: the February, March and April 1999 tables start their Title column at
  x 418, 502 and 549.
- **User impact:** these pages are where researchers scan down a year to see what changed. When the columns shift at
  every month heading, the eye has to find each column again, and Type and Source can't be read as a continuous column
  across the year.
- **Severity:** Medium
- **Recommendation:** set `table-layout: fixed` on `.listing-table:not(.counts-table)`, with fixed column widths
  through `<colgroup>` or `th` widths, for example Date 9.5rem, Type 7rem, Source 30%, and Title taking the rest.
  The phone layout (rows stacked below 576 px) doesn't change.
- **Confidence:** High
- **Kind:** Defect

### VIS-5: On phones, the search-results heading is squeezed into an 89 px column

- **Finding:** the results header row is `d-flex justify-content-between` and never wraps. The download group and
  "Clear search" keep their width, and the heading and count shrink to a sliver.
- **Location:** `patch/index.html` lines 18–44 (the `.d-flex` row with `.results-actions`).
- **Evidence:** measured on `/patch/?q=feign+death`: the h2 is **89 px wide and 96 px tall at 390** ("Search / Results /
  "feign / death"", four lines) and **69 px at 320**. "23 patch history messages found" also takes four lines. See
  `vis/crop-res390.png`. At 768 the h2 still wraps to two lines (261 px).
- **User impact:** the line that confirms what was searched and how many matched is the hardest thing on the page to
  read on a phone. It also pushes the first result further down: it starts at y = 1573 at 390 px, almost two screens
  in.
- **Severity:** Medium
- **Recommendation:** let the row wrap (`flex-wrap: wrap; gap`) and, below 576 px, put the actions on their own line
  under the heading. "Download these results" can lose its label on phones; the CSV/JSON buttons speak for
  themselves.
- **Confidence:** High
- **Kind:** Defect

### VIS-6: Search results are a four-column card wall, unlike every other list in the archive

- **Finding:** search and filter results default to a four-column grid of cards. Every other list on the site is a
  table: the front page's latest 20, and every year, topic and source page. Each card repeats its date: the title
  (the message's header) and the meta line underneath both say "November 22, 2011". The excerpt is 12 px, #999.
- **Location:** `patch/index.html` lines 56–85 (`.patch-grid` cards); `includes/index_style.html`
  (`.patch-preview-text` 0.75rem).
- **Evidence:**
  - **Reading order:** `vis-search-tall-1440.png` shows 23 results in a 4×6 grid, sorted "Newest first". Time runs
    left to right and then wraps, so 2020 → 2019 → 2017 → 2016 is the first row, and the 2011 result starts the
    second.
  - **Repeated dates:** 11 of the 23 cards have a date-only title, and their meta line repeats it word for word
    (e.g. "December 9, 2008 / December 9, 2008").
  - **Ragged rows:** card heights in a row differ by up to 19 px.
  - **Excerpt:** #999 at 12 px is 5.4:1 on the card. That passes AA, but it's the smallest body text on the site, and
    it carries the matched words.
  - **Inconsistency:** the front page's latest 20, one click earlier, use the listing table.
- **User impact:** "When did Feign Death change?" is a chronological question, and a Z-ordered grid makes the timeline
  hard to follow. Moving from the front page (table) to results (cards) adds a second visual language for the same
  kind of row.
- **Severity:** Medium
- **Recommendation:** make the List view the default, and draw it like a listing table row: date and type in the
  muted line, title as the link, and the excerpt below at 0.875 rem or more. Only show the meta date when the title
  doesn't already start with the same date (the title is the original header and stays as written; the meta line is
  a site label). Cards can stay as the alternative, at three columns inside the 1000 px shell from VIS-1. There is
  already a Cards/List switch, so this is a default and a style change, not a new feature.
- **Confidence:** Medium (the readability claim is reasoned from reading order, not from a user test)
- **Kind:** UX problem

### VIS-7: The plain-text reader on phones is still 26 characters wide (18 at 320 px); still open from round 1 (C14)

- **Finding:** three nested frames (the `container-fluid` panel, the card body, and the `pre` with `p-3` and a gutter)
  take about 110 px of a 390 px screen before the text starts.
- **Location:** `view_patch_message.html` (`container-fluid py-4` → `.card-body` → `pre.p-3`; `.pl-line` padding
  `calc(1rem + var(--pl-gutter))`).
- **Evidence:** measured on `/patch/view/2014-02-19-1`:

  | Viewport | `pre` left | Text column | Characters per line |
  |---|---|---|---|
  | 1440 | 118 | 801 px | 92 |
  | 768 | 50 | 609 px | 70 |
  | 390 | 50 | 231 px | **26** |
  | 320 | 50 | 161 px | **18** (round 1 measured 186 px) |

  `vis-lines-390.png` shows a single sentence ("Kedge Keep has been enhanced…") wrapping across 11 lines.
- **User impact:** the message text is what the archive exists for. At 26 characters per line, every patch-note line
  of 60–80 characters wraps three times, the lines lose their shape, and the line numbers become hard to match to
  their lines.
- **Severity:** Medium
- **Recommendation:** below 576 px, take the padding off the outer panel and the card body (or remove the panel), and
  reduce `pre` to `p-2`. That gives about 300 px of text at 390. Keep the gutter; it is what makes line links work.
- **Confidence:** High
- **Kind:** UX problem (persisting)

### VIS-8: The note dagger sits flush against the message text, so it reads as part of the original line

- **Finding:** the dagger is gold, bold, in the same monospace and on the same baseline as the text, and it ends
  exactly where the text begins. Line 14 of 1999-10-28-1 reads "†- If the "Misses" chat filter…".
- **Location:** `view_patch_message.html` lines 139–145: `.pl-note` `left: digits·1ch + 1.95rem; width: 0.65rem`,
  which ends at digits·1ch + 2.6rem, the exact x where `.pl-line` text starts (`1rem + gutter` = digits·1ch + 2.6rem).
- **Evidence:** zero gap by the CSS arithmetic; see the zoomed crop `vis/crop-dagger.png` and `vis-lines-390.png`. It
  isn't copied with the text (`user-select: none`), so this is only a visual problem.
- **User impact:** the owner's rule is that a message's text stays pristine. A site mark that looks like the message's
  own first character weakens the reader's trust that what they see is what was posted. 28 notes are affected (dev
  copy).
- **Severity:** Low
- **Recommendation:** move the dagger to the left of the line number, or widen the gutter by about 0.5 rem whenever a
  message has line notes, so there is clear space between the mark and the text. Its gold colour then marks it as
  site furniture, like the selection edge.
- **Confidence:** High
- **Kind:** UX problem

### VIS-9: Count tables put left-aligned headers over right-aligned numbers and spread four short columns across 940 px

- **Finding:** on the front page's "By year" table and on `/patch/year/`, the "Patch history", "Context" and "Messages"
  headers are left-aligned while their numbers are right-aligned at the far edge of each column.
- **Location:** `includes/listing_style.html`: `.listing-table td.count { text-align: right; }` matches the cells
  only, but the template gives the header class `count` too (`<th class="count">`, `front.html` and `years.html`).
- **Evidence:** on `/patch/year/` at 1440, the "Patch history" header spans x 416–729 starting at 428, and "36"
  ends at 717. "Messages" starts at 954, and its numbers end at 1178. On `/patch/year/` the year labels and their
  first count are about 300 px apart. The topics page shows the right way to do it: its "Messages" header is
  right-aligned.
- **User impact:** each number sits under nothing in particular, and tracking a row from "2004" to its counts across
  300 px of empty space is error-prone.
- **Severity:** Low
- **Recommendation:** change the selector to `.listing-table .count`. Optionally cap the counts table's width (about
  32 rem) on `/patch/year/`, so the numbers sit near their years.
- **Confidence:** High
- **Kind:** Defect

### VIS-10: Front-page card headings have an extra 24 px of top space

- **Finding:** `.listing-page h2 { margin: 1.5rem 0 0.5rem }` was written for headings between tables. On the front
  page it applies to the first heading inside each card, so "By year", "By topic", "By source", "More" and "The latest
  20 messages" all float 24 px below where their card's padding would put them.
- **Location:** `includes/listing_style.html` line 9; `front.html` (`h2.h5` as the first child of `.card-body`).
- **Evidence:** "By year" is 42 px below its card's top edge. "Search Results" on the results page is 18 px below.
  The gap is visible in `front-1440.png` and `front-768.png` as an empty band at the top of each card.
- **User impact:** small, but it makes the front page's cards look half-empty at the top, and inconsistent with the
  search card above them.
- **Severity:** Low
- **Recommendation:** `.card-body > h2:first-child { margin-top: 0; }` in patch.css.
- **Confidence:** High
- **Kind:** Defect

### VIS-11: The message header is now eight centred lines before the text; still open from round 1 (C9)

- **Finding:** the header gained the summary line, so it now has eight centred lines before the plain text:
  1. title;
  2. collection and type;
  3. date with "header says";
  4. year and timeline links;
  5. date-basis sentence;
  6. earliest copy;
  7. expansion badge;
  8. topics.

  Then come "Cite this message", the tabs and the hint. On many messages the date appears three times: the title
  "October 28, 1999 7:00am", the date line "October 28, 1999 · header says 7:00am", and the sidebar item "October 28,
  1999 7:00am / Oct 28, 1999 · header says 7:00am".
- **Location:** `view_patch_message.html` lines 462–543; sidebar list items.
- **Evidence:** the header block is 276 px tall at 1440 and 421 px at 390. The first line of message text is at
  y = 633 at 1440, and at y = 825 of an 844 px phone screen, so a phone visitor sees no message text in the first
  screen (`message-390.png`).
- **User impact:** the provenance content is right, and is what historians need. The cost is layout: eight
  centre-aligned lines of mixed sizes and colours make it hard to find the one fact you came for.
- **Severity:** Low (the content is correct; this is arrangement)
- **Recommendation:** keep the title centred, and set the metadata as a compact left-aligned two-column list (Date,
  Collection, Earliest copy, Topics). That is round 1's rec 13. Drop the second date line's repeated date when the
  title already gives it, and keep "header says 7:00am" only where the title doesn't show the time. In the sidebar,
  show the abbreviated date only when the title isn't itself the date. No original text changes; these are site
  labels.
- **Confidence:** Medium
- **Kind:** UX problem (persisting)

### VIS-12: The 430-character collection definition is printed above the content on every search and listing page

- **Finding:** the paragraph defining patch history, context, change notices and developer posts appears:
  - in the search form on the front page and on every results page;
  - on every year, topic and source page;
  - and, shortened, in the front page's "By year" card and on coverage.

  It is in the same colour as the content (white, 17.4:1).
- **Location:** `includes/search_form.html` lines 79–84; `listing.html`; `coverage.html`.
- **Evidence:**
  - On `/patch/year/1999/` at 1440, the first table row starts at y = 627. Above it are the h1, the count line, a
    four-line definition, the Hide context button, a two-line date key, the year links and two lines of month links.
  - On the results page the definition runs about 170 characters per line, three lines.
  - On phones it adds about 150 px (`vis-search-tall-390.png`).
- **User impact:** a returning researcher reads the same paragraph on every page, and it competes with the h1 and the
  count line for attention. Round 1 raised the repetition (HCI-10, C8). It is still there, though the wording is now
  consistent.
- **Severity:** Low
- **Recommendation:** keep the full definition on one page (the year index or a short "About the collections"
  section), and on other pages show one muted line: "Patch history: patches, hotfixes, change notices. Context: news,
  press releases, developer posts. [What these mean]". Or put the full text in a `<details>`. The wording stays
  verified; only its placement changes.
- **Confidence:** Medium
- **Kind:** UX problem (persisting)

### VIS-13: The heading of a filtered results page doesn't say what it shows

- **Finding:** a list refined without search words (for example `/patch/?source=none`) is headed "Search Results" and
  "131 patch history messages found". The refinement shows only as the selected value of the Source dropdown, 400 px
  above.
- **Location:** `patch/index.html` lines 20–24; `active_source` and `active_tag` are passed to the template but used
  only in `search_form.html`'s `<option selected>`.
- **Evidence:** `filtered-1440.png`. The copy filter does get a sentence ("Searching only messages with a copy at …"),
  so the pattern exists but isn't applied to source, translated or topic.
- **User impact:** the heading is the page's anchor, and here it hides the one thing that defines the list. A visitor
  who arrives from a link (the coverage page, or "No source yet" on a message) can't tell what they are looking at
  without reading the form.
- **Severity:** Low
- **Recommendation:** name the refinement in the heading or the count line: "131 patch history messages with no
  source yet". Add the same removable "·"-separated filter line the copy filter already uses.
- **Confidence:** High
- **Kind:** UX problem

### VIS-14: Leftover off-palette blues on the message page

- **Finding:**
  - "Cite this message" is #8aa3ff (`--link-color`). It's the only blue text on a page where every other link is
    gold #d4b866.
  - Topic badges are #d4b866 on a navy fill, rgba(40,80,120,.3), with a navy border.
  - The Trends chart line is bright blue.
- **Location:** `view_patch_message.html` line 231 (`.cite-box summary`) and line 379 (`.badge-tag`);
  `trends.html` (chart colour).
- **Evidence:** `.cite-box summary` computes as rgb(138,163,255) on #1a1a1a. Its contrast is 7.26:1, which is
  fine; the problem is colour, not contrast. See `message-1440.png`: the blue toggle sits just below the gold header
  links. Round 1 (VIS-6, B15) set one link colour for the patch pages.
- **User impact:** blue reads as "a different kind of link". On a page whose whole palette is gold and grey, the cite
  toggle looks as if it belongs to another site. The navy badges are a milder case.
- **Severity:** Low
- **Recommendation:** style the cite toggle like the other disclosure controls (gold #d4b866 with the ▸ marker), and
  give the topic badges the same neutral brown fill as the expansion and type badges. The chart line can stay blue if
  the owner likes it (Preference), since it is a data colour, not a link.
- **Confidence:** High for the cite toggle; the badge colour is a Preference.
- **Kind:** Defect (cite toggle) / Preference (badges, chart)

### VIS-15: Small type sizes and component variants have multiplied; still open from round 1 (C19, VIS-17)

- **Finding:** the patch pages use 15 font sizes, seven of them between 11.2 and 13.6 px. Components that mean the same
  thing are drawn differently.
- **Location:** inline `<style>` blocks in `index_style.html`, `listing_style.html` and `view_patch_message.html`;
  `trends.html`, `compare.html`, `coverage.html`.
- **Evidence:**
  - **Sizes:** computed sizes of text-bearing elements on five pages are 11.2, 11.5, 11.9, 12, 12.25, 12.6, 12.8,
    13.6, 14, 14.4, 14.7, 16, 16.8, 20 and 24 px.
  - **Buttons:** the primary button is a gradient on search ("Search") and flat gold on trends ("Show trends").
  - **Card radius:** 8 px on the front, search and message pages; 6 px on listing, coverage and trends.
  - **Section headings:** "Search Results" is 20 px, other section headings 16.8 px, and the message page's "Sources
    and notes" 13.6 px.
  - **Message navigation:** Previous, Index and Next are 301, 287 and 272 px wide.
  - **Compare:** at 390 px, the segmented control wraps into a stacked box (`compare-390.png`).
- **User impact:** none of these stops anyone on its own. Together they are why the archive reads as several pages
  built at different times. "Sources and notes" being smaller than the body text under it matters most, because the
  header now sends readers there.
- **Severity:** Low
- **Recommendation:** when VIS-1's shell goes into patch.css, add a five-step type scale (0.8, 0.875, 1, 1.125 and
  1.5 rem), one primary button, one card radius, and one section-heading size. "Sources and notes" should get at
  least the section-heading size. Do it as pages are touched, not as a big restyle (round 1, section 10).
- **Confidence:** High
- **Kind:** Opportunity

### VIS-16: The Formatted tab sits first although Plain Text is the open tab (evidence for the deferred decision)

- **Finding:** the tab row reads "Formatted | **Plain Text**", with the second tab active on every message.
- **Location:** `view_patch_message.html` lines 566–586.
- **Evidence:** in `message-1440.png` and every other message screenshot, the active (gold) tab is the right-hand one.
  Visually that reads as "you have switched away from the main view". Round 1 quick win 2 ("Plain Text tab first")
  isn't done.
- **User impact:** small. It implies that Formatted is the primary rendering, when Plain Text is the citable, pristine
  one, and the only one with line links and notes.
- **Severity:** Low
- **Recommendation:** whatever is decided about keeping the tab, put Plain Text first. If Formatted is kept, it's the
  secondary tab. This is evidence for the deferred decision, not a proposal to remove the tab.
- **Confidence:** High
- **Kind:** UX problem

### VIS-17: The navbar's "Patch Archive" item has no current-page state

- **Finding:** on every patch page, "Patch Archive" in the navbar looks exactly like "Wiki", so there is no "you are
  here" cue.
- **Location:** `templates/includes/navbar.html` lines 274–277 (plain `nav-link`, no `active` or `aria-current`).
- **Evidence:** every 1440 screenshot. main.css already styles `.nav-pills .nav-link.active` and
  `[aria-current="page"]` elsewhere (lines 1182 and 1481).
- **User impact:** minor. With archive mode rejected, the navbar is the only place that shows the patch archive as a
  section of the larger site, so marking it helps orientation. This is not a re-proposal of archive mode: nothing is
  hidden.
- **Severity:** Low
- **Recommendation:** add `active` and `aria-current="page"` when the request is under `/patch/` (a template check on
  `request.resolver_match.namespace == 'patch'`), with a gold underline or text colour.
- **Confidence:** High
- **Kind:** Opportunity

---

## Works well; leave as is

- **The release line on `/patch/year/1999/`:** gold rules above and below, a bg-tertiary fill, a bold gold date and a
  muted source line. It reads clearly at 1440 and as a boxed note at 390 (`vis-release-*.png`).
- **The phone layout of listing tables:** title first, with date, type and source in a muted second line. Context
  rows keep their 3 px edge. Nothing overflows.
- **Line selection:** a 3 px gold edge on a #48412b band, with the number turned gold; the text keeps 13.8:1. The copy
  button appears in the gutter.
- **The citation box:** two labelled fields with copy buttons, and the note lines on a gold left rule when the selection
  includes them (`vis-cite-open-1440.png`).
- **Context marking in lists:** an italic "Context · News" label, muted text and a 3 px border edge. It sets context
  apart without shouting.
- **The date-basis tags in lists:** small and outlined, 10.8–11.9:1 on dark backgrounds, with a key line. Only the
  gold sidebar case (VIS-2) needs a fix.
- **The coverage heat map:** with its legend added, the gold scale reads well and the month cells link to the year
  pages.
- **The topics page:** a table with keyword chips and right-aligned counts, the model the count tables in VIS-9 should
  follow.
- **Colour contrast overall:** body text 17.4:1, gold headings 11.05:1, gold links 8.99:1, secondary text 10.8–11.9:1,
  and the lowest (line numbers) 4.83:1. Don't change the palette.
- **The display typeface:** Menuetto for titles is the owner's decision (T9). I haven't re-proposed it. It renders
  consistently at 24 px on every patch h1.
- **No horizontal scrolling:** none at 390, 768 or 1440 on any of the 22 URLs measured.

## Not measured

- **The Formatted tab's current spacing:** my capture job hung. Round 1's measurements (VIS-10) are the latest.
- **Focus rings:** headless Firefox doesn't draw them.
