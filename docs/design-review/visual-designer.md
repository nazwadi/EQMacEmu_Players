> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# Visual / UI design review: patch app (VIS-)

Reviewer discipline: visual hierarchy, typography, spacing and layout, color and contrast, component consistency,
design-system coherence, density.

Evidence base: the 48 provided screenshots, plus my own (all in `review/shots/vis-*`): tall captures of index (1440,
390), message (1440, 390), the long 2016 message, year 1999, coverage, trends (empty and with two terms), topics,
compare, context message, search, home, and mobile tag/compare/coverage. I also rendered the 2016 message with the
Formatted tab active (`shots/vis-fmt-1440.png`, from a local copy of the page with only the tab classes swapped).
Crops are in `review/vis/`. CSS read: `static/css/main.css`, plus the inline `<style>` blocks in `index.html` (470
lines), `view_patch_message.html` (391), `trends.html` (75), `compare.html` (42), `coverage.html` (39),
`topics.html` (23) and `includes/listing_style.html` (32). Contrast ratios were computed with the WCAG formula from
the CSS hex values or from sampled pixels.

## Overall assessment

The base palette works. Body text pairs pass easily: #fff on #1a1a1a is 17:1, #ccc is 10.8:1, #999 muted is 6.1:1,
and gold #fcc721 is 11:1. The plain-text reader is the best-made part of the app: a hanging gutter so wrapped lines
stay under their own text, a clear gold-edged range highlight, and numbers that copying skips. The coverage heat map
switches to dark text on bright cells, and the trends chart labels its lines directly.

The problems are structural:

1. **The responsive layout breaks** on the pages that matter most. Listing tables overflow at 390px. A sticky year
   bar 445px tall covers more than half of a phone screen. On a phone the first patch message on /patch/ is about
   2,500px down.
2. **Global CSS written for other apps sets the patch app's look by accident.** `.card-body h1` (auth cards) is why
   message titles use the decorative Menuetto font. `.card-body h5` is why the index's main heading is grey and normal
   weight. `.card a` is why links are gold and not underlined inside cards but blue outside them. `.btn {height:38px}`
   is why small buttons have their text pushed to the top. `p {font-size:16px}` cancels the article's 1.1rem.
3. **Each template restyles the same components in its own inline `<style>`**, so cards, tags, buttons, page widths,
   year grouping and page titles look different from page to page.
4. **There is too much text before the content**, and hierarchy is weak. The collection definition is printed twice on
   /patch/, dates are repeated two or three times per item, and around 12 font sizes sit between 11px and 18px.

Severity reflects impact on the core research tasks: reading a message, finding a message by year or term, and
citing a line.

---

## High

### VIS-1: Listing tables overflow the card and the screen on phones (year, tag and source pages)
- **Location:** /patch/year/<y>/, /patch/tag/<t>/, /patch/source/<key>/ (`includes/listing_table.html`,
  `includes/listing_style.html`)
- **Evidence:** `shots/year-1999-390.png` and `vis/mobile3.png` (middle panel). At 390px the four-column table is
  wider than the card. The Source column is cut off at the right edge of the screen ("Ev…", "be…") and runs past the
  card's gold border. The Title column has wrapped dates into three lines ("January 5, / 1999 / 12:30pm"). The table
  has no `overflow-x:auto` wrapper. Coverage has one (`.month-grid-wrap, .table-scroll`), so the pattern already
  exists in the app.
- **User impact:** On a phone the source credit for every row can't be read on the pages meant for browsing. The page
  also scrolls sideways as a whole, which shifts the header and nav along with it.
- **Severity:** High
- **Recommendation:** On narrow screens, turn each row into a two-line stacked block: title as the link, then
  type · source in small text. The Date column can be dropped there because the title is the date (see VIS-18).
  Failing that, wrap the table in the existing `.table-scroll`.
- **Confidence:** High
- **Kind:** Defect

