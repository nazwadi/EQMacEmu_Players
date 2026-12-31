> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the Accessibility (WCAG 2.2 AA) report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# Accessibility review, round 2: EverQuest Patch Archive (WCAG 2.2 AA)

Reviewer: accessibility specialist. Code: commit 5802fee9 (clean tree). Review server http://127.0.0.2:8765, development
copy of the database (all counts below are dev-copy observations).

**Method.**
- HTML served by the review server, saved and parsed for titles, landmarks, headings, labels and ARIA.
  Saved pages: (review scratch files, not kept). Parser: (review scratch files, not kept).
- Templates, `static/css` and `static/js`.
- Headless Firefox through WebDriver BiDi on my own port (9351). This covered Tab and Shift+Tab walks, arrow keys in
  the line gutter, the "/" key, pointer moves onto a tooltip, reflow at 320 px, a WCAG 1.4.12 text-spacing override,
  and target measurements. Jobs: (review scratch files, not kept).
- Contrast ratios computed with (review scratch files, not kept). I checked one placeholder colour against
  screenshot pixels.
- Screenshots: (review scratch files, not kept).

**What I could not verify.** I had no screen reader, so the name, role and state findings are reasoned from the markup
and ARIA. Headless Firefox doesn't paint focus rings. Where a ring matters, I either computed it from the CSS or
painted a stand-in outline with a script and said so.

## Overall assessment

The archive is clearly more accessible than in round 1. All six patch page types now have a descriptive `<title>`.
The front page replaces a 2,951-link page with 146 links (dev copy) and a clean h1/h2 outline. The arrow-key shortcut
now fires only from the page body (I read the code at `view_patch_message.html:825-834`). The gold focus ring is
11:1. The year pages are well built for assistive technology: month h2s with ids, labelled "Months" and "Other years"
navigation, captions and `scope` on every table, and context marked by text ("Context · News"), not only by colour.
Every text pair I computed on the patch pages passes 1.4.3. The one failure is the placeholder in the site search
window.

What remains falls into three groups:

1. **Site-wide layout failures that the new pages inherit:**
   - focus hides under the sticky navbar when moving backwards (2.4.11);
   - three pages scroll sideways at 320 px, the new front page among them (1.4.10);
   - line numbers break apart under user text spacing (1.4.12).
2. **The new line-note and line-selection features are built for pointer users.** The gold dagger can't be reached by
   keyboard, the line's name doesn't mention its note, and selecting lines, which now changes the citation, is still
   silent to assistive technology.
3. **One regression.** Filtered result pages no longer say what is filtered. The "Searching only: …" line from round 1's
   B8 fix was dropped.

**The owner's width problem: confirmed.** At 1440 px, `/patch/` is 1000 px wide (`.listing-page`) and a search result
page is 1320 px wide (plain `.container`). The search box moves 160 px left and grows from 940 to 1260 px. There are
six page widths in all (A11Y-17).

---

## Findings

### A11Y-1: Moving focus backwards hides it under the sticky navbar
- **Finding:** Shift+Tab on long pages scrolls the newly focused link to the top edge of the window. That edge is under
  the sticky navbar, so the focused element is completely hidden.
- **Location:** `static/css/main.css` lines 707-715 (`.navbar { position: sticky; top: 0; z-index: 1000 }`). No
  `scroll-padding-top` exists anywhere in `static/css` or the templates. The problem affects every long patch page:
  year pages, topic and source pages, and message pages.
- **Evidence:** On `/patch/year/1999/` at 1440×900, I focused the last link and pressed Shift+Tab 14 times. The focused
  "eqic.net" link (November 23 row) ended at top 9 px, bottom 28 px. The navbar's bottom edge is at 84 px. Screenshot
  with a red stand-in outline on the focused link: `shots/a11y-focus-obscured-crop.png`; the outline isn't visible
  because the navbar covers it. In-page anchors already allow for the navbar (`scroll-margin-top` on `.pl-line`,
  month headings, `tr[id]`), but focus movement doesn't.
- **User impact:** A keyboard user who goes back up a 97-row year table, or a 711-row topic table, loses sight of
  focus at every step that scrolls. They can't tell which row they are on.
- **WCAG:** 2.4.11 Focus Not Obscured (Minimum), AA: fails.
- **Severity:** High (a full obscuring, on the research pages, on every backward step; a one-line fix).
- **Recommendation:** `html { scroll-padding-top: calc(var(--navbar-height, 84px) + 0.5rem); }` in `main.css`. This
  also covers fragment jumps, so the per-element `scroll-margin-top` rules can stay or go.
- **Confidence:** High (measured). **Kind:** Defect.

### A11Y-2: Three patch pages scroll sideways at 320 px, the new front page included
- **Finding:** At 320 CSS px (400% zoom on a 1280 px screen), three pages are wider than the viewport:
  - `/patch/` and `/patch/year/` are 344 px wide;
  - `/patch/topics/` is 384 px wide;
  - search and filter result pages are 326 px wide.
  The cut-off column on the first three is the "Messages" count.
