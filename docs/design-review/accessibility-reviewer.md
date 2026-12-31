> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# Accessibility review: patch app (WCAG 2.2 AA)

Reviewer: accessibility specialist. Method: the HTML served by the review server (curl, saved under
`review/a11y/`), the templates, CSS and JS, Bootstrap 5.3 source (a local 5.3.8 copy, which behaves the same as the
5.3.3 the site loads), computed contrast ratios (`review/a11y_contrast.py`), and headless Firefox screenshots. To
measure overflow, sticky geometry and focus targets, I loaded copies of the served pages with a probe script added
(`review/a11y/p-*.html`, `s2-index.html`, `f-*.html`; screenshots `shots/a11y-*`).

## Summary

The new work is mostly careful. Text contrast passes everywhere I checked: the lowest pair is #999 on #2d2d2d at
4.83:1. Tables have captions and `scope`. The tabs use correct ARIA, and arrow keys inside the tablist do not leak to the
page, because Bootstrap stops propagation. The compare page marks differences with `<del>`/`<ins>` plus visually
hidden text. Trends tells its lines apart by dash and marker, not only colour, and has a data table. The correction
form uses a fieldset and legend, and Django 5.2 adds `aria-invalid` and `aria-describedby` for errors. The copy
buttons have names and announce through a live status region. The line-number gutter is a single tab stop with named
links. "Hide context" uses `aria-pressed`.

The defects that matter most are in the site-wide layer and in older parts of the patch index:

- Every message page, the index and the search results share the same `<title>`.
- The Left/Right arrow shortcut on message pages fires almost anywhere, with no modifier check.
- Bootstrap's own focus styles override the site's gold focus ring on tabs, Previous/Next, navbar and footer links,
  leaving a ring of about 1.3:1.
- The sticky year bar on `/patch/` covers 60% of a phone screen.
- Links inside text are marked by colour alone.
- `/patch/` has no h1, and its search box has no label.
- Some pages fail reflow at 320 px.

What I could not verify: real screen reader output (I reasoned from markup and ARIA), and focus rings as drawn,
because headless Firefox does not paint focus rings. A probe confirmed focus landed on the right element, but no ring
showed even where the CSS is correct, so the focus finding rests on the CSS cascade. I also could not confirm by hand
whether Bootstrap tooltips stay open while the pointer is over them, or how the modal restores focus; both come from
reading the source.

---

## High

### A11Y-1: Message pages, the index and search results all have the title "EQ Archives"
- **Location:** `patch/templates/patch/view_patch_message.html` (no `{% block title %}`; it sets only `og_title`);
  `patch/templates/patch/index.html` (no title block, for browse or search).
- **Evidence:** Served `<title>` on /patch/view/1999-10-28-1, /patch/view/2001-01-14-1, /patch/view/2016-08-17-1,
  /patch/ and /patch/?q=feign+death is `EQ Archives`. Listing, year, compare, trends and coverage pages do have
  descriptive titles (for example "Patch messages from 1999 - Patch History - EQ Archives").
- **User impact:** Screen readers announce the title on every page load. Previous/Next through 978 messages says "EQ
  Archives" each time. Tabs, history, bookmarks and Internet Archive captures can't be told apart. A search results
  page doesn't say what was searched.