### VIS-2: The sticky year bar covers over half the phone screen, and it hides the sticky year headers on every width
- **Location:** /patch/ browse (`index.html`: `.year-nav-sticky {position:sticky; top:80px; z-index:100}`,
  `.year-group-header {position:sticky; top:140px; z-index:99}`, and in the mobile media query top:60px / 100px)
- **Evidence:**
  - **Phone (390px):** the year bar has 29 year buttons in 10 rows and measures about 445px tall
    (`vis/idx390-b.png`). Sticky at 60px, it covers roughly y=60 to 505 of the 844px viewport, under the 63px navbar.
    That leaves about 340px for cards.
  - **Desktop (1440px):** the bar has 3 rows, about 150px, and covers y=80 to 230 (`vis/idx-a.png`).
  - **Year headers:** they stick at 140px (100px on mobile), which is inside the bar's area, and their z-index is
    lower, so they are always hidden behind it. The "2026 / 23 messages" banner never actually works as a sticky
    label.
  - **Navbar overlap:** the 80px offset is 4px less than the measured 84px navbar (`--navbar-height`), so the bar
    tucks under it.
- **User impact:** Scrolling the main list on a phone shows about two cards at a time. The design meant to tell you
  which year you're in doesn't work.
- **Severity:** High
- **Recommendation:** Don't make a 29-item grid sticky. Options:
  - Keep it static at the top of the list and make each year header sticky at `var(--navbar-height)`, with a small
    "Years" jump link or dropdown inside the header.
  - Or collapse the year bar into a single horizontally scrolling row (one line, about 40px).
  - Either way, compute offsets from `--navbar-height`, which base.js already sets, not from hard-coded 80, 140, 60
    and 100.
- **Confidence:** High for the measurements. I couldn't scroll in the headless browser, so the overlap comes from the
  CSS offsets plus the measured heights.
- **Kind:** Defect

### VIS-3: Search result cards cut off the highlighted match, so 22 of 23 results show no hit
- **Location:** /patch/?q=feign+death (`index.html` `.patch-preview-text {-webkit-line-clamp:2}`)
- **Evidence:** `vis/search-a.png`, `vis/search-b.png`. The server builds the snippet with the hits wrapped in
  `<span class="search-highlight">` (e.g. "... Ranks 1-3 now consume … Falsified **Death** … to **feign** **death**"),
  but it puts 100+ characters before the first hit. The card clamps to two lines of 12px text, so the highlight falls
  in the hidden overflow. Only the 1999-11-16 card, where the hit comes first, shows the gold "Feign Death" marks.
- **User impact:** Researchers can't see why a message matched or tell close matches from passing mentions without
  opening each one. That is the main job of a search results page.
- **Severity:** High
- **Recommendation:** Start the snippet a few words before the first hit. Or let search-result cards show 3–4 lines
  and drop the clamp when `q` is present. Also consider putting the type and the number of hits on the card.
- **Confidence:** High
- **Kind:** Defect

### VIS-4: /patch/ shows no message in the first screen; the collection definition is printed twice and four control rows come before any content
- **Location:** /patch/ (`index.html`: search card, then the browse card header, view switcher, Collection pills, the
  same definition again, Topics, Source, year bar)
- **Evidence:**
  - **Desktop (`index-1440.png`):** the first viewport holds the search form, the 60-word collection definition, the
    browse heading with 5 export buttons, the Cards/Compact/Expansions switch, the Collection pills, the same
    60-word definition again, the Topics row and the Source row. The first card starts at about y=1010
    (`vis-index-tall-1440`).
  - **Phone (`vis-index-tall-390`):** the first card is at about y=2,500, three full screens down. Both copies of the
    definition are there, at 10–11 lines each.
  - **Two Collection controls with different styles:** a `<select>` in the search form and a row of pills in the
    browse card.
  - **Page weight:** the page renders every message three times, once each for cards, compact and expansions (2,799
    message links, 2.3 MB of HTML), which adds weight to an already dense page.