- **Location:**
  - Counts tables (`front.html`, `years.html`): the `.counts-table` class is excluded from the phone stacking rules
    (`listing_style.html` line 49 onward) and keeps `padding: 0.5rem 0.75rem` per cell (line 13). The table starts
    43 px from the left after the container, card and card-body padding.
  - `topics.html` line 16 (`.topics-table` cells padded `0.6rem 0.75rem`).
  - `index_style.html` line 100 (`.results-actions`: the download group doesn't wrap inside the card).
- **Evidence:**
  - `document.documentElement.scrollWidth` at 320: front 344, years index 344, topics 384, search 326, filtered 326.
    Every other page measured 320. The coverage grid and the trends chart overflow only inside their own scroll
    boxes, which is allowed.
  - Screenshots:
    - `shots/a11y-front-320-table.png`: the "Messages" heading is cut at "Message" and the totals are cut off;
    - `shots/a11y-topics-320.png`: the Messages column is entirely off-screen;
    - `shots/a11y-search-320.png`: the JSON button runs over the card edge, and the h2 is squeezed into a one-word
      column.
  - Round 1's B23 said no page was wider than the viewport at 320. That isn't true of these pages today. The front
    page is new, and the years index has had four columns since 7c05b352.
- **User impact:** A low-vision user at 400% zoom must scroll the whole page sideways to read the totals on the front
  door and on the year index.
- **WCAG:** 1.4.10 Reflow, AA: fails. The two-dimensional-content exception covers the table at most, not the whole
  page scrolling sideways.
- **Severity:** Medium.
- **Recommendation:** Below 400 px, reduce the counts table and topics table cell padding to about 0.35rem and
  abbreviate the column headings visually only ("History", "Context", "All", with the full words in visually hidden
  text). Alternatively, wrap each table in an `overflow-x:auto` container with `tabindex="0"` and an accessible name.
  Let `.results-download` wrap below the heading on narrow screens. Re-measure all 18 pages at 320 px.
- **Confidence:** High. **Kind:** Defect. **Possible regression** (B23's claim no longer holds).

### A11Y-3: Under user text spacing, line numbers split into separate digits and print over each other
- **Finding:** With the WCAG 1.4.12 text-spacing values applied (letter-spacing 0.12em, word-spacing 0.16em,
  line-height 1.5), every number of two or more digits in the plain-text gutter wraps onto two lines. "13" becomes "1"
  above "3", and the digits overlap the next line's number.
- **Location:** `view_patch_message.html` lines 131-136. `.pl-num` is `width: calc(var(--pl-digits) * 1ch + 0.5rem)`
  with `padding-right: 0.5rem`. Under `box-sizing: border-box` that leaves exactly `digits × 1ch` for the text, so any
  added letter-spacing forces a wrap. The note dagger (`.pl-note`, `width: 0.65rem`) is sized the same way.
- **Evidence:** `shots/a11y-msg-textspacing-crop.png` (1999-10-28-1): the gutter reads "1 / 1† / 4 / 1 / 5̶1 / 6…". The
  box for line 13's number measured 25×43 px instead of 25×22. A probe found every two-digit `.pl-line` at 22/43
  (client/scroll height) on 1440 and 390 px views.
- **User impact:** Readers who use spacing overrides (common with dyslexia) can't read the line numbers. Line numbers
  are what historians cite ("#L13-L15").
- **WCAG:** 1.4.12 Text Spacing, AA: fails (loss of content).
- **Severity:** Medium.
- **Recommendation:** `white-space: nowrap` on `.pl-num` and `.pl-note`, and size the gutter with headroom:
  `--pl-gutter: calc(var(--pl-digits) * 1.25ch + 1.6rem)`. This changes no message text.
- **Confidence:** High. **Kind:** Defect.

### A11Y-4: Regression: filtered result pages no longer say what they are filtered by
- **Finding:** `/patch/?source=none` ("Messages with no source yet", linked from every unsourced message) shows:
  - title "Search results - Patch Archive - EQ Archives";
  - h2 "Search Results";
  - "131 patch history messages found".
  The only sign of the filter is the selected option inside the Source `<select>`. The same is true of
  `?source=translated`, `?scope=context` and a topic or source filter combined with words.
- **Location:**
  - `patch/templates/patch/includes/search_form.html`: only `active_copy` gets a sentence (line 71).
  - `index.html` line 6 (title) and lines 22-24 (h2).
  - Round 1's B8 fix had a "Searching only: topic X · messages with no source yet · credited to Y" line
    (`git show 93775d43:patch/templates/patch/includes/search_form.html`, lines 55-60). It was removed in 5802fee9;
    the `.active-filters .active-filter` CSS in `patch.css` is still there.
- **Evidence:** Served `filtered.html`: no text names the filter outside `<option value="none" selected>`.
- **User impact:**
  - A screen-reader user hears "Search results" and a count, and has to open and inspect form controls to learn what
    the list is.
  - Tabs, history and Internet Archive captures of these pages all read "Search results".
  - A sighted user sees no heading naming the list either.
- **WCAG:** 2.4.2 Page Titled (A) and 2.4.6 Headings and Labels (AA): the title and heading don't describe the page's
  topic.
- **Severity:** Medium.
- **Recommendation:**
  - Restore the "Searching only: …" line under the form.
  - Put the same words in the h2 and the title: "Messages with no source yet - Search results - Patch Archive", or
    "“lich”, topic Spells - Search results - …".
  - These are site labels only.
- **Confidence:** High. **Kind:** Defect. **Regression** (of B8).

### A11Y-5: Line selection, which now changes the citation, is still silent to assistive technology
- **Finding:** The gutter has three gaps for assistive technology:
  - Selecting a line or range shows only visually (gold edge and background). The selection rewrites the citation URL
    and makes the citation box name a pinned note, but nothing announces the selection, and the line numbers carry no
    selected state.
  - The gutter's keyboard model (one tab stop; Up, Down, Page Up, Page Down, Home and End) is not described anywhere
    a keyboard or screen-reader user would meet it.
  - On load, a `#L13-L15` address selects the lines silently.
- **Location:**
  - `view_patch_message.html` lines 929-935 (`select()`): it sets classes and citations but never writes to
    `#pl-status`, which is used only for copy results.
  - Lines 975-986: the arrow-key handling.
  - Lines 607-608 and 617: the hint is "Select a line number…; shift-select a second…", attached with
    `aria-describedby` to the `<pre>`, which is never focused. Each number's name is only "Line N"
    (`patch_lines.py` lines 59-60).
- **Evidence:** In Firefox I focused Line 13, pressed Down three times and then Enter. The address became `#L16` and
  one row got `.pl-selected`. `#pl-status` stayed empty, and the link had no `aria-current` or `aria-pressed`. On
  loading `#L13-L15`, focus stayed on `<body>` and the status stayed empty. Open since round 1 (A11Y-10, C16). It now
  matters more, because the selection determines what the citation says (the brief's `#L13-L15` example adds "A note
  on line 14: …" to the citation box).
- **User impact:** A blind historian can't tell which lines are selected before copying a citation. Keyboard users
  who Tab once into "Line 1" don't learn that the arrow keys move through the numbers, and a second Tab leaves the
  text.
- **WCAG:** 4.1.2 Name, Role, Value (A: the state isn't exposed); 4.1.3 Status Messages (AA); 3.3.2 Labels or
  Instructions (A), arguably.
- **Severity:** Medium.
- **Recommendation:**
  - In `select()`, write a status message: "Lines 13–15 selected; the address and citations now link to them". Add
    "; a note covers line 14" when one applies.
  - Set `aria-current="true"` on the selected numbers.
  - Point `aria-describedby="pl-hint"` at the number that holds the tab stop, and add "Up and Down move between line
    numbers" to the visible hint.
  - None of this touches the message text.
- **Confidence:** Medium (behaviour measured; speech output not heard). **Kind:** Defect. Still open from round 1.

### A11Y-6: The new note dagger can't be reached by keyboard, and the line's name doesn't mention its note
- **Finding:** The gold dagger that marks a pinned note is a link with `tabindex="-1"`. The gutter's arrow keys move
  only between `.pl-num` links. So a keyboard user can see the dagger on line 14 but can't follow it. A screen-reader
  user moving through the numbers hears "Line 14" with no mention of a note.
- **Location:** `patch/templatetags/patch_lines.py` lines 34-40 (`<a class="pl-note" … aria-label="2 notes on line
  14" … tabindex="-1">`); `view_patch_message.html` lines 975-986 (only `.pl-num` is reachable).
- **Evidence:**
  - The Tab walk of 1999-10-28-1 (`j-tab-msg.json`) goes Line 1 → the Usenet link in "Sources and notes". The dagger
    is never focused.
  - The note-to-line direction works ("(Line 14)" links reached at Tab 28 and Tab 31), but the line-to-note direction
    doesn't.
  - There are 28 pinned notes on the dev copy, at most a few per message.
- **User impact:** The dagger's purpose is to warn the reader at the line that the line is disputed ("only in the
  copy in the EverQuest live patch archive…"). Keyboard and screen-reader users reading the gutter miss the warning
  unless they read the whole "Sources and notes" section.
- **WCAG:** 2.1.1 Keyboard (A): link functionality is pointer-only. An indirect route exists through "Sources and
  notes", so this is a partial failure. Related: 1.3.1.
- **Severity:** Medium.
- **Recommendation:**
  - Give daggers `tabindex="0"`. With 28 in the archive, this adds very few tab stops.
  - Add the note to the number's name: `aria-label="Line 14, 2 notes"`, or `aria-describedby` pointing to the note.
  - Optionally let Right Arrow move from a number to its dagger.
  - These are metadata only.
- **Confidence:** High. **Kind:** Defect. New in this round's feature.

### A11Y-7: The collection tooltip vanishes when the pointer moves onto it
- **Finding:** On a message page, the collection label ("Patch history · Patch") opens a Bootstrap tooltip about
  200×281 px holding the collection rule. Moving the pointer from the label onto the tooltip closes it.
- **Location:** `view_patch_message.html` lines 466-470; tooltip set-up in `patch/templates/patch/base.html`
  (Bootstrap 5.3 Tooltip; its hide handler runs on the trigger's `mouseleave` with no delay).
- **Evidence:** WebDriver pointer moves on 1999-10-28-1 (`j-tip.json`). On the label, a `.tooltip` appeared (200×281
  at 628,138). After moving to the tooltip's centre, no tooltip remained. Escape does close it (B24 fixed that part).
  The text is also in a visually hidden description, so screen readers get it. Screen-magnifier users don't: at high
  zoom a 281 px tooltip runs off the magnified view and must be panned to.
- **User impact:** Magnifier users can't read the collection definition. That definition is the only place on the
  message page that explains "context" versus "patch history".
- **WCAG:** 1.4.13 Content on Hover or Focus (AA), "hoverable": fails.
- **Severity:** Medium.
- **Recommendation:** Drop the tooltip and show the rule as a short `<details>` ("What's patch history?") or as plain
  text, as the search form's `#scope-help` already does. Alternatively use a tooltip that stays open while hovered.
- **Confidence:** High (measured with pointer events). **Kind:** Defect.

### A11Y-8: In the default Cards view, search results have no headings or list structure, and the view switch hides its state
- **Finding:**
  - In Cards view, each result's title is a bare link in a `div` grid, with no heading and no list. The hidden List
    view does use `<h3>` per result.
  - The Cards/List buttons have no `aria-pressed`, no `type`, and do nothing without JavaScript.
- **Location:** `index.html` lines 54-58 (buttons with inline `onclick`), lines 64-93 (cards), and lines 98-108 (list
  view with `<h3>`, `style="display:none"`).
- **Evidence:**
  - Served `search.html` (`?q=feign+death`, 23 results on the dev copy): the only visible headings are h1
    "EverQuest Patch Archive" and h2 "Search Results "feign death"", then the footer h5s. The 23 h3s are in the hidden
    list.
  - The active view is shown only by a gold background (`.view-option.active`).
  - With JavaScript off, both buttons still show and do nothing.
- **User impact:** Screen-reader users can't jump from result to result by heading or hear "list, 23 items". They
  can't tell which view is on. The visual design does present each card as a titled item.
- **WCAG:** 1.3.1 Info and Relationships (A); 4.1.2 Name, Role, Value (A) for the toggle state.
- **Severity:** Medium.
- **Recommendation:**
  - Wrap each card title in `<h3>` and the grid in `<ul role="list">`/`<li>`, as the List view already does.
  - Add `type="button"` and `aria-pressed` to the two buttons, and render them with `hidden` until the script runs,
    the pattern "Hide context" already uses.
- **Confidence:** High. **Kind:** Defect. The toggle part is still open from round 1 (A11Y-14).

### A11Y-9: Home page year bars are 10 px wide targets
- **Finding:** The home page's "Patch notes by year" chart links each year through its bar. The bars measure 10.3 px
  wide at 390 px and 13.9 px at 1440 px. The pitch is the same as the width, so adjacent bars touch.
- **Location:** `accounts/templates/accounts/index.html`, `.home-years a` (29 links, dev copy).
- **Evidence:** Measured bars of 10.3×206 at 390 px (lefts 57, 67.3, 77.7…) and 13.9×206 at 1440 px (lefts 869.3,
  883.3…). No other control on the home page reaches the year pages.
- **User impact:** On a phone, tapping 1999 often opens 1998 or 2000. People with tremor can't hit a year reliably at
  any width.
- **WCAG:** 2.5.8 Target Size (Minimum), AA: fails. Neither the spacing nor the equivalent exception applies.
- **Severity:** Medium.
- **Recommendation:** Keep the chart and add the equivalent: one line of year links under it ("1998 · 1999 · … ·
  2026"), or a "Browse by year" link to `/patch/year/`. A row of inline year links meets the equivalent exception.
- **Confidence:** High. **Kind:** Defect. Still open from round 1 (A11Y-15).

### A11Y-10: "/" opens the site search from anywhere, including from a focused line number
- **Finding:** Pressing "/" with focus on any non-text-field element (a line number, a link, a `<select>`, a summary)
  opens the site search window and takes focus. It can't be turned off or remapped.
- **Location:** `static/js/search.js` lines 310-314 (`if (e.key === '/' && !['INPUT','TEXTAREA'].includes(...))`).
- **Evidence:** With focus on Line 13 of 1999-10-28-1, pressing "/" opened `#searchModal`, and focus moved to
  `#searchInput` (`j-lines.json`, job "slash-in-gutter"). The same keypress also overrides Firefox's built-in "/"
  quick find.
- **User impact:**
  - Speech-input users, and users who type into the page by accident, get a dialog they didn't ask for.
  - Firefox users lose quick find, the natural way to look for a word on a 97-row year page.
- **WCAG:** 2.1.4 Character Key Shortcuts (A): fails.
- **Severity:** Medium.
- **Recommendation:** As decided in round 1 (T10, still not done): fire "/" only when focus is on `<body>`, and keep
  Ctrl+/.
- **Confidence:** High. **Kind:** Defect. Still open from round 1 (A11Y-11).

### A11Y-11: Site search window: invalid option roles, Home/End taken from the text field, low-contrast rotating placeholder
- **Finding:** The navbar's search window, which patch visitors reach from every page, has four problems:
  - Results are `<a role="option">` inside `role="group"`. That breaks the ARIA option-in-listbox rule, and it removes
    the link role from real links.
  - When results or recent searches are shown, Home and End move the highlight instead of the text caret.
  - The placeholder rotates every 3 s.
  - The placeholder is 3.63:1.
- **Location:** `static/js/search.js` lines 670 and 818 (roles), lines 343-352 (Home/End with `preventDefault`) and
  lines 60-89 (rotation every 3000 ms, with an opacity dip to 0.7). `static/css/search.css` lines 42-46 (#999 at
  opacity 0.8).
- **Evidence:**
  - Computed: #999 at 80% over the focused input background #2d2d2d gives #838383 on #2d2d2d, 3.63:1. During the
    rotation dip it falls to about 2.5:1.
  - The input is `role="searchbox"` with no `aria-activedescendant`. The highlight is announced only through a polite
    live region ("Selected …"), which is adequate on its own.
  - Round 1's B25 fixed focus return and the live region but not these.
- **User impact:**
  - Some screen readers read the results as non-interactive options rather than links.
  - A user correcting "fiegn death" with Home can't reach the start of the field.
  - Low-vision users can't read the hint.
- **WCAG:** 4.1.2 (A); 2.1.1 (A) in part; 2.2.2 Pause, Stop, Hide (A) for the rotation; 1.4.3 (AA) for the placeholder.
- **Severity:** Low (site chrome, with a working path through the live region and Enter).
- **Recommendation:**
  - Remove `role="option"` and `role="group"`, leaving plain links in a list under each category heading. Or build
    the full APG combobox pattern.
  - Leave Home and End to the text field.
  - Stop the rotation.
  - Set the placeholder to #999 at full opacity (4.83:1 on #2d2d2d).
- **Confidence:** High for the code facts; Medium for how screen readers behave. **Kind:** Defect. Partly still open
  from round 1 (A11Y-12, C18).

### A11Y-12: The message page's month sidebar: inverted headings, no landmark, and a clipped focus ring
- **Finding:**
  - The sidebar heading "Patch history in 1999" is an `<h5>`, and its months are `<h2>`. So the heading list reads
    h1 title → h2 "Sources and notes" → h5 → h2 January … December, putting the months level with the message's own
    sections.
  - The sidebar is not a landmark.
  - The message page's Previous/Index/Next `<nav>` and the site `<nav>` are both unlabelled.
  - The sidebar's list sits in an `overflow-y:auto` box, which clips the sides of the focus ring on every month link.
- **Location:**
  - `view_patch_message.html` lines 781-818 (h5, `h2.accordion-header`, `style="max-height…; overflow-y:auto"`) and
    lines 432-458 (nav).
  - `templates/includes/navbar.html` line 2.
  - Also on that page: "Referenced in This Patch" is an h2 with `<h6>` sub-headings (lines 700-706). Site-wide, the
    footer uses `<h5>` straight after page h2s (`templates/footer.html`).
- **Evidence:**
  - `struct.py` heading output for 1999-10-28-1 (h1, h2, h5, then twelve h2 months, then footer h5s). Landmarks:
    nav, main, nav, footer, none labelled.
  - A stand-in 2 px gold outline (offset 3 px, as `*:focus-visible` gives) on the active sidebar item showed only its
    top and bottom edges: `shots/a11y-sidebar-ring-crop.png`. On the gold active item it looks like a thin border.
  - Tab walk: the scroll box itself also takes a tab stop (Tab 34, a 321×772 `div` with no name).
- **User impact:** Screen-reader heading navigation treats the twelve months as sections of the message. Landmark
  navigation can't tell the two navs apart or reach the month list. Keyboard users get a weak focus indicator in the
  sidebar.
- **WCAG:** 1.3.1 (A), best practice for heading order and landmark labels; 2.4.7 Focus Visible (AA) is met only
  narrowly in the sidebar.
- **Severity:** Low.
- **Recommendation:**
  - Make the sidebar `<nav aria-label="Messages in 1999">` with an h2, and month buttons in h3.
  - Label the message nav `aria-label="Messages"` and the site nav `aria-label="Site"`.
  - Use `outline-offset: -2px` for focus inside `#patchMessageAccordion`, with a dark inner ring on the gold active
    item.
  - Change the footer h5s to h2s styled as now.
- **Confidence:** High. **Kind:** Defect. The landmark-label part is still open from round 1 (A11Y-17).

### A11Y-13: Coverage grid focus ring is still white on gold cells
- **Finding:** Coverage month cells now link to the year pages' month headings (#m-YYYY-MM), which makes them a main
  way into a month. Their focus ring is a white inset outline, at 1.58:1 on the brightest cells and 2.95:1 on the next.
- **Location:** `patch/templates/patch/coverage.html` line 32 (`outline: 2px solid var(--text-primary); outline-offset:
  -2px`) and lines 36-39 (cell colours).
- **Evidence:** Computed white on `.lvl-4` #fcc721 = 1.58:1, on `.lvl-3` #b8911f = 2.95:1. Both are below 3:1.
- **User impact:** Keyboard users lose track of focus on the busiest months, which are the ones most often wanted.
- **WCAG:** 1.4.11 Non-text Contrast (AA) and 2.4.7 (AA): fail on two of the four colour levels.
- **Severity:** Low.
- **Recommendation:** A two-tone ring: `outline: 2px solid #000; box-shadow: 0 0 0 4px #fff`.
- **Confidence:** High. **Kind:** Defect. Still open from round 1 (A11Y-23).

### A11Y-14: "Hide context" leaves counts out of date and says nothing
- **Finding:** The button correctly toggles `aria-pressed`. But after pressing it, month headings and the summary keep
  counts that include the hidden rows, and nothing is announced.
- **Location:** `patch/templates/patch/listing.html` lines 26-29 and the script at lines 64-76.
- **Evidence:** On `/patch/year/2000/` after pressing the button, the counts still included the hidden rows (dev copy):
  - "March 2000 (10)" with 3 rows still visible;
  - "February 2000 (6)" with 5 visible;
  - the summary still reading "59 patch history, 15 context".
- **User impact:** Screen-reader users get no confirmation, and every user sees counts that disagree with the table
  under them.
- **WCAG:** none failed; related to 4.1.3.
- **Severity:** Low.
- **Recommendation:** Add a visually hidden `role="status"` saying "15 context messages hidden", and show "(3 of 10)"
  in a month heading while hiding is on.
- **Confidence:** High. **Kind:** UX problem. Still open from round 1 (A11Y-20).

### A11Y-15: Small targets: the copy-link button, and the front page's tightly stacked topic and source lists
- **Finding:**
  - The copy-link button that appears beside a focused or hovered line is 19×19 px. It sits about 1 px from the line
    number's target.
  - On the front page, the "By topic" and "By source" links are 19 px tall at a 21 px vertical pitch.
- **Location:**
  - `view_patch_message.html` lines 156-163 (`.pl-copy` 1.3em at 0.9rem).
  - `front.html`, the `#front-topics` and `#front-sources` lists.
- **Evidence:** Measured `.pl-copy` 19×19 at 1440 px. At 390 px, the source links "Allakhazam", "Baldio" and
  "eqic.net" have tops at 3081, 3102 and 3123 with heights of 19.
- **User impact:** Phone users mis-tap neighbouring sources ("Baldio" versus "eqic.net").
- **WCAG:** 2.5.8 (AA): marginal.
  - For the copy button, the "equivalent" exception arguably applies: the line number itself is a link to the same
    address.
  - The lists fail the spacing test by about 3 px.
  - Line numbers (25×22) fall under the line-height exception.
- **Severity:** Low.
- **Recommendation:**
  - Give the front-page lists `li { padding-block: 0.15rem }`, for a pitch of 24 px or more.
  - Make `.pl-copy` 1.5rem square and move it 0.25rem further left.
- **Confidence:** Medium. **Kind:** Defect. The copy-button part is still open from round 1 (A11Y-16).

### A11Y-16: Topic and source pages have up to 1,302 links and no way to jump by year
- **Finding:** Year pages got a month jump row. Topic and source pages, which list every year, have year h2s but no
  jump row.
- **Location:** `listing.html` lines 45-56 (the non-year branch has no `<nav>`).
- **Evidence:** `/patch/topic/bug-fixes/` on the dev copy has 711 rows, 1,302 links and 29 year headings, with no
  in-page navigation. Screen-reader users can jump by heading, but sighted keyboard users can't.
- **User impact:** A keyboard-only developer looking for bug fixes in 2003 must press Tab hundreds of times or use
  find-in-page.
- **WCAG:** 2.4.1 is met by the skip link. This is effort, not a failure.
- **Severity:** Low.
- **Recommendation:** Reuse the month-jump markup as `<nav aria-label="Years">` linking to the existing `#year-YYYY`
  ids. This needs no new addresses.
- **Confidence:** High. **Kind:** Opportunity.

### A11Y-17: The owner's width problem: confirmed, plus five more widths
- **Finding:** Page width changes between the patch pages, so the search form and the content move.
- **Location:**
  - `front.html` (`.container.listing-page`, max-width 1000 px) versus `index.html` (plain `.container`, no max-width).
  - Others:
    - `topics.html`: 900 px;
    - `coverage.html` and `trends.html`: 1100 px;
    - `compare.html`: about 1380 px;
    - message page: `container-fluid`, with an 896 px card at x = 100;
    - correction page: 52rem.
- **Evidence:** Measured at 1440×900 (`j-width.json`):

  | Page | Width | Left edge |
  |---|---|---|
  | front | 1000 px | 220 |
  | search | 1320 px | 60 |
  | year | 1000 px | 220 |
  | coverage, trends | 1100 px | 170 |
  | topics | 900 px | 270 |
  | compare | 1380 px | 30 |

  The search box moves from x 250 (940 px wide) to x 90 (1260 px wide) after a search. Below 1200 px both pages are
  the same 720/960 px container, so only wide screens are affected.
- **User impact:** Screen-magnifier users find controls by remembering where they are. After every search the box and
  the results sit 160 px further left than they were. WCAG 3.2.3 needs only the same order, which is kept, so this is
  not a failure.
- **WCAG:** none failed (related to 3.2.3 and 3.2.4).
- **Severity:** Low.
- **Recommendation:** Give `index.html` the same `listing-page` wrapper (1000 px) as the front page. That one class
  change fixes the reported problem. Converge the others when C19 (one patch stylesheet) is done.
- **Confidence:** High. **Kind:** UX problem.

---

## Still open from round 1, not repeated as findings

- **A11Y-18:** Source and footer links open new tabs without notice. Still true (provenance links,
  `templates/footer.html`). AAA advisory.
- **A11Y-19:** Reduced motion. Still no `prefers-reduced-motion` rule. Card hover `translateY` and button hover lift
  remain. Bootstrap's own transitions and smooth scrolling already respect the setting. Advisory.
- **A11Y-22:** The home search box opens a dialog on the first keystroke
  (`accounts/templates/accounts/index.html` lines 126-137). Unchanged; low confidence.
- **Reversed date range:** gives "0 … found" with no message (`/patch/?start_date=2001-01-01&end_date=2000-01-01`).
  3.3.1 isn't failed because the error isn't detected at all. Left to the HCI and frontend reviewers (C6).

## Works well; leave as is

- **Page titles:** every patch page has a distinctive title, for example "October 28, 1999 7:00am - Patch Archive" and
  "“feign death” - Search results". B4 holds.
- **Skip link** to `#main-content`, gold with a black outline when focused.
- **Arrow-key shortcut:** plain keys on the body only (`view_patch_message.html:825-834`). B5 holds.
- **Focus ring:** gold 2 px, 11.05:1 on #1a1a1a and 8.74:1 on #2d2d2d, and applied to nav links, buttons and
  accordions. B19 holds.
- **Plain Text is the default tab**, and the tabs are a correct ARIA tablist (one tab stop; Formatted reachable by
  arrow keys).
- **The gutter as one tab stop**, with Up, Down, Page Up, Page Down, Home and End, and a copy button that is named for
  the range ("Copy link to lines 13–15"), reachable by Tab, and announces its result.
- **"Cite this message"** as a native `<details>`, with named copy buttons and a `role="status"` confirmation.
- **Year pages:**
  - month h2s with counts, and a "Months" nav;
  - an "Other years" nav with `rel` prev/next;
  - visually hidden captions and `scope` on every table;
  - stacked rows on phones that keep table markup, with a visually hidden thead;
  - targets 24 px apart.
- **Context marked in text** ("Context · News", italic), with the muted colour (#ccc, 10.84:1) and the inset bar as
  extras. Date-basis tags carry visually hidden parentheses, so they read "(posted)".
- **The release row** on the 1999 page quotes its source in the row.
- **Front page:** one h1, five h2 sections, each `aria-labelledby`, and 146 links where round 1 had 2,951. A11Y-21 is
  resolved.
- **Search form:** visible labels on every field, the help text attached with `aria-describedby`, and the scope rule
  attached to the Collection select.
- **Correction form and login:**
  - the correction form has a fieldset and legend, errors tied in with `aria-describedby`, and an error colour of
    7.57:1;
  - login has labels and `autocomplete="username"`/`current-password`;
  - the login `next` now returns to the correction page.
- **"Hide context":** hidden without JavaScript, with `aria-pressed` and `aria-controls`.
- **Compare and trends:** labelled navs with `aria-current`, and a data table behind the chart. Both still good.

## WCAG summary

| Criterion | Finding | Result |
|---|---|---|
| 1.3.1 Info and Relationships (A) | A11Y-8 (cards), A11Y-12 (headings and landmarks) | Fail / best practice |
| 1.4.3 Contrast (Minimum) (AA) | A11Y-11: search window placeholder 3.63:1 | Fail (chrome) |
| 1.4.10 Reflow (AA) | A11Y-2: `/patch/`, `/patch/year/`, `/patch/topics/`, results | Fail |
| 1.4.11 Non-text Contrast (AA) | A11Y-13: coverage ring | Fail |
| 1.4.12 Text Spacing (AA) | A11Y-3: line numbers | Fail |
| 1.4.13 Content on Hover or Focus (AA) | A11Y-7: collection tooltip not hoverable | Fail |
| 2.1.1 Keyboard (A) | A11Y-6: dagger; A11Y-11: Home/End | Partial fail |
| 2.1.4 Character Key Shortcuts (A) | A11Y-10: "/" | Fail |
| 2.2.2 Pause, Stop, Hide (A) | A11Y-11: rotating placeholder | Fail (chrome) |
| 2.4.2 Page Titled (A), 2.4.6 Headings and Labels (AA) | A11Y-4: filtered pages | Fail (regression) |
| 2.4.11 Focus Not Obscured (Minimum) (AA) | A11Y-1 | Fail |
| 2.5.8 Target Size (Minimum) (AA) | A11Y-9 (fail), A11Y-15 (marginal) | Fail |
| 4.1.2 Name, Role, Value (A) | A11Y-5, A11Y-8, A11Y-11 | Fail |
| 4.1.3 Status Messages (AA) | A11Y-5, A11Y-14 | Fail / related |

## Contrast table

Computed with WCAG 2 relative luminance ((review scratch files, not kept)). Translucent colours are blended over the
background they sit on.

| Pair | Foreground | Background | Ratio | Needed | Result |
|---|---|---|---|---|---|
| Body text on card | #ffffff | #1a1a1a | 17.40 | 4.5 | pass |
| Secondary text (listing paragraphs, context rows, type column) | #cccccc | #1a1a1a | 10.84 | 4.5 | pass |
| Muted text on lighter panels (search-card date and excerpt, line numbers) | #999999 | #2d2d2d | 4.83 | 4.5 | pass (lowest text pair on patch pages) |
| Muted text on card (sidebar dates, small muted text) | #999999 | #1a1a1a | 6.11 | 4.5 | pass |
| Patch search placeholder "Search patch notes...", correction "https://" (Bootstrap's `.form-control::placeholder {opacity:1}` wins; pixel-checked as #999999) | #999999 | #2d2d2d | 4.83 | 4.5 | pass |
| Site search window placeholder, #999 at 80% on focused input | #838383 | #2d2d2d | 3.63 | 4.5 | **fail** |
| Same, during the 0.7 opacity dip of the rotation | #636363 | ~#282828 | 2.49 | 4.5 | **fail** (150 ms every 3 s) |
| Result count line, #ccc at 80% opacity | #acacac | #2d2d2d | 6.07 | 4.5 | pass |
| Result count number, gold at 80% | #d3a823 | #2d2d2d | 6.16 | 4.5 | pass |
| "posted" / "went live" tag on card | #cccccc | #1a1a1a | 10.84 | 4.5 | pass |
| Same, on search cards | #cccccc | #2d2d2d | 8.58 | 4.5 | pass |
| Text link (gold, underlined) | #d4b866 | #1a1a1a | 8.99 | 4.5 | pass |
| Text link on lighter panel | #d4b866 | #2d2d2d | 7.11 | 4.5 | pass |
| Blue link ("Cite this message", "How topics are assigned", "Clear search") | #8aa3ff | #1a1a1a | 7.26 | 4.5 | pass |
| Blue link on lighter panel | #8aa3ff | #2d2d2d | 5.75 | 4.5 | pass |
| Link against surrounding text (gold vs #ccc) | #d4b866 | #cccccc | 1.21 | n/a | underline carries 1.4.1 |
| Gold headings | #fcc721 | #1a1a1a | 11.05 | 4.5 | pass |
| Topic badge on its tint | #88aabb | #1e2a36 | 5.91 | 4.5 | pass |
| Expansion badge, Kunark (lowest) | #d3ab5c | #363f2a | 5.13 | 4.5 | pass |
| Expansion badge, Velious | #ccbbbb | #3e3c3a | 5.96 | 4.5 | pass |
| Expansion badge, PoP | #ceb04a | #472819 | 6.27 | 4.5 | pass |
| Expansion badge, Luclin | #ddbe47 | #202c4c | 7.56 | 4.5 | pass |
| Expansion badge, Classic | #cccccc | #303030 | 8.22 | 4.5 | pass |
| Expansion badge, other | #aaaacc | #26262d | 6.68 | 4.5 | pass |
| "Translated from" badge | #eebb66 | #45371b | 6.57 | 4.5 | pass |
| Patch-type badge | #cccccc | #323026 | 8.24 | 4.5 | pass |
| Search highlight `<mark>` | #000000 | #fcc721 | 13.33 | 4.5 | pass |
| Cards/List toggle, inactive | #cccccc | #2d2d2d | 8.58 | 4.5 | pass |
| Cards/List toggle, active | #000000 | #fcc721 | 13.33 | 4.5 | pass |
| Search button (darkest end of gradient) | #000000 | #d4a928 | 9.51 | 4.5 | pass |
| Selected line text | #ffffff | #48412b | 10.16 | 4.5 | pass |
| Selected line number | #fcc721 | #48412b | 6.45 | 4.5 | pass |
| Note dagger | #fcc721 | #2d2d2d | 8.74 | 4.5 | pass |
| Sidebar current message | #000000 | #fcc721 | 13.33 | 4.5 | pass |
| Correction form error text | #ff8888 | #1a1a1a | 7.57 | 4.5 | pass |
| Release row text | #ffffff | #2d2d2d | 13.77 | 4.5 | pass |
| Navbar links | #ffffff | #2d2d2d | 13.77 | 4.5 | pass |
| Footer links | #cccccc | #0f0f0f | 11.94 | 4.5 | pass |
| Disabled Previous/Next (#999 at 60% on #242424) | #6a6a6a | #242424 | 2.87 | n/a | exempt (inactive) |
| Focus ring gold on page background | #fcc721 | #0f0f0f | 12.17 | 3 | pass |
| Focus ring gold on card | #fcc721 | #1a1a1a | 11.05 | 3 | pass |
| Focus ring on a line number (inset) | #fcc721 | #2d2d2d | 8.74 | 3 | pass |
| Focus ring on a selected line number (inset) | #fcc721 | #48412b | 6.45 | 3 | pass |
| Coverage cell ring, white on `.lvl-4` | #ffffff | #fcc721 | 1.58 | 3 | **fail** |
| Coverage cell ring, white on `.lvl-3` | #ffffff | #b8911f | 2.95 | 3 | **fail** |
| Coverage cell ring, white on `.lvl-2` | #ffffff | #7a6420 | 5.72 | 3 | pass |
| Input border on card | #7b714a | #1a1a1a | 3.57 | 3 | pass |
| Input border at the light end of the search card gradient | #7b714a | #2d2d2d | 2.82 | 3 | borderline (same as round 1) |
| Focused input border | #fcc721 | #1a1a1a | 11.05 | 3 | pass |
| Context row inset bar (extra cue; text also marks the row) | #7b714a | #1a1a1a | 3.57 | 3 | pass |
| Selected line gold edge | #fcc721 | #48412b | 6.45 | 3 | pass (the background change alone, #48412b vs #2d2d2d, is 1.36, so the edge and the gold number carry the state) |