- **WCAG:** 2.4.2 Page Titled (A).
- **Severity:** High. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Message pages: `{{ title }} - Patch History - {{ SITE_NAME }}`; add the date when the title
  isn't one, and mark context messages. Index: "Patch History - EQ Archives". Search: `"feign death": 24 results -
  Patch History - EQ Archives`.

### A11Y-2: The Left/Right arrow shortcut on message pages fires from links, line numbers and buttons, and with modifier keys
- **Location:** `view_patch_message.html` lines 769-777.
- **Evidence:** `document.addEventListener('keydown', …)` returns early only for `INPUT`/`TEXTAREA` targets (radios
  are inputs, so the correction form is safe). It does not check `altKey`/`ctrlKey`/`shiftKey`/`metaKey`,
  `defaultPrevented`, `SELECT`, `isContentEditable`, or the focused element. So ArrowLeft/ArrowRight go to another
  message when focus is on a line number (`a.pl-num`), any link, a sidebar accordion button, the "Cite this message"
  summary or the collection tooltip span. No page mentions the shortcut. The Formatted/Plain Text tabs are not
  affected: Bootstrap 5.3 Tab's `_keydown` calls `stopPropagation()`.
- **User impact:**
  - Caret-browsing users (F7) and VoiceOver users with Quick Nav off move through text with Left/Right, and
    Shift+Left/Right to select text. Both leave the page.
  - Alt+Left (browser Back) also sets `location.href` to the previous message, a race between two navigations.
  - At high zoom or 320 px, Left/Right are the keys that scroll horizontally, which A11Y-9 makes necessary on some
    pages.
  - In the line gutter, where Up/Down move between numbers, Left/Right feel like they belong to the same control,
    but they leave the page.
- **WCAG:** No SC fails strictly: 2.1.4 covers only character keys, and these are arrows. I flag it as a serious
  keyboard defect related to 2.1.1 Keyboard (scrolling and caret movement are taken away) and 3.2.1/3.2.2
  (unexpected change of context).
- **Severity:** High. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Act only when `!e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.defaultPrevented`,
  focus is on `body` (or the main card, not on a control or link), there is no text selection, and the page has no
  horizontal overflow. Better still, also offer a setting to turn it off, and mention the shortcut near
  Previous/Next. `rel="prev"`/`rel="next"` links already provide the function.

### A11Y-3: Tabs, Previous/Index/Next, navbar and footer links have an almost invisible focus ring
- **Location:** `static/css/main.css:92` sets `*:focus-visible { outline: 2px solid #fcc721 }` (specificity 0,1,0).
  Bootstrap 5.3 overrides it with higher specificity:
  - `.nav-link:focus-visible { outline:0; box-shadow: 0 0 0 .25rem rgba(13,110,253,.25) }`
  - `.btn:focus-visible { outline:0; box-shadow: var(--bs-btn-focus-box-shadow) }`
- **Evidence, computed:**
  - `.nav-link` ring: 1.30:1 on #1a1a1a, 1.26:1 on #2d2d2d, 1.28:1 on the footer's #0f0f0f. This covers the
    Formatted/Plain Text tabs, the Previous/Index/Next pills, the navbar's Database/Tools/Patch History/Wiki, and every
    footer link (all `.nav-link`). Their borders don't change on focus.
  - `.btn-outline-secondary` on `/patch/`: the ring is rgba(108,117,125,.5), 1.72:1. The index's local CSS sets
    `background-color: transparent !important`, which also cancels Bootstrap's focus background. This covers the
    JSON/CSV/RSS/"Added or corrected"/Coverage buttons and the results CSV/JSON. On message and listing pages, Download
    .txt and Hide context do get a grey background on focus, so they are more visible.
  - `btn-primary` (Search): 1.94:1. The accordion and input focus glow, gold at 25%: 1.84:1, though inputs also get
    a gold border.
- **User impact:** Keyboard users lose track of focus on the main navigation of every message: the tabs, the pills,
  the navbar.
- **WCAG:** 2.4.7 Focus Visible (AA). 1.4.11 Non-text Contrast (AA) applies to focus indicators.
- **Severity:** High. **Kind:** Defect. **Confidence:** High for the cascade and ratios (worked out from the CSS; I
  couldn't take a screenshot, see the summary).
- **Recommendation:** Restore the site ring:
  `.nav-link:focus-visible, .btn:focus-visible, .accordion-button:focus-visible { outline: 2px solid var(--accent-color) !important; outline-offset: 2px; box-shadow: none; }`.
  Or set Bootstrap's `--bs-focus-ring-*`, `--bs-btn-focus-box-shadow` and `--bs-accordion-btn-focus-box-shadow`
  variables to a gold ring at full opacity.

### A11Y-4: The sticky year bar on /patch/ covers most of a phone screen and hides focused cards
- **Location:** `index.html` `.year-nav-sticky` (sticky, `top: 80px`, or 60px under 768px, z-index 100) and
  `.year-group-header` (sticky, `top: 140px`, or 100px, z-index 99).
- **Evidence:** With the page scrolled into 2020 (`shots/a11y-s2-index-390.png`, probe line "stickyNav top=60
  bottom=506"), the 29-year button block is 446 px tall. With the 64 px navbar, the sticky layers take the top 506 of
  844 px (60%). The year header sticks at 100 px, inside the bar's area and underneath it, so it is never visible.
  At 1440×900 the layers take 0-232 px and the year header still sits under the bar (`shots/a11y-s2-index-1440.png`).
  At 400% zoom (320×225 CSS px) the bar is taller than the viewport.
- **User impact:** As keyboard focus moves through the cards, the browser scrolls each focused card to the top of the
  viewport, behind the sticky layers, so the focused element is fully hidden. Low-vision zoom users get a sliver of
  content to read.
- **WCAG:** 2.4.11 Focus Not Obscured (Minimum) (AA, new in 2.2); 1.4.10 Reflow (AA).
- **Severity:** High. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Don't make the year bar sticky below about 992 px wide or about 700 px tall. Use a horizontal
  one-line scroller or a `<select>` "Jump to year" instead. Remove the sticky year header, or set it under the bar's
  real height. Set `scroll-padding-top` on `html` to the sticky stack's height so focused items land below it.

---

## Medium

### A11Y-5: Links inside text are distinguished by colour alone
- **Location:** `main.css:2059` `.card a { color: #d4b866 !important; text-decoration: none; }`, used across
  patch pages. View page: `.patch-content a { text-decoration: none }`, `.card .pl-hint a`.
- **Evidence, computed link-to-text contrast (needs 3:1 when there is no other cue):**
  - #d4b866 against white body text: 1.94:1.
  - #8aa3ff against #ccc (`.pl-hint`, "…are in the Plain Text tab."): 1.49:1.
  - #8aa3ff against white in the Formatted message body: 2.40:1. 43 of the 978 messages contain URLs (JSON export).
- **Instances:**
  - Index search help: "See how often a term appears each year".
  - Listing pages: "see how topics are assigned", "see about sources".
  - Login: "Create an account".
- **Contrast with good practice:** Provenance, correction and compare-header links are underlined, so the treatment
  is inconsistent.
- **WCAG:** 1.4.1 Use of Color (A).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Underline links inside text blocks (`.card p a, .patch-content a, .form-text a { text-decoration: underline }`).
  Standalone navigation links and table cells can stay plain.

### A11Y-6: /patch/ has no h1, and patch pages skip heading levels
- **Location:** `index.html` (h5 "Search EverQuest Patch History", h5 for the browse heading, an h6 per year and per
  expansion); `view_patch_message.html` lines 647-713 and 730.
- **Evidence:**
  - Outline of /patch/: 6 h5 and 63 h6, no h1. Search results: h5 then h6.
  - Message page: h1, h2 "Source", then h5 "Patch history in 1999", then twelve h2 month names. "Referenced in This
    Patch" is an h2 with h6 children. The footer uses h5.
- **User impact:** A screen reader's heading list for the main archive page starts at level 5 and doesn't name the
  page. On message pages, the twelve month h2s rank equal to "Source" and clutter navigation.
- **WCAG:** 1.3.1 Info and Relationships (A); 2.4.6 Headings and Labels (AA). The heading-level advice is best
  practice.
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:**
  - /patch/: h1 "EverQuest Patch History"; the search card and the browse card as h2; years as h3.
  - Message sidebar: "Patch history in 1999" as h2. The months don't need to be headings; Bootstrap's accordion
    works with buttons alone, or make them h3.
  - "Referenced in This Patch": use h3 children.

### A11Y-7: The /patch/ search box has only a placeholder, no label
- **Location:** `index.html` line 489.
- **Evidence:** `<input type="text" name="q" placeholder="Search patch notes..." aria-describedby="search-help">`,
  with no `<label>` or `aria-label`. Every other field in the form has a visible label.
- **User impact:** The accessible name comes from the placeholder fallback only. The prompt disappears once text is
  typed. Speech-input users have no stable name to say.
- **WCAG:** 3.3.2 Labels or Instructions (A); 1.3.1 (A); 4.1.2 Name, Role, Value relies on the fallback.
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Add a visible `<label for="q">Words or phrase</label>`, or at least a `visually-hidden` one.
  Use `type="search"`.

### A11Y-8: The "Credited to…" source filter reloads the page as soon as its value changes
- **Location:** `index.html` line 728: `<select … onchange="this.form.submit()">`.
- **Evidence:** The Show button exists only inside `<noscript>`.
- **User impact:** In Firefox and Chrome on Windows, pressing Down on a closed, focused select changes its value, so
  the first arrow press navigates. Keyboard and screen reader users can't browse the list of sources without leaving
  the page.
- **WCAG:** 3.2.2 On Input (A).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Always show a "Show" button, or turn the sources into links like the "Browse by source
  credited" strip lower on the page.

### A11Y-9: Pages don't reflow at 320 CSS px
- **Location:** listing pages (`includes/listing_table.html`) and `/patch/`.
- **Evidence (probe, `shots/a11y-p-tops.png`, `shots/a11y-p-index-crop.png`, `shots/a11y-y1999-320.png`):**
  - /patch/year/1999/: `table.listing-table` reaches 523 px, and the whole page scrolls sideways (scrollWidth 523).
    The Type and Source columns are cut off at the card's edge.
  - The same table is used on tag and source pages.
  - /patch/: scrollWidth 375, caused by `form.source-pick` (the select sizes to its longest option) and
    `.view-selector`. The "Added or corrected" button's text overflows its border.
  - /patch/?q=: 324 px (`.results-actions`).
- **Fine:** Message pages, compare, trends and coverage pass. Coverage tables sit in `overflow-x: auto` wrappers.
- **WCAG:** 1.4.10 Reflow (AA). The data-table exception allows the table itself to scroll, not the whole page.
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Wrap listing tables in a scroll container with `tabindex="0"`, a `role="region"` and a label.
  Better: below about 576 px, show each row as a block (date and type on one line, title, source). Give the source
  select `max-width: 100%`, and let the view selector and export buttons wrap.

### A11Y-10: Line-number selection isn't exposed to assistive technology
- **Location:** `view_patch_message.html` lines 856-913, `patch/templatetags/patch_lines.py`.
- **Evidence:**
  - Activating a number adds the `.pl-selected` class and calls `history.replaceState`. No attribute changes
    (`aria-current`/`aria-pressed`) and nothing is written to `#pl-status`, which is used only after a copy.
  - The citations update silently.
  - The hint is attached by `aria-describedby` to the `<pre>`, which isn't focusable, so it is rarely read. The line
    links don't reference it.
  - Up/Down/PageUp/PageDown/Home/End roving works (one tab stop) but isn't documented.
  - Range selection needs Shift+Enter, which the hint calls "shift-select".
- **User impact:** A screen reader user who presses Enter on "Line 5" gets no confirmation that the line was selected,
  that the address changed, or that the citation now points at line 5.
- **WCAG:** 4.1.2 Name, Role, Value (A); 4.1.3 Status Messages (AA).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** Medium (reasoned from markup; no screen reader to test).
- **Recommendation:**
  - On select, set `aria-current="true"` on the selected numbers and write "Line 5 selected; the address and
    citations link to it" (or "Lines 5-9 …") to `#pl-status`.
  - Point the hint at the first line link (or every one): "Up and Down move between lines; Shift+Enter selects a
    range".

### A11Y-11: The search modal loses focus on close, and "/" is a single-key shortcut that can't be turned off
- **Location:** `static/js/search.js` lines 265-319.
- **Evidence:**
  - The `shown.bs.modal` handler stores `document.activeElement.id`. By then Bootstrap's FocusTrap has focused the
    modal itself, so the stored id is `searchModal`.
  - On `hidden`, the script focuses the hidden modal, and focus falls to `<body>`. The navbar search button has no id
    anyway.
  - The modal is opened by script, so Bootstrap's own return of focus (only for `data-bs-toggle` openers) doesn't
    run.
  - The homepage box (`openSiteSearch`) restores focus correctly.
  - The "/" handler checks only INPUT/TEXTAREA (not SELECT or contenteditable), and there is no way to turn it off.
- **User impact:** After Escape, a keyboard user is sent to the top of the document, mid-message. Speech-input users
  can open search by accident.
- **WCAG:** 2.4.3 Focus Order (A); 2.1.4 Character Key Shortcuts (A).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** Medium for focus (from the Bootstrap 5.3 source); High for
  the "/" shortcut.
- **Recommendation:** Store the element focused before `searchModal.show()`, in the click and keydown handlers, and
  refocus it on `hidden`. Require a modifier for the shortcut (for example Ctrl+K), or give it an off switch, or act
  on "/" only when focus is on `body`.

### A11Y-12: The search modal's ARIA, live region and history controls are broken
- **Location:** `templates/includes/search-modal.html`; `search.js` lines 168-215, 640-660, 806-824.
- **Evidence:**
  - `role="searchbox"` with `aria-expanded` and `aria-owns="searchResults"`, pointing at a `role="region"`. Neither
    attribute is valid on searchbox.
  - Results are `role="option"` links inside `role="group"`, with no listbox.
  - The arrow-key highlight sets only the `.active` class (no `aria-activedescendant`).
  - The whole `#searchResults` is `aria-live="polite"` and is replaced through `innerHTML` on every search. A
    separate announcer also speaks.
  - Recent searches: "Clear All" is a `<span onclick>`; the remove control is an `<i>` with a click handler and only a
    `title`.
  - The "Popular Searches" chips are `<span>`s with click handlers.
  - The placeholder rotates every 3 s indefinitely, with no pause, and is the only visible label.
- **User impact:** Screen readers may read the full results list after each keystroke. The highlighted option isn't
  exposed as active. History can't be cleared or edited by keyboard.
- **WCAG:** 4.1.2 (A); 4.1.3 (AA); 2.1.1 Keyboard (A); 2.2.2 Pause, Stop, Hide (A) for the rotating placeholder.
- **Severity:** Medium. **Kind:** Defect. **Confidence:** Medium.
- **Recommendation:**
  - Use the ARIA combobox pattern: `role="combobox"`, `aria-controls` pointing to a `role="listbox"`, and
    `aria-activedescendant`.
  - Remove `aria-live` from the results container and announce only "N results".
  - Make Clear All, remove and the popular chips `<button>`s with names.
  - Stop rotating the placeholder.

### A11Y-13: The collection tooltip on message pages can't be dismissed and covers content
- **Location:** `view_patch_message.html` lines 450-454 (`span.collection-name`, `tabindex="0"`,
  `data-bs-toggle="tooltip"`); `patch/templates/patch/base.html` initialises Bootstrap tooltips.
- **Evidence:**
  - Bootstrap 5.3 tooltips have no Escape handler: the only Escape handlers in the bundle are for dropdown, modal and
    offcanvas.
  - The text, `collection_rule`, is about 450 characters in a 200 px-wide tooltip, so roughly 20 lines over the
    header.
  - On show, Bootstrap replaces `aria-describedby="collection-what"` with the tooltip's id, and on hide it removes the
    attribute. The hidden span is then never used again; the description is still read while the tooltip shows.
  - The span looks like a link (gold, dotted underline) but does nothing when activated.
- **User impact:** Keyboard and magnifier users can't hide the tooltip without moving focus. It looks like a control.
- **WCAG:** 1.4.13 Content on Hover or Focus (AA, dismissible). Whether the tooltip stays open while hovered was not
  verified.
- **Severity:** Medium. **Kind:** Defect. **Confidence:** Medium.
- **Recommendation:** Use a `<details>` or a toggle button with a disclosure ("What's patch history?"), or close
  the tooltip on Escape. Keep the text in the page for screen readers.

### A11Y-14: View toggles and active filters expose their state only visually, and year links don't move focus
- **Location:** `index.html` lines 577-582, 689-698, 711-722, 746-755, 951-963.
- **Evidence:**
  - The Cards/Compact/Expansions and Cards/List buttons have no `aria-pressed`. State is shown by gold fill only.
  - The active topic filter and the "Any"/"No source yet" source links have no `aria-current`, while the Collection
    links do have it.
  - The highlighted year in the sticky bar is set only through a class.
  - The year-bar click handler calls `preventDefault()` and then `scrollIntoView({behavior:'smooth'})`. It doesn't
    move focus or update the hash, so the next Tab goes to the next year button, not into that year.
- **WCAG:** 4.1.2 (A); 1.3.1 (A); 2.4.3 Focus Order (A).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:**
  - Add `aria-pressed` to the view buttons.
  - Add `aria-current="true"` to every active filter.
  - In the year handler, set `tabindex="-1"` on the year heading and focus it with `preventScroll` (or just let the
    hash link work natively), and honour `prefers-reduced-motion`.

### A11Y-15: The home page's "Patch notes by year" bars are about 10 px wide on phones
- **Location:** `accounts/templates/accounts/index.html` lines 87-108; `static/css/home.css` (`.home-chart-column`
  `flex: 1; min-width: 0`).
- **Evidence:** At 390 px, 29 columns share about 294 px (`shots/a11y-home-390.png`), so each link is about 10 px wide
  with no gaps. The home page has no other per-year link ("Browse all patch notes" is not equivalent).
- **WCAG:** 2.5.8 Target Size (Minimum) (AA).
- **Severity:** Medium. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Below about 576 px, add a list of year links under the chart (the "Browse by year" chips from
  /patch/ would do), or scroll the chart sideways with columns at least 24 px wide.

---

## Low

### A11Y-16: Other target sizes on the message page
- **Location:** `view_patch_message.html` `.pl-copy` (`1.3em` of 14.4 px, about 18.7 px) and `.pl-num`.
- **Evidence:**
  - The copy-link button's 24 px circle overlaps the line-number link next to it: the button ends near x=22 px and
    the number starts at x=23 px.
  - Line numbers are 21.6 px tall with no gap between them. They probably fall under 2.5.8's exception for targets
    constrained by the line height of text.
- **WCAG:** 2.5.8 (AA), borderline.
- **Severity:** Low. **Kind:** Defect. **Confidence:** Medium.
- **Recommendation:** Make `.pl-copy` 24×24, or move it into the gutter with 2 px or more of space.

### A11Y-17: Navigation landmarks aren't labelled
- **Location:** `templates/includes/navbar.html` (`<nav class="navbar">`, no label); `view_patch_message.html` line
  416 (Previous/Index/Next `<nav>`, no label).
- **Evidence:** A message page's landmark list shows two "navigation" entries with no names. Listing and compare pages
  do label theirs ("Other years", "What to compare").
- **WCAG:** 1.3.1 (A), best practice. Labelling landmarks is an ARIA practice, not a strict failure.
- **Severity:** Low. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Add `aria-label="Site"` and `aria-label="Messages"`. Consider `rel="prev"`/`rel="next"` on
  Previous/Next, matching the year pages.

### A11Y-18: Links that open a new tab are marked inconsistently
- **Location:** source and copy links on message, compare and coverage pages (`target="_blank"`); footer links.
- **Evidence:** The navbar's Wiki link has an icon and "(opens in new tab)" in visually hidden text. Source links and
  footer links open new tabs with no notice.
- **WCAG:** 3.2.5 (AAA) and technique G201 (advisory). Not an AA failure.
- **Severity:** Low. **Kind:** UX problem. **Confidence:** High.
- **Recommendation:** Use the Wiki link's pattern, or open archive sources in the same tab.

### A11Y-19: Nothing honours prefers-reduced-motion
- **Location:** No `prefers-reduced-motion` rule anywhere in `static/css` or the patch templates.
- **Evidence:** The index's smooth `scrollIntoView`, card hover `translateY`/`translateX`, the page progress bar,
  the 3 s rotating placeholder, and the search loading animation.
- **WCAG:** 2.3.3 (AAA), advisory. The rotating placeholder is covered under A11Y-12 (2.2.2).
- **Severity:** Low. **Kind:** Opportunity. **Confidence:** High.
- **Recommendation:** Add a global `@media (prefers-reduced-motion: reduce)` block that turns off transitions and
  transforms and uses `behavior:'auto'`.

### A11Y-20: "Hide context" gives no feedback and leaves counts out of date
- **Location:** `patch/templates/patch/listing.html` lines 26-29 and 55-69.
- **Evidence:** The button pattern is correct: hidden without JS, `aria-pressed`, `aria-controls`. On tag and source
  pages, the per-year h2 counts ("1999 (36)") and the summary counts don't change when rows are hidden. A year with
  only context rows becomes an empty table under its heading. Nothing is announced.
- **WCAG:** None failed; related to 4.1.3.
- **Severity:** Low. **Kind:** UX problem. **Confidence:** High.
- **Recommendation:** Update the visible counts, or announce "12 context messages hidden" in a status region. Hide a
  year's heading when all of its rows are hidden.

### A11Y-21: /patch/ is very heavy for assistive technology
- **Location:** `index.html`.
- **Evidence:** 2.3 MB of HTML, 11,002 elements and 2,951 links. All messages are rendered three times (cards,
  compact, expansions), two of them hidden by CSS. About 60 tab stops (years, topics, sources, exports) come before
  the first message.
- **User impact:** Screen readers build a slow virtual buffer, and keyboard users face a long tab sequence. The skip
  link and the static year pages reduce the problem.
- **WCAG:** None failed (2.4.1 is met by the skip link).
- **Severity:** Low. **Kind:** Opportunity. **Confidence:** High.
- **Recommendation:** Render one list and link to the year pages, which already exist and are the permanent,
  crawlable addresses.

### A11Y-22: Typing in the home search box opens a dialog and moves focus
- **Location:** `accounts/templates/accounts/index.html` lines 116-150.
- **Evidence:** The first printable key, or any `input` event, opens the modal and moves focus into it. It has
  `aria-haspopup="dialog"`, but the field gives no visible warning.
- **WCAG:** 3.2.2 On Input (A), arguable.
- **Severity:** Low. **Kind:** UX problem. **Confidence:** Low.
- **Recommendation:** Make it a button styled as a field ("Search the archive…"), so activating it clearly opens the
  dialog.

### A11Y-23: The coverage grid's focus ring is faint on bright cells
- **Location:** `patch/templates/patch/coverage.html` line 32 (`outline: 2px solid #fff; outline-offset: -2px`).
- **Evidence:** White against the `.lvl-4` cell colour #fcc721 is 1.57:1; against `.lvl-3` #b8911f it is about
  2.6:1.
- **WCAG:** 1.4.11 / 2.4.7 (AA), partial.
- **Severity:** Low. **Kind:** Defect. **Confidence:** High.
- **Recommendation:** Use a two-tone ring, for example `outline: 2px solid #000; box-shadow: 0 0 0 4px #fff`.

---

## Contrast table (computed; WCAG 2 relative luminance)

| Pair | Ratio |
|---|---|
| #999 muted text on #2d2d2d (card meta, placeholders, line numbers) | 4.83 (pass) |
| #999 on #1a1a1a | 6.11 |
| Link #8aa3ff on #1a1a1a / #2d2d2d | 7.26 / 5.75 |
| Card link #d4b866 on #2d2d2d | 7.11 |
| Topic badge #8ab on its tint | 5.91 |
| Expansion badges (lowest: Kunark #D3AB5C) | 5.13 |
| Translated badge | 6.57 |
| Compact date #ccc at 80% opacity on #242424 | 6.68 |
| Link vs text: #d4b866 vs #fff; #8aa3ff vs #ccc; #8aa3ff vs #fff | 1.94; 1.49; 2.40 (fail 1.4.1 without underline) |
| `.nav-link` focus ring | 1.26-1.30 (fail) |
| `.btn-outline-secondary` focus ring on the index | 1.72 (fail) |
| Gold 25% focus glow (inputs, accordion) | 1.84; inputs also turn their border gold |
| Site focus ring #fcc721 on #1a1a1a / #2d2d2d | 11.05 / 8.74 |
| Form border #7b714a on #2d2d2d / #1a1a1a | 2.82 / 3.57 (borderline 1.4.11 at the light end of the index card gradient) |
| Selected line: 3 px gold edge on #2d2d2d | 8.74 (a passing state indicator) |