- **User impact:** The archive's main page reads as a form, not an archive. People coming from the navbar's "Patch
  History" link have to scroll past controls and repeated explanations to reach anything. The repeated paragraph also
  teaches people to skip text, including the accuracy notes that matter.
- **Severity:** High
- **Recommendation:**
  - Show the definition once, as a one-line summary with a "What counts as patch history?" disclosure or a link to a
    help anchor.
  - Keep one Collection control.
  - Fold Topics and Source into a single "Filter" row, or a collapsible panel on mobile.
  - Move the export and RSS buttons to the foot of the list or into a small "Download" menu.
  - Aim for the first year banner and first row of cards to appear inside 900px on desktop and around 1,000px on
    phones.
- **Confidence:** High
- **Kind:** UX problem

---

## Medium

### VIS-5: The message page's year sidebar sticks over the navbar when you scroll
- **Location:** /patch/view/<slug> right column (`view_patch_message.html`:
  `<div class="sticky-top" style="top: 1rem;">`; Bootstrap `.sticky-top` z-index 1020; main.css `.navbar` sticky,
  z-index 1000)
- **Evidence:**
  - The sidebar sticks 16px from the viewport top, but the navbar is sticky and 84px tall, and the sidebar's z-index
    (1020) is higher than the navbar's (1000).
  - `shots/message-lines-1440.png` (loaded with #L5-L9, so the page scrolls) captures the scrolled state: the
    "Patch history in 1999" heading is drawn on top of the navbar band, and the accordion starts just below it. At
    1440px the sidebar column (x=1020–1340) lines up with the navbar's search and Login buttons (x=1272–1390).
  - The template's own `nav {z-index:1025}` doesn't help: `.navbar`'s class selector outranks it.
- **User impact:** When you scroll a long message, the year list slides into and over the navbar. It can cover the
  bottom of the search and Login buttons, and the sidebar's heading collides with the site chrome.
- **Severity:** Medium
- **Recommendation:** Use `top: calc(var(--navbar-height) + 1rem)` and give the sidebar a z-index below the navbar's
  (or no z-index). The same `--navbar-height` already drives `.pl-line`'s scroll-margin.
- **Confidence:** Medium. The z-order and offset come from the CSS. The screenshot is a headless capture of the
  scrolled state, not an interactive scroll.
- **Kind:** Defect

### VIS-6: Links look different depending on which box they're in: gold with no underline in cards, blue outside, blue-teal for tags, underlined only in Source
- **Location:** main.css `.card a {color:#d4b866 !important; text-decoration:none}` against `--link-color:#8aa3ff`;
  `view_patch_message.html` `.cite-box summary` (blue), `.badge-tag` (#8ab on blue), and
  `.card .provenance a {text-decoration:underline}`; home page patch links (blue)
- **Evidence:**
  - **One message header, four link treatments (`vis/msg-title.png`):** "All messages from 1999 · This date in the
    timeline" is gold with no underline. "Cite this message" is blue. The topic chips are blue-teal boxes. "How topics
    are assigned" is gold, even though its CSS asks for `var(--link-color)`: `.card a` (0,1,1) beats `.topics-how`
    (0,1,0). The Source section's links are underlined (`vis-message-tall-1440`).
  - **Home vs app:** the home page's "This week" patch links are blue (`vis-home-tall-1440`). In the app the same
    kind of link is gold.
  - **Distinguishability:** with no underline, gold #d4b866 is 1.94:1 against white body text and only 1.21:1
    against the #ccc text used in listing and coverage paragraphs. That's well under the 3:1 needed when colour alone
    marks a link (e.g. "see about sources", "see coverage").
  - **Hover:** the hover colour (#fcc721) is 1.23:1 against the resting gold, so hover depends entirely on the
    underline that appears.
- **User impact:** People can't learn what a link looks like. In paragraphs on listing and coverage pages, links are
  hard to tell from text. Blue tag chips read as a different kind of object from the gold topic filters on /patch/,
  though they are the same thing.
- **Severity:** Medium
- **Recommendation:**
  - Pick one link token for the app: gold #d4b866 suits the theme.
  - Underline links in running text everywhere (`text-underline-offset: 2px; text-decoration-color: rgba(212,184,102,.5)`).
    Leave nav, buttons and chips without underlines.
  - Make the cite summary and the tag chips use the same gold chip style as the index topic filters.
  - Remove the `.card a !important` rule, or scope it to the apps that rely on it.
- **Confidence:** High
- **Kind:** Defect (link distinguishability) and design-system inconsistency

### VIS-7: Page-title styling comes from global rules written for login cards, so title treatment differs from page to page
- **Location:** main.css lines 2047–2056: `.card-body h1 {font-family: menuetto}` ("Specific styling for auth card
  headers") and `.card-body h5 {color: var(--text-secondary) !important; font-weight: normal !important}`
- **Evidence:**
  - **Message, year, tag, source, topics, coverage, trends and compare:** these use `<h1 class="h4">` inside
    `.card-body`, so their titles get Menuetto, gold, with letter-spacing (e.g. `vis/year-a.png`).
  - **/patch/ index:** it uses `<h5>` for both "Search EverQuest Patch History" and "EverQuest Patch History". These
    come out grey (#ccc), normal weight, in the system font (`index-1440.png`). So the app's home page has the weakest
    title of any patch page, and no h1.
  - **Section headings (h2):** in system-font gold at 1.05rem on listing and coverage pages, and 1.1rem in index year
    banners.
  - **Sidebar h5:** bold gold, through a template override of the global rule.
- **User impact:** No consistent title level from page to page, and the main entry page looks like a sub-panel. Any
  future change to the login card's look will silently restyle the patch app.
- **Severity:** Medium
- **Recommendation:** Define patch-app heading classes (e.g. `.pa-title`, `.pa-section`) in one shared stylesheet and
  use them everywhere. Give /patch/ a real h1 ("EverQuest Patch History") styled like the other pages' titles. Scope
  the auth-card rules to `.auth-card`.
- **Confidence:** High
- **Kind:** Defect (design-system)

### VIS-8: The decorative Menuetto font is used for titles that carry data (dates), and the site name appears in two typefaces
- **Location:** message titles (`view_patch_message.html` h1, via VIS-7), all listing titles; navbar
  `.site-brand-name` (Georgia 700, 2.35rem) against the home hero and section labels (Menuetto)
- **Evidence:**
  - **Numerals:** in `vis/msg-title.png`, "October 28, 1999 7:00am" is set in Menuetto at about 24px. Its numerals
    are old-style calligraphic forms: the "1" in 1999 reads as a small-capital I, and the colon and "am" are spindly.
    Most message titles are a date and time, so the most important identifier on the page is in the hardest-to-read
    face, then repeated in plain type right below (VIS-9).
  - **Two typefaces for one name:** on the home page "EQ Archives" appears in Georgia bold in the navbar and in
    Menuetto in the hero on the same screen (`home-1440.png`). The footer headings are also Menuetto.
- **User impact:** Slower scanning of dates on a date-driven archive, and a brand that looks undecided.
- **Severity:** Medium
- **Recommendation:**
  - Keep Menuetto for short decorative labels: site name, home section labels, perhaps listing page titles.
  - Set message titles and anything containing numbers in the body font at 600 weight, with tabular numerals.
  - Pick one face for the wordmark and use it in both the navbar and the hero.
- **Confidence:** High (legibility judgement on the rendered glyphs). Which display face to use is a Preference.
- **Kind:** UX problem

### VIS-9: The message header has weak hierarchy: seven centred lines, the date three times, and a label that looks like a link but isn't
- **Location:** /patch/view/<slug> `<header class="text-center">`
- **Evidence (`vis/msg-title.png`):**
  - **Seven centred lines in seven treatments:**
    1. title (Menuetto gold)
    2. "Patch history · Patch" (bold gold, dotted underline, `cursor:help`)
    3. the date again (grey)
    4. two gold links
    5. date-basis sentence (grey)
    6. expansion badge
    7. "Topics (automatic):" with blue chips and a gold link
  - **The date repeats:** for most messages it appears in the title, again on line 3, and again in the sidebar, where
    each item also shows title plus date: "October 14, 1999 10:00am / Oct 14, 1999 10:00".
  - **The collection label looks like a link:** inside a card, gold means link (VIS-6), and the label adds bold and an
    underline, but it only opens a tooltip. It is the most eye-catching line after the title.
  - **The active sidebar item is the loudest element on the page:** a solid #fcc721 block with black text.
    (Preference)
- **User impact:** The eye bounces down the centre with nothing to tell primary facts (date, type, source) from help
  text. People click the collection label expecting a page.
- **Severity:** Medium
- **Recommendation:**
  - Left-align a compact metadata block under the title, as a definition list: "Type: Patch (patch history) · Date
    basis: unknown · Expansion: Classic · Topics: …". Put help text in muted small type or behind a "?" icon.
  - Don't repeat the date line when the title already is the date.
  - Style the collection label as plain text with a separate info icon for the tooltip.
  - Tone the active sidebar item down to a gold left bar on a tinted background, matching the line-selection style.
- **Confidence:** High
- **Kind:** UX problem

### VIS-10: The Formatted tab spaces list items about 32px apart, shows section heads as bold text with literal asterisks, and runs about 110 characters per line
- **Location:** `view_patch_message.html` `.patch-content`; main.css `p {font-size:16px}`
- **Evidence:** `shots/vis-fmt-1440.png`, `vis/fmt-a.png` (2016-08-17-1).
  - **List spacing:** markdown renders "loose" lists, `<li><p>…</p></li>`. The template's
    `.patch-content p {margin-bottom:1.5rem}` plus `li {margin-bottom:.5rem}` puts about 32px of blank space between
    two-line bullets, so each bullet floats in its own band and a 120-item message becomes extremely long.
  - **Section heads:** these come out as `<p><strong>* Highlights *</strong></p>`, the same size as body text. The
    gold heading styles defined for h1–h6 are never used.
  - **Line length:** at 1440px the column is about 860px. A measured line holds about 114 characters, well beyond the
    roughly 75 that is comfortable for prose.
  - **Font size:** `.patch-content {font-size:1.1rem}` has no effect on paragraphs because the global
    `p {font-size:16px}` overrides it. The mobile override to 1rem is equally inert.
- **User impact:** The "reading" view is harder to scan than the plain-text view it's meant to improve on.
- **Severity:** Medium. Most messages default to Plain Text; this affects messages with edited markdown and anyone who
  switches tabs.
- **Recommendation:**
  - Add `.patch-content li > p {margin:0}` and `.patch-content li {margin-bottom:.35rem}`.
  - Cap the article at `max-width: 72ch`.
  - Set the article font size on `.patch-content p, .patch-content li` so it actually applies.
  - Render `*Section*` and `*** Section ***` heads as styled run-in headings. This must be presentation only: the
    original text stays untouched in the plain view, in line with the owner's rule.
- **Confidence:** High
- **Kind:** UX problem

### VIS-11: On phones the plain-text reader is about 24 characters wide because of nested frames
- **Location:** /patch/view/<slug> at 390px
- **Evidence:** `vis/msg390-a.png`.
  - **Nested frames:** the text sits inside the page panel (`main-content` margin and padding), the card (2px border),
    the card-body padding, the `<pre>`'s 1rem padding and border, and a gutter of `calc(2ch + 1.6rem)` plus 1rem.
  - **What's left:** text starts at x=110 and wraps at x=320, about 210px or roughly 24 monospace characters at about
    14.4px.
  - **Ugly wraps:** the 30-character dash rulers in the original text wrap to a "------" stub on a second line (lines
    1 and 3), and prose wraps almost every two words.
- **User impact:** The core content is uncomfortable to read on a phone, and the wrapped rulers distort the message's
  original shape, which researchers care about.
- **Severity:** Medium
- **Recommendation:** Below 576px:
  - Drop the outer panel padding and the card border or padding: let the card go edge to edge, keeping 12px side
    padding.
  - Shrink the `<pre>` padding to 0.5rem and the gutter offset to `calc(var(--pl-digits) * 1ch + 0.75rem)`.
  - Consider 13px monospace.

  That gives about 38–40 characters, enough for the rulers in most messages.
- **Confidence:** High
- **Kind:** UX problem

### VIS-12: Tablet search form (768px): date, Collection and Sort fields are truncated
- **Location:** /patch/ search card (`index.html` `col-md-3` / `col-md-2` columns)
- **Evidence:** `shots/index-768.png`. The date fields show "mm / dd / yyy" with the calendar icon on top of the last
  digit. Collection shows "Patch" (cut from "Patch history"). Sort shows "Newes". The Search button's label also sits
  below centre.
- **User impact:** Tablet users can't read the selected values in the filters.
- **Severity:** Medium
- **Recommendation:** Use `col-sm-6 col-lg-3` / `col-lg-2`, so the form becomes a 2×2 grid plus a full-width button
  between 576 and 992px.
- **Confidence:** High
- **Kind:** Defect

### VIS-13: The same components look different on each page
- **Location:** the inline `<style>` blocks in each patch template (about 1,050 lines in total) on top of main.css
- **Evidence:**
  - **Cards:**
    - index: 135° gradient from #1a1a1a to #2d2d2d, 2px border, `0 4px 20px` shadow plus an inset highlight
    - message: flat #1a1a1a, 2px border, `0 8px 25px` shadow
    - listing and coverage: flat, no shadow override
  - **Page widths:**
    - index: 1296px container
    - coverage and trends: 1100px
    - year, tag, source and years list: 1000px
    - topics: about 900px
    - message: fluid 8/3 columns
  - **Outer framing:** listing pages show a lighter rounded `.container` panel behind the card (`years-1440.png`), a
    double frame. The index hides it with `.container.py-4 {background: var(--bg-primary)}`.
  - **Topics:** gold-bordered filter pills on /patch/, blue-teal 11px chips on messages, monospace grey keyword chips
    on /patch/topics/.
  - **Year grouping, four ways:** banded sticky banner with a pill count (index); small gold link "1999 (21)"
    (tag/source); none (year page); table rows (years list).
  - **Button and toggle styles in the one browse card:** the segmented `.view-selector`, `.tag-filter-btn` pills,
    `.year-nav-btn` outlines, and `btn-outline-secondary` export buttons. Each has its own radius, padding and active
    state.
- **User impact:** Each page feels like a different tool. People can't carry over what they've learned ("gold pill =
  filter"), and every visual fix has to be made in 6–7 places.
- **Severity:** Medium
- **Recommendation:**
  - Pull the patch styles into one `static/css/patch.css` with a small set of tokens: one card, one chip (filter and
    tag), one segmented control, one table, one page width (about 1100px for reading pages, wider only for the card
    grid) and one year-section heading.
  - Remove the per-template `.card` redefinitions.
  - Decide whether the outer panel exists, and apply that everywhere.
- **Confidence:** High
- **Kind:** Defect (design-system)

### VIS-14: The navbar shows no site name below 992px
- **Location:** `templates/includes/navbar.html` (`navbar-brand … d-none d-lg-flex`)
- **Evidence:** `index-768.png`, `message-390.png`, `home-390.png`. The bar holds only a hamburger, a search icon and
  Login. There is no emblem or name until the hero on the home page, and nothing at all on patch pages.
- **User impact:** Visitors who land on a message from a search engine or the Internet Archive on a phone or tablet
  see no site identity.
- **Severity:** Medium
- **Recommendation:** Show the emblem plus a short wordmark at all widths (the emblem alone at <400px), with the
  tagline hidden.
- **Confidence:** High
- **Kind:** UX problem

---

## Low

### VIS-15: A global `.btn {height:38px}` misaligns every small button's label
- **Location:** main.css line 587
- **Evidence:** `vis/idx-btns.png` (JSON, CSV, RSS, "Added or corrected", Coverage) and `vis/msg-dl.png` ("Download
  .txt"). These are `btn-sm` buttons forced to 38px, so the label sits about 11px from the top and 17px from the
  bottom. The navbar Login button and the 768px Search button show the opposite offset.
- **User impact:** A visibly unpolished, off-centre look on every patch page.
- **Severity:** Low
- **Recommendation:** Remove the fixed height, or set `display:inline-flex; align-items:center` on `.btn`, and let
  `btn-sm` keep Bootstrap's height.
- **Confidence:** High
- **Kind:** Defect

### VIS-16: Bootstrap Icons are used but never loaded, so the icons render as nothing
- **Location:** `<i class="bi bi-chevron-left|bi-house|bi-chevron-right|bi-download|bi-rss|bi-calendar3">` in
  `view_patch_message.html` and `index.html`. base.html loads only Bootstrap CSS and Font Awesome 5.7.
- **Evidence:** `grep bootstrap-icons` finds nothing. The Previous, Index and Next buttons and the export buttons show
  text only, with a stray leading space (`message-1440.png`). The template even has a `.bi {color:inherit}` rule.
- **User impact:** Lost cues: no direction arrows on Previous/Next, no download or RSS glyphs. This is the main reason
  the three nav buttons look identical.
- **Severity:** Low
- **Recommendation:** Switch to the Font Awesome equivalents already loaded (`fa-chevron-left`, `fa-download`,
  `fa-rss`), or add the bootstrap-icons stylesheet.
- **Confidence:** High
- **Kind:** Defect

### VIS-17: The type scale has too many nearly identical small sizes, and much of the text is 11–12px
- **Location:** patch templates. Inline font sizes found: 0.7, 0.75, 0.8, 0.85, 0.875, 0.9, 0.9em, 1, 1.05 and
  1.1rem, plus 12px and 13px. main.css also sets `p` to 16px and `ul` to 14px.
- **Evidence:**
  - **Steps too close together:** 0.8, 0.85, 0.875 and 0.9rem are 12.8, 13.6, 14 and 14.4px. Differences under 1px
    are imperceptible, so they add noise without adding hierarchy.
  - **Very small text:** badges are 0.7rem (11.2px) bold, card excerpts 0.75rem (12px) in #999, and the topics label
    12px.
  - **Lists vs paragraphs:** in the provenance "Also found in" list, the `ul` is 14px while sibling paragraphs are
    0.85rem.
- **User impact:** Flat hierarchy, and dense small grey text in the card grid and the message header.
- **Severity:** Low
- **Recommendation:** Settle on about 5 steps, for example 12 (caption, badge), 14 (secondary, tables), 16 (body),
  20 (section) and 24 (title). Map every class to one of them, and remove the global `p` and `ul` pixel sizes.
- **Confidence:** High
- **Kind:** Opportunity

### VIS-18: Redundant data in cards and tables wastes width and attention
- **Location:** index cards; `listing_table.html`; /patch/source/<key>/
- **Evidence:**
  - **Index cards:** title "December 1, 2026" is followed by "December 1, 2026" in grey (`vis/idx-a.png`), and the
    same in most pre-2010 titles.
  - **Listing tables:** the Date column ("Jan 5, 1999") repeats the title ("January 5, 1999 12:30pm") on every row of
    year, tag and source pages.
  - **Source page:** every row's Source cell says the page's own source ("eqtrade.com", `source-eqtrade-1440.png`).
  - **Two gold links per row:** both the title and the source are gold links of the same weight, so the source column
    pulls as much attention as the title (`vis/year-b.png`).
- **User impact:** Wasted width, which feeds directly into the mobile overflow in VIS-1, and a busier scan.
- **Severity:** Low
- **Recommendation:**
  - Show the date only when it differs from the title (as the compare page already does with "Date:").
  - Hide the Source column on source pages.
  - Make source links secondary: muted colour, underline on hover.
- **Confidence:** High
- **Kind:** Opportunity

### VIS-19: Message type and context status are barely visible in lists
- **Location:** index cards; `listing_style.html` `.is-context` rows
- **Evidence:**
  - **Index cards:** no type badge. Hotfix vs patch shows only when the title happens to say "Hotfix Notes", and
    context shows only as italic text in the 12.8px grey meta line.
  - **Listing tables:** context rows get a 3px `inset` bar in #7b714a (the border colour, 3.6:1 against the
    background) plus italic grey type text (`vis/year-b.png`). The plan's central idea, history vs context, is the
    quietest signal on the page.
- **User impact:** Researchers scanning a year can't quickly separate patch history from context, or patches from
  hotfixes and change notices.
- **Severity:** Low
- **Recommendation:** Use one compact type chip in every list (Patch / Hotfix / Change notice in gold outline;
  context types in a muted dashed outline, like the existing `.badge-unsourced`). Use the same chip in the message
  header.
- **Confidence:** Medium
- **Kind:** Opportunity

### VIS-20: Inline code in the search help is Bootstrap pink, off-palette and low contrast
- **Location:** /patch/ and /patch/trends/ help text (`<code>"feign death"</code>`, `<code>-word</code>`)
- **Evidence:** Bootstrap's default code colour (#d63384) on the card backgrounds: sampled background #1e1e1e, and the
  card gradient runs #1a1a1a to #2d2d2d. That gives about 3.6–3.9:1 at 14px monospace. It's the only pink on the site
  (`index-1440.png`, `vis-trends-q-1440.png`).
- **User impact:** The search syntax, which users most need to read, is in the least legible and least on-brand colour
  on the page.
- **Severity:** Low
- **Recommendation:** Style help-text `code` in #e6d7a3 or `var(--text-primary)` on a `--bg-tertiary` chip, matching
  the keyword chips on /patch/topics/.
- **Confidence:** High
- **Kind:** Defect (contrast) / design-system

### VIS-21: Smaller layout slips
- **Location / Evidence:**
  - **Year bar too wide:** `.year-nav-sticky {margin:-1rem -1rem 1rem}` makes the year box 16px wider on each side
    than every other row in the card, so it runs into the card border (`vis/idx-a.png`, x=75 vs content at x=90). Its
    centred buttons leave a centred orphan row of 3, while the filter rows above are left-aligned.
  - **Unlabelled heat-map legend:** the coverage legend reads "None, Fewest, ▢, ▢, Most", with the middle bins
    unlabelled and the thresholds unstated. 9 and 12 share a colour, as do 2 and 4, so the grid looks flat after 2001
    (`vis/cov-a.png`). Empty-month cells have a #333 outline, 1.38:1 against the background, which is nearly invisible.
  - **Sidebar truncation:** the message sidebar cuts long titles mid-word ("…Experience System: Jan…") and then repeats
    the date underneath (`message-context-1440.png`).
- **Severity:** Low
- **Recommendation:**
  - Drop the negative margins.
  - Label the heat-map bins with their ranges ("1–4, 5–7, 8–11, 12+"), and use #555 for empty cells.
  - In the sidebar, show the time (or "(2)") as the second line, not the full date again.
- **Confidence:** High
- **Kind:** Defect / Opportunity

### VIS-22: Pure white long-form text on near-black (Preference)
- **Location:** `--text-primary:#ffffff`, used for the `<pre>` plain text and body copy
- **Evidence:** 17:1 on #1a1a1a and 13:1 on #2d2d2d. In the long plain-text messages (`vis-message-fmt-tall-1440`),
  pure white monospace on a dark grey panel gives noticeable halation over a few hundred lines.
- **User impact:** Eye fatigue in long reading sessions. This is subjective.
- **Severity:** Low
- **Recommendation:** Use about #e8e6df for long-form text (still about 13:1) and keep #fff for headings and emphasis.
- **Confidence:** Medium
- **Kind:** Preference
