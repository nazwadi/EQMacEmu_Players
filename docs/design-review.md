# Design review: the EverQuest patch-history archive

**Date:** December 30, 2026 · **Code reviewed:** commit f47f22d1, plus the bug fixes described in section 4.1
**Scope:** the patch app (`/patch/…`) and the site chrome a patch visitor sees (navbar, footer, home page). The other
apps are out of scope: the owner wants the web application to be just the patch app.
**Method:** six specialists reviewed the running app independently and in parallel. They used a local review server
with the debug toolbar off, headless Firefox at 1440×900, 768×1024, 390×844 and 320 px (scrolled states and
JavaScript-off runs included), and read-only access to the templates, CSS, JavaScript and views. Their full reports,
with the evidence for every finding, are appendices in [`docs/design-review/`](design-review/):

| Discipline | Prefix | Report | Findings |
|---|---|---|---|
| HCI / usability research | HCI- | [hci-researcher.md](design-review/hci-researcher.md) | 21 |
| UX architecture | UXA- | [ux-architect.md](design-review/ux-architect.md) | 18 |
| Visual / UI design | VIS- | [visual-designer.md](design-review/visual-designer.md) | 22 |
| Accessibility (WCAG 2.2 AA) | A11Y- | [accessibility-reviewer.md](design-review/accessibility-reviewer.md) | 23 |
| Product / end-user advocacy | PRD- | [product-advocate.md](design-review/product-advocate.md) | 18 |
| Frontend engineering | FE- | [frontend-reviewer.md](design-review/frontend-reviewer.md) | 17 |

All counts in this document come from the **development copy** of the database (978 messages: patch history 933,
context 45). They should match production closely but haven't been checked against it.

**Finding format.** Every finding in the appendices gives Finding, Location, Evidence, User impact, Severity
(Critical/High/Medium/Low), Recommendation, Confidence (High/Medium/Low) and Kind:

- **Defect:** an objective usability or accessibility defect.
- **UX problem:** a likely user-experience problem.
- **Preference:** a subjective visual preference.
- **Opportunity:** an improvement opportunity.

---

## 1. Executive summary

The archive's core is strong, and its problems are in getting to the messages, not in the messages themselves.

- **What works:** the message page is the best research tool these users have. It gives the original text with line
  numbers and line links, says plainly whether a date is the posting or go-live date, and shows the credited source,
  the copies and the notes. The year tables, the compare view and the fixed listing pages are well suited to
  researchers. All of the newer pages are server-rendered, small, and work without JavaScript.
- **What didn't work:** the panel found **31 objective bugs**. One was critical: the site-wide search failed for
  every query, on production too. Two broke the owner's accuracy rule: the Formatted tab changed a message's
  structure, and exports stamped every date with a time zone and an invented midnight. All 31 are now fixed on dev,
  are not yet committed, and are listed in section 4.1.
- **What remains is mainly structural:**
  1. **The front door faces the wrong way.** `/patch/` is a 2.3 MB page that draws the whole archive three times and
     opens on December 2026 hotfixes. The fixed year, topic and source pages, which suit researchers far better, are
     linked only from below every card. Every main entry point leads to the big page.
  2. **Each facet has two or three destinations** with different scopes, counts and sort orders (a `?tag=` filter on
     `/patch/` versus `/patch/tag/<t>/`, for example).
  3. **The site isn't yet "just the patch app".** The navbar, home page and footer present a game database with a
     patch section, and the patch section has no navigation of its own.
  4. **Provenance doesn't travel with citations.** The generated citation names the archive but not the credited
     source. The provenance block sits below the full text, and notes about specific lines don't link to them.
  5. **Date reliability is invisible outside the message page.** 960 of 978 messages have an unknown date basis, and
     the messages that settle a date aren't connected to each other.

**Top recommendations, in order:**

1. Make `/patch/` a short front page: search, the years with counts, topics, sources and a small "latest" block.
   Make the fixed pages the browse structure (C1, C2).
2. Add an archive-mode setting that makes the site the patch archive, without removing the server-era tools other
   operators use (C3).
3. Put a one-line provenance summary in the message header, link line-specific notes to their lines, and build the
   citation from the credited source (C4).
4. Add month anchors to year pages and show date basis in lists (C5, C7).
5. Settle the topic slugs before more links to them exist (C10). This one is time-sensitive.

## 2. Overall UX/HCI assessment

**Rating, as a research tool, after the bug fixes: fair, with a good core.** A researcher who lands on a message page
is well served. A researcher who starts at the front door, or who wants to answer "what changed in month X", is not.

| Area | Assessment |
|---|---|
| **Content fidelity** | Strong. The plain text is shown as written, with line anchors. The Formatted tab now keeps the original's structure (B2). No message's stored text was changed by this review. |
| **Provenance and honesty** | Strong data, weak presentation. The credited source, copies, notes and date basis are all recorded and shown, but at the bottom of the page and not in citations or lists. |
| **Findability** | Weak. Search works and now shows its matches (B7), but it is literal, has no oldest-first order and no paging (548 results for "fixed" on one page). Browsing starts on the wrong page. |
| **Information architecture** | Weak. There are two parallel structures that never meet (see C2). Labels collide: "Patch History" is the app, one of the two collections and a home-page card. |
| **Visual design** | Mixed. Colour and contrast are good (body text 17:1, gold 11:1). Layout, hierarchy and component consistency are not: inline CSS in each template restyles the same parts differently. |
| **Accessibility** | Was poor, now fair. The worst defects (invisible focus rings, no page titles, colour-only links, reflow failures, hijacked arrow keys) are fixed. Line-number selection isn't announced, and several controls expose state only visually. |
| **Mobile** | Was broken, now usable. Tables no longer overflow and the year bar is short. The plain-text reader is narrow (about 24 characters at 390 px) because of nested padding. |
| **Preservation and crawlability** | Good for the new pages (fixed addresses, sitemap, readable without JavaScript). The big `/patch/` page is the weak spot: 2.3 MB, and with JavaScript off it showed every message twice (fixed, B27). |
| **Performance** | Fine except `/patch/` (0.37 s on the server, 11,002 elements) and search with no paging. Anonymous pages can't be cached (they set a CSRF cookie). |

The reviewers agreed far more than they disagreed. Thirteen of the 31 bugs were found independently by two or more
specialists. The structural verdict ("the front door faces the wrong way") came from four of the six.

## 3. Findings by specialist discipline

Status key: **Fixed (Bn)** is fixed on dev as bug *n* (section 4.1), not yet committed. **Open** is not acted on.
**Partly** means the bug part is fixed and a design part is open. **Owner** means it needs the owner's decision.
Each row is summarised; the evidence is in the appendix.

### 3.1 HCI / usability research

The message page is strong: line anchors in the HTML, honest wording about date reliability, detailed provenance
and a good compare view. The problems are in how researchers reach a message and whether they can trust what they
cite.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| HCI-1 | Site-wide search fails for every query; its patch results disagree with the patch page | Critical | Defect | High | Fixed (B1) |
| HCI-2 | Search excerpts cut off the match they exist to show | High | Defect | High | Fixed (B7) |
| HCI-3 | Topic and source filters silently disappear once you search | High | Defect | High | Fixed (B8) |
| HCI-4 | Default "Patch history" scope gives a dead-end "No patches found" when context has the answer | High | UX problem | High | Open (C6) |
| HCI-5 | Provenance sits below the text; a line missing from the credited source is unmarked | High | UX problem | High | Open (C4) |
| HCI-6 | The citation names the archive as publisher and leaves out the source and the date caveat | High | Defect | High | Open (C4) |
| HCI-7 | On phones, controls bury content and a sticky year bar takes over half the screen | High | Defect | High | Partly: bar fixed (B10); controls open (C1) |
| HCI-8 | "What changed in month X" has no first-class route | Medium | UX problem | High | Open (C7) |
| HCI-9 | Sort order changes between views; search has no oldest first | Medium | UX problem | High | Open (C6) |
| HCI-10 | Duplicated controls on `/patch/`; the collection rule is repeated on six pages | Medium | UX problem | High | Open (C1) |
| HCI-11 | Arrow keys leave the message page from anywhere, Alt+Left included | Medium | Defect | Medium | Fixed (B5) |
| HCI-12 | Line links give little feedback; ranges are impossible on touch screens | Medium | UX problem | High | Open (C16) |
| HCI-13 | "Source" suggests origin; the site means "earliest copy found" | Medium | UX problem | Medium | Open (C8) |
| HCI-14 | Date reliability only on the message page; times shown two ways, no time zone | Medium | UX problem | Medium | Open (C5) |
| HCI-15 | History and context look alike on a message page; navigation silently follows the collection | Medium | UX problem | High | Open (C9) |
| HCI-16 | Reporting a correction loses the reader's place and selected lines | Medium | UX problem | High | Open (C17) |
| HCI-17 | "Hide context" gives weak feedback and forgets its state | Low | UX problem | High | Open (C18) |
| HCI-18 | Compare is hard to find and hard to scan | Low | Opportunity | Medium | Open (C21) |
| HCI-19 | The index's JSON/CSV download more than the page shows | Low | UX problem | High | Fixed (B14) |
| HCI-20 | View switchers aren't remembered and mix layout with grouping | Low | UX problem | High | Open (C18) |
| HCI-21 | Literal search, no help with spelling variants ("life tap" vs "lifetap") | Low | Opportunity | Medium | Open (C6) |

### 3.2 UX architecture

There are two parallel structures that never meet. The older one is `/patch/`, filtered by query string. The newer
one is the fixed-address year, tag and source pages. The fixed pages are good, but every main entry point leads to
the old one. The appendix includes a full route map and a table of the seven main journeys with click counts.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| UXA-1 | The fixed listing pages are hidden behind the 2.3 MB all-messages page | High | UX problem | High | Open (C1); home chart fixed (B31) |
| UXA-2 | Every facet has two or three destinations with different scope, counts and order | High | UX problem | High | Partly: count labels (B13); open (C2) |
| UXA-3 | Message, index and search pages all titled "EQ Archives" | High | Defect | High | Fixed (B4) |
| UXA-4 | Search and filters don't combine | High | Defect | High | Fixed (B8) |
| UXA-5 | The chrome contradicts "just the patch app"; the patch section has no navigation | High | Opportunity | High | Open (C3) |
| UXA-6 | "Patch History" names the app, a collection and a home card; "Collection" means two things | Medium | UX problem | High | Open (C8) |
| UXA-7 | The topic index is a methodology page; slugs don't match labels; one topic covers 73% | Medium | UX problem | High | Owner (C10) |
| UXA-8 | Source pages don't describe the source or show its copies | Medium | UX problem | High | Open (C11) |
| UXA-9 | Search scent and return path: the message doesn't show the terms; "Index" loses the search | Medium | UX problem | High | Partly: excerpts (B7); open (C6) |
| UXA-10 | Context and patch history are disconnected in navigation | Medium | Opportunity | High | **Rejected in part** (section 5, T6) |
| UXA-11 | No exports or feeds on listing pages; index export didn't match the list | Medium | UX problem | High | Partly (B14); open (C12) |
| UXA-12 | Expansion and message type aren't browsable facets | Medium | Opportunity | Medium | Open (C13, already deferred) |
| UXA-13 | Large lists have no in-page wayfinding | Medium | UX problem | High | Open (C7) |
| UXA-14 | Sort order inconsistent; no "oldest first" in search | Low | UX problem | High | Open (C6) |
| UXA-15 | Duplicated controls and repeated rule text on the index | Low | UX problem | High | Open (C1) |
| UXA-16 | Coverage drills into noindex searches rather than the fixed pages | Low | UX problem | High | Open (C7) |
| UXA-17 | The correction journey loses the visitor's place | Low | UX problem | High | Open (C17) |
| UXA-18 | Trends, compare and feeds are reachable only by incidental links | Low | Opportunity | Medium | Open (C3) |

### 3.3 Visual / UI design

The basic colours work: body text is 17:1 and gold is 11:1, and the plain-text reader with line numbers is well
made. The problems were layout (phone overflow, sticky bars) and how the CSS is put together: global rules written
for login cards set the patch pages' look by accident.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| VIS-1 | Listing tables overflow the screen on phones | High | Defect | High | Fixed (B9) |
| VIS-2 | Sticky year bar covers over half a phone screen and hides the year headers | High | Defect | High | Fixed (B10) |
| VIS-3 | Search cards cut off the highlighted match (22 of 23) | High | Defect | High | Fixed (B7) |
| VIS-4 | `/patch/` shows no message in the first screen; four control rows first | High | UX problem | High | Open (C1) |
| VIS-5 | The message page's year sidebar slides over the navbar | Medium | Defect | Medium | Fixed (B11) |
| VIS-6 | Links look different depending on which box they're in | Medium | Defect | High | Fixed (B15) |
| VIS-7 | Title styling comes from global login-card rules | Medium | Defect | High | Fixed (B15) |
| VIS-8 | Decorative Menuetto used for titles that carry dates; site name in two typefaces | Medium | UX problem | High | Owner kept Menuetto for titles (T9); wordmark open (C19) |
| VIS-9 | Message header: seven centred lines, the date three times, a label that looks like a link | Medium | UX problem | High | Open (C9) |
| VIS-10 | Formatted tab: list items 32 px apart, literal asterisks, about 110 characters per line | Medium | UX problem | High | Open (C15) |
| VIS-11 | Plain-text reader about 24 characters wide on phones | Medium | UX problem | High | Open (C14) |
| VIS-12 | Tablet search form fields truncated | Medium | Defect | High | Fixed (B12) |
| VIS-13 | The same components look different on each page | Medium | Defect | High | Open (C19) |
| VIS-14 | No site name in the navbar below 992 px | Medium | UX problem | High | Fixed (B28) |
| VIS-15 | Global `.btn {height:38px}` misaligns small buttons | Low | Defect | High | Fixed (B16) |
| VIS-16 | Bootstrap Icons used but never loaded | Low | Defect | High | Fixed (B6) |
| VIS-17 | About 12 near-identical small font sizes; much text is 11–12 px | Low | Opportunity | High | Open (C19) |
| VIS-18 | Redundant data in cards and tables | Low | Opportunity | High | Open (C9) |
| VIS-19 | Message type and context status barely visible in lists | Low | Opportunity | Medium | Open (C9) |
| VIS-20 | Inline code is off-palette pink at about 3.7:1 | Low | Defect | High | Fixed (B17) |
| VIS-21 | Smaller layout slips (negative margins, unlabelled heat-map bins) | Low | Defect | High | Open (C19) |
| VIS-22 | Pure white long-form text on near-black | Low | Preference | Medium | Open (C19) |

### 3.4 Accessibility (WCAG 2.2 AA)

Text contrast passes everywhere it was computed (lowest 4.83:1). The compare, trends and correction pages, the copy
buttons' announcements, and the table captions and headers are done well. The defects were in focus, keyboard
handling, structure and reflow. There was no screen reader available, so screen-reader findings are reasoned from
the markup. Headless Firefox doesn't draw focus rings, so the focus findings rest on the CSS and computed ratios.
WCAG criteria are listed in section 9.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| A11Y-1 | Every message, index and search page titled "EQ Archives" | High | Defect | High | Fixed (B4) |
| A11Y-2 | Arrow shortcut fires from links, line numbers and buttons, and with modifiers | High | Defect | High | Fixed (B5) |
| A11Y-3 | Focus ring about 1.3:1 on tabs, pills, navbar and footer links | High | Defect | High | Fixed (B19) |
| A11Y-4 | Sticky year bar covers 60% of a phone screen and hides focused cards | High | Defect | High | Fixed (B10) |
| A11Y-5 | Links in text distinguished by colour alone (1.94:1, 1.49:1) | Medium | Defect | High | Fixed (B15) |
| A11Y-6 | `/patch/` has no h1; headings skip levels | Medium | Defect | High | Fixed (B22) |
| A11Y-7 | `/patch/` search box has only a placeholder | Medium | Defect | High | Fixed (B20) |
| A11Y-8 | "Credited to…" filter reloads on change | Medium | Defect | High | Fixed (B21) |
| A11Y-9 | Pages don't reflow at 320 px (523 px wide) | Medium | Defect | High | Fixed (B9, B23) |
| A11Y-10 | Line-number selection isn't exposed to assistive technology | Medium | Defect | Medium | Open (C16) |
| A11Y-11 | Search window loses focus on close; "/" is a single-key shortcut with no off switch | Medium | Defect | High | Partly: focus fixed (B25); "/" open (C18) |
| A11Y-12 | Search window ARIA, live region and history controls broken; placeholder rotates every 3 s | Medium | Defect | Medium | Partly: roles, live region, buttons (B18, B25); combobox and rotation open (C18) |
| A11Y-13 | Collection tooltip can't be dismissed | Medium | Defect | Medium | Fixed (B24) |
| A11Y-14 | View toggles and active filters expose state only visually; year links don't move focus | Medium | Defect | High | Open (C18) |
| A11Y-15 | Home year bars about 10 px wide on phones | Medium | Defect | High | Open (C18) |
| A11Y-16 | Copy-link button and other small targets | Low | Defect | Medium | Open (C16) |
| A11Y-17 | Navigation landmarks unlabelled | Low | Defect | High | Open (C18) |
| A11Y-18 | New-tab links marked inconsistently | Low | UX problem | High | Open (C18) |
| A11Y-19 | Nothing honours prefers-reduced-motion | Low | Opportunity | High | Open (C18) |
| A11Y-20 | "Hide context" gives no feedback and leaves counts out of date | Low | UX problem | High | Open (C18) |
| A11Y-21 | `/patch/` is very heavy for assistive technology (2,951 links) | Low | Opportunity | High | Open (C1) |
| A11Y-22 | Typing in the home search box opens a dialog and moves focus | Low | UX problem | Low | Open (C18) |
| A11Y-23 | Coverage grid's focus ring faint on bright cells | Low | Defect | High | Open (C18) |

### 3.5 Product / end-user advocacy

The reviewer acted as an emulator developer ("what did Feign Death do in November 1999, and when did it go live?")
and as a historian citing a message, and ran six real tasks. Answering the Feign Death question took 5–7 clicks plus
careful reading. Finding the October 28, 1999 patch took 3 clicks and a long scroll; the better route (the year
table) needed a typed address or a scroll to the bottom of `/patch/`.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| PRD-1 | Search cards cut off the matched words | High | Defect | High | Fixed (B7) |
| PRD-2 | `/patch/` opens on 2026 hotfixes in a 2.3 MB card wall; the year view is buried; counts disagree | High | UX problem | High | Partly: counts labelled (B13); open (C1) |
| PRD-3 | Exports stamp every date as UTC and give day-only messages a midnight | High | Defect | High | Fixed (B3) |
| PRD-4 | No time-ordered search results; filters dropped; no paging | Medium | UX problem | High | Partly: filters (B8); open (C6) |
| PRD-5 | The collection definition repeats until it's noise; tooltip explains the wrong terms; "Context" doesn't explain itself | Medium | UX problem | Medium | Open (C8) |
| PRD-6 | "Another version exists" hidden at the bottom and absent from listings; "(2)" means two things | Medium | UX problem | High | Open (C9) |
| PRD-7 | The citation cites the archive, not the credited source | Medium | UX problem | High | Open (C4) |
| PRD-8 | The Formatted tab changes the message's structure | Medium | Defect | High | Fixed (B2) |
| PRD-9 | "When did it go live" is manual; messages that settle each other aren't connected | Medium | Opportunity | High | Open (C5) |
| PRD-10 | Previous / Index / Next don't say where they go and stay inside one collection | Medium | UX problem | High | Open (C9) |
| PRD-11 | Automatic topics barely narrow anything (Bug Fixes on 682 of 933) | Low | UX problem | Medium | Owner (C10) |
| PRD-12 | Trends defaults to share of messages, so 2 messages make the tallest spike | Low | UX problem | Medium | Open (C21) |
| PRD-13 | Cards repeat the date and omit the type | Low | UX problem | High | Open (C9) |
| PRD-14 | "Patch notes", "patch messages", "patch history", "patch archive" used interchangeably | Low | UX problem | High | Open (C8) |
| PRD-15 | On phones, search results start below the whole form | Low | UX problem | High | Open (C1) |
| PRD-16 | Slug-shaped lookups (`1999-10-28`) fail without help | Low | Opportunity | High | Open (C6) |
| PRD-17 | Pre-release (beta) messages look the same as live patches | Low | Opportunity | Medium | Owner (C5) |
| PRD-18 | 1999-10-29-1 is a ban notice classed as a patch | Low | UX problem | Medium | Done: typed news (migration 0078) |

### 3.6 Frontend engineering

The app is built in two generations. The newer pages (year, topic and source listings, coverage, trends, compare)
are server-rendered, 35–213 KB, and work without JavaScript. `/patch/` and the message page are older code, each with
a large inline style block (115 and 93 `!important`s) that overrides Bootstrap and leaks into the chrome. The CSP
already allows inline code, so it constrains none of the likely fixes.

| ID | Finding | Sev. | Kind | Conf. | Status |
|---|---|---|---|---|---|
| FE-1 | `/patch/` renders the archive three times: 2.3 MB, 11,002 elements, every body loaded to cut 15 words | High | Defect | High | Open (C1, C20) |
| FE-2 | Without JavaScript, `/patch/` lists every message twice | High | Defect | High | Fixed (B27) |
| FE-3 | Sticky year bar covers 53% of a phone screen and hides the headings | High | Defect | High | Fixed (B10) |
| FE-4 | An exclusions-only search shows message text as raw HTML | Medium | Defect | High | Fixed (B26) |
| FE-5 | Arrow keys leave the page from inside widgets and on Alt+Left | Medium | Defect | High | Fixed (B5) |
| FE-6 | Listing tables make the page scroll sideways at 390 px and below | Medium | Defect | High | Fixed (B9) |
| FE-7 | The month sidebar slides over the navbar | Medium | Defect | High | Fixed (B11) |
| FE-8 | Page CSS overrides Bootstrap and leaks into the chrome; components built several times | Medium | Opportunity | High | Partly: `static/css/patch.css` started (B15); open (C19) |
| FE-9 | Unused jQuery, Popper twice, Tippy, Font Awesome for three icons; Bootstrap Icons markup with no stylesheet | Medium | Opportunity | High | Partly: icons (B6); open (C20) |
| FE-10 | Anonymous pages can't be cached: CSRF cookie on every response, no validators | Medium | Opportunity | Medium | Open (C20) |
| FE-11 | Without JavaScript, narrow screens have no home link or menu | Medium | Defect | High | Fixed (B28) |
| FE-12 | Home year chart links into the 2.3 MB index | Medium | UX problem | High | Fixed (B31) |
| FE-13 | At 320 px, nested padding leaves message text 186 px wide | Medium | UX problem | High | Open (C14) |
| FE-14 | The Search button says "Saving…" | Low | Defect | High | Fixed (B29) |
| FE-15 | Progress bar sticks after the CSV and JSON buttons | Low | Defect | Medium | Fixed (B30) |
| FE-16 | Empty and error states thin or misleading (reversed dates, unknown topics) | Low | UX problem | High | Open (C6) |
| FE-17 | Inline-everything pattern prevents tightening the CSP later | Low | Opportunity | High | Open (C19) |

## 4. Consolidated and deduplicated findings

The 119 findings reduce to **31 bugs** (fixed) and **22 consolidated design issues** (open).

### 4.1 Bugs, fixed on dev (not yet committed)

These were confirmed before fixing. Nine were reproduced by the lead reviewer and the rest rest on at least one
specialist's evidence, many on two or three independently. Each fix was checked in tests (442 pass, 13 new) or in
headless Firefox, except B18, B24 and B25, which were checked by reading the code only.

| # | Bug | Found by | Severity | Fix |
|---|---|---|---|---|
| B1 | Site-wide search failed for every query (MariaDB 1191: searched `body_markdown`, which migration 0043 removed from the full-text index). **Also live on production until deployed.** | HCI-1 | Critical | Uses the patch search's own column constant |
| B2 | Formatted tab merged blank-line-separated lists and ran lines together; `<plat>`, `[on/off](…)` and lines starting "2000." were lost or changed | PRD-8 | High (accuracy) | Renderer keeps line breaks and list boundaries; brackets and numbers shown as written; all 978 messages checked for lost words |
| B3 | Exports stamped every date UTC and gave day-only messages midnight | PRD-3 | High (accuracy) | `1999-10-28T07:00` or `1999-10-13`, no time zone |
| B4 | Message, index and search pages all titled "EQ Archives" | UXA-3, A11Y-1 | High | Own titles |
| B5 | Arrow keys hijacked navigation, including Alt+Left and inside the line gutter | HCI-11, A11Y-2, FE-5 | Medium | Plain keys on the page itself only |
| B6 | Icons never loaded | VIS-16, FE-9 | Low | Use the loaded Font Awesome |
| B7 | Search excerpts hid the match (22 of 23 cards) | HCI-2, PRD-1, VIS-3 | High | Excerpt starts 40 characters before the match, unclamped |
| B8 | Search form dropped topic and source filters | HCI-3, UXA-4 | High | Filters kept, listed, and removable |
| B9 | Listing tables overflowed phones | VIS-1, FE-6 | High | Rows stack below 576 px |
| B10 | Sticky year bar covered half a phone screen and hid the year headers | HCI-7, VIS-2, A11Y-4, FE-3 | High | One scrolling row, 56 px; offsets from measured heights |
| B11 | Message sidebar slid over the navbar | VIS-5, FE-7 | Medium | Sticks below the navbar |
| B12 | Search form truncated at 768 px | VIS-12 | Medium | Two columns at tablet width |
| B13 | Year counts disagreed ("1999 (85)" vs "(97)") with no label | UXA-2, PRD-2 | Medium | Bottom strip says it includes context |
| B14 | Index export downloaded 978 while the page listed 933 | HCI-19, UXA-11 | Medium | Exports what the page lists |
| B15 | Global login-card CSS set patch links and titles | VIS-6, VIS-7, A11Y-5 | Medium | `static/css/patch.css`: one link colour, underlined in text; titles gold (the owner kept the Menuetto display typeface, see T9) |
| B16 | Small buttons misaligned | VIS-15 | Low | Fixed height only on default buttons |
| B17 | Pink inline code at 3.7:1 | VIS-20 | Low | Palette colour |
| B18 | Recent searches inserted as HTML (script ran: the CSP allows inline scripts) | A11Y side note | Medium (security) | Escaped; controls are buttons |
| B19 | Focus ring about 1.3:1 on tabs, buttons, nav links (site-wide) | A11Y-3 | High | Gold ring restored |
| B20 | `/patch/` search box unlabelled | A11Y-7 | Medium | Visible label |
| B21 | "Credited to" filter reloaded on change | A11Y-8 | Medium | Waits for its Show button |
| B22 | `/patch/` had no h1, only h5/h6 | A11Y-6 | Medium | h1 and a proper heading order |
| B23 | Pages scrolled sideways at 320 px | A11Y-9 | Medium | No page wider than the viewport at 320, 390, 768 px (measured) |
| B24 | Collection tooltip couldn't be closed with Escape | A11Y-13 | Low | Escape closes tooltips |
| B25 | Search window: focus lost on close, wrong roles, results re-read | A11Y-11, A11Y-12 | Medium | Focus returns to the opener; roles and live region corrected |
| B26 | Exclusion-only search output message text unescaped | FE-4 | Medium (security, accuracy) | Escaped |
| B27 | Without JavaScript, `/patch/` showed every message twice | FE-2 | High (preservation) | Card view only in the markup |
| B28 | Narrow screens: no brand; without JavaScript, no menu | FE-11, VIS-14 | Medium | Emblem shown; menu open without JavaScript; header stays one row at 320 px |
| B29 | Search button said "Saving…" | FE-14 | Low | "Loading…" for GET forms |
| B30 | Progress bar stuck after exports | FE-15 | Low | Export links marked as downloads |
| B31 | Home chart linked into the 2.3 MB index | FE-12 | Low | Links to the year pages |

### 4.2 Consolidated design issues (open)

Severity is the panel's highest rating among the contributing findings, adjusted where section 5 explains why.

| ID | Issue | Contributing findings | Sev. | Kind |
|---|---|---|---|---|
| **C1** | **`/patch/` is the wrong front door.** It draws all 933 messages three times (2.3 MB, 11,002 elements, 2,951 links), shows no message in the first screen, opens on 2026, repeats the collection rule twice, has two Collection controls, and on phones puts about 2,400 px of controls before content. | FE-1, UXA-1, PRD-2, VIS-4, HCI-7, HCI-10, UXA-15, PRD-15, A11Y-21 | High | UX problem |
| **C2** | **Two parallel browse structures.** Query-string filters on `/patch/` and the fixed path pages cover the same facets with different scope (`?tag=spells` is patch history only; `/patch/tag/spells/` is both), order and indexing. Coverage drills into the noindex searches. | UXA-2, UXA-16, HCI-9, UXA-14 | High | UX problem |
| **C3** | **The site isn't the patch archive yet.** The navbar, home and footer present a game database; the patch section has no navigation, and trends, compare and feeds are reachable only by incidental links. | UXA-5, UXA-18 | High | Opportunity (owner's stated goal) |
| **C4** | **Provenance doesn't reach the reader or the citation.** The provenance block is below the text. Line-specific notes ("line 14 isn't in the credited source") don't link to or mark the line. The citation names only the archive. "Source" reads as origin, not "earliest copy found". | HCI-5, HCI-6, PRD-7, HCI-13 | High | UX problem |
| **C5** | **Date reliability is invisible in lists, and settling it is manual.** 960 of 978 have an unknown basis. Times appear as "7:00am" and "07:00" without a zone. Messages that settle each other's dates (Nov 16 and Dec 1, 1999 on Feign Death) aren't linked. Beta messages look like live patches. | HCI-14, PRD-9, PRD-17 | Medium | UX problem / Opportunity |
| **C6** | **Search workflow.** No oldest-first order, no paging, a dead end when the answer is in the other collection, literal matching with no spelling help, no highlight on the message page, no way back to the results, date-shaped queries fail, and empty or invalid-filter states are thin. | PRD-4, HCI-9, UXA-14, HCI-4, UXA-9, HCI-21, PRD-16, FE-16 | Medium | UX problem |
| **C7** | **No route to "what changed in month X".** Year pages have no month headings or anchors, tag pages run to 711 rows with no jump bar, and coverage month cells open searches. | HCI-8, UXA-13, UXA-16 | Medium | UX problem |
| **C8** | **Terminology collides.** "Patch History" is the app, a collection and a card. "Collection" means two things. "Context" doesn't explain itself. Four names for the same thing ("patch notes", "messages", "history", "archive"). "Source" means "earliest copy found". | UXA-6, PRD-5, PRD-14, HCI-13, HCI-15 | Medium | UX problem |
| **C9** | **Message header and list rows.** Seven centred header lines with the date three times. Versions mentioned only at the bottom, and "(2)" means two things. Previous/Next don't say where they go and silently stay in one collection. Lists repeat the date and hide the type. | VIS-9, PRD-6, PRD-10, HCI-15, VIS-18, VIS-19, PRD-13 | Medium | UX problem |
| **C10** | **Topics.** Slugs don't match labels (`bugfix`, `content`, `server`, `class_changes`). `/patch/tag/` redirects to a methodology page. The broadest topic covers 73% of messages, so topics barely narrow. **Time-sensitive:** these are new permanent addresses. | UXA-7, PRD-11 | Medium | UX problem |
| **C11** | **Source pages** don't describe the source, link its home page, or list the messages it holds a copy of. The source index lives inside coverage. | UXA-8 | Medium | UX problem |
| **C12** | **No exports or feeds on the year, topic and source pages,** where researchers actually list things. | UXA-11 | Medium | UX problem |
| **C13** | **Expansion and type aren't browsable facets.** Expansion is a view toggle with no address; `/patch/type/` is planned but deferred. | UXA-12 | Low | Opportunity |
| **C14** | **Plain-text reader on phones** is about 24 characters wide (186 px at 320) because of nested frames and padding. | VIS-11, FE-13 | Medium | UX problem |
| **C15** | **Formatted tab presentation and tab order.** List items 32 px apart, section heads shown as literal asterisks, about 110 characters per line. The Formatted tab comes first although every message opens on Plain Text (0 of 978 have edited formatting). | VIS-10, HCI-12 | Medium | UX problem |
| **C16** | **Line links.** Clicking a number only changes the address bar, with no message. Ranges need Shift, which touch screens lack. Selection isn't announced to screen readers. The copy button is below 24×24. | HCI-12, A11Y-10, A11Y-16 | Medium | UX problem / Defect |
| **C17** | **The correction flow loses the reader's place.** After login it lands at the top of the page with the form folded; registration goes home; selected lines aren't carried over. | HCI-16, UXA-17 | Low | UX problem |
| **C18** | **Remaining keyboard and assistive-technology issues.** "/" is a single-key shortcut with no off switch. The search box isn't a combobox. Placeholder rotates every 3 s. View toggles and active filters lack `aria-pressed`/`aria-current`. Year links don't move focus. Home year bars 10 px wide on phones. Unlabelled landmarks. Inconsistent new-tab marks. No reduced-motion. "Hide context" gives no feedback, leaves counts stale and forgets its state. View choices aren't remembered. Coverage grid focus ring faint. | A11Y-11, A11Y-12, A11Y-14, A11Y-15, A11Y-17–20, A11Y-22, A11Y-23, HCI-17, HCI-20 | Medium | Defect / UX problem |
| **C19** | **CSS architecture and design system.** About 1,050 lines of inline CSS restyle the same parts per template: five page widths, several cards, chips and buttons. About 12 near-identical small font sizes. The wordmark uses two typefaces. Inline scripts block a stricter CSP later. | FE-8, VIS-13, VIS-17, VIS-8, VIS-21, VIS-22, FE-17 | Medium | Opportunity (enabler) |
| **C20** | **Performance and caching.** The `/patch/` weight (see C1). Unused third-party code on every page. Anonymous pages set a CSRF cookie and send no validators, so nothing can be cached. Production compression unverified. | FE-1, FE-9, FE-10 | Medium | Opportunity |
| **C21** | **Compare and trends.** Compare is hard to find, has no next-difference control, and its columns drift. Trends defaults to share of messages, so tiny years spike. | HCI-18, PRD-12 | Low | UX problem |
| **C22** | **Classification.** 1999-10-29-1, a ban notice classed as a patch, wasn't on the reverse-scan list; the scan's keywords missed enforcement notices. **Decided:** typed news in migration 0078, after checking no other source has it. Also found: 1999-11-01-1 is the Kunark press release typed as a patch (awaiting the owner). | PRD-18 | Low | Done in part |

## 5. Conflicting opinions and tradeoffs

Where the specialists disagreed, or where a recommendation conflicts with one of the owner's standing rules, the
positions are kept here rather than averaged away.

**T1. What `/patch/` should lead with (C1).**
- *Positions:*
  - FE-1 and UXA-1 want a hub with a small "latest messages" block.
  - PRD-2 wants a compact year index, because "what was live on date X" is chronological.
  - HCI-7 and VIS-4 focus on folding the filters.
- *Recommendation:* search first, then the year index with counts (both collections, labelled), then topics and
  sources, then a short "latest 20" block. All four positions fit; they differ only on order. The emulator audience
  argues for years before "latest".

**T2. Default sort for search (C6).**
- *Positions:*
  - PRD-4 wants oldest first whenever a query is present.
  - HCI-9 and UXA-14 want an oldest-first option, with chronological as the default only for lists scoped to a year,
    topic or source.
- *Recommendation:* add the option, and make "Best match" the default for keyword searches. Make chronological the
  default for date-range searches and all fixed listings. "When did Feign Death change" needs time order, but "find
  the message about the clipping plane" needs relevance.

**T3. Should the Formatted tab survive? (C15)**
- *Positions:*
  - VIS-10 wants it improved, with run-in headings for `*Section*` lines.
  - HCI-12 wants Plain Text first.
  - B2 showed that any markdown rendering of plain text risks changing structure, which collides with the owner's
    rule that original content stays pristine.
- *Recommendation:* put Plain Text first, since it's already the default for all 978 messages and is the citable form.
  Keep Formatted as a convenience, with the B2 safeguards and their tests, and add no reinterpretation such as turning
  asterisk lines into headings. Retiring the tab entirely is a legitimate owner choice: no message has edited
  formatting today.

**T4. Topics: fix them or demote them? (C10)**
- *Positions:*
  - UXA-7 wants a real topic directory with slugs that match the labels.
  - PRD-11 wants topics moved below search, or dropped for suggested queries, because Bug Fixes covers 73%.
- *Tradeoff:* the slugs are permanent addresses. Renaming them is cheap before they're widely linked and needs
  redirects after (the PathRedirect table exists). **Owner decision needed soon**, whichever way the demotion question
  goes.

**T5. The citation's wording (C4).**
- *Positions:*
  - HCI-6 proposes citing the "original venue", for example "posted to Usenet alt.games.everquest".
  - HCI-13 itself points out that the credited source is the earliest copy *found*, not necessarily the original
  publication.
- *Challenge:* under the verified-only rule, the citation must say what the archive actually knows: "earliest known
  copy: <credited source>". It must not say "originally published in <venue>" unless the record says so. PRD-7's
  version, built from the credited source and shown data, meets the rule; HCI-6's wording, as written, could
  overclaim.

**T6. A "posted around this date" block (UXA-10). Rejected in part.**
- *Positions:*
  - UXA-10 recommends showing the nearest messages of the other collection "as planned".
- *Challenge:* this isn't planned. The owner's approved plan explicitly dropped it, because nearness in time implies a
  relation nobody has verified.
- *What survives:* the deferred quote-backed links (PRD-9), and renaming "This date in the timeline" so it says what
  it does.

**T7. Renaming "Context" versus renaming the app (C8).**
- *Positions:*
  - PRD-5 wants "Context" renamed to "News & developer posts".
  - UXA-6 wants the app renamed ("EverQuest Patch Archive", already the feed title) so "patch history" means only the
    collection.
- *Recommendation:* do UXA-6. It removes the worse collision. PRD-5's rename is optional: "Context" is fine once
  defined once per page.
- *Address check:* `scope=context` URLs are query parameters on noindex pages, so a label change doesn't touch any
  permanent address.

**T8. Phone year navigation (B10).**
- *Positions:*
  - HCI-7 wanted the year jump unstuck on phones, or replaced by a `<select>`.
  - The fix kept it sticky as one 56 px row that scrolls sideways.
- *Status:* this is acceptable now that it's short. If C1 removes the full list from `/patch/`, the bar goes away, and
  the question with it.

**T9. Message titles' typeface (B15, VIS-8). Decided.**
- *Positions:* VIS-8 wanted Menuetto kept for decorative labels only, with titles that carry dates in the body font.
- *Decision:* B15 first switched patch titles to Georgia. The owner chose to keep the Menuetto display typeface
  (December 31, 2026), and the switch was reverted. VIS-8's legibility point stands on record.

**T10. The "/" shortcut (A11Y-11).**
- *Positions:* WCAG 2.1.4 requires single-key shortcuts to be remappable, switchable off, or active only on focus.
  Many sites keep "/" anyway.
- *Recommendation:* keep Ctrl+/ and fire "/" only when focus is on the page body. That keeps the convenience and meets
  2.1.4. Not done, since it changes behaviour and wasn't among the approved bugs.

**T11. Beta divider on the 1999 timeline (PRD-17).**
- *Positions:* the product advocate suggests one sourced divider row rather than per-message tags.
- *Condition:* the owner rejected a test-server field, so the divider is the only form that fits. It is acceptable
  only if the owner considers the March 16, 1999 launch date verified by a shown source.

**Weak evidence, challenged:**
- **VIS-5 (the sidebar over the navbar)** was medium confidence. It was later confirmed by the frontend reviewer's
  scrolled capture and fixed.
- **A11Y-10 and A11Y-12 (screen-reader behaviour)** are reasoned from markup, with no screen reader. They should be
  confirmed with NVDA or VoiceOver before more work.
- **A11Y-22** is low confidence.
- **FE-10** depends on production headers that weren't checked. The appendix gives the curl command to check them.
- **PRD-12** rests on how the reviewer read the trends defaults; the chart itself is correct.
- **HCI-4's "ZEM" example** is one query. The pattern is real, but its frequency is unknown.

## 6. Prioritized recommendations

Ordered by research value for the stated audience (emulator developers and historians), weighted by cost.

**Owner's decisions (December 31, 2026).**

- **Rec 3 (front page): approved, built on dev.** Plain `/patch/` is a front page (`patch/front.html`): search,
  years with both counts, topics, sources, other pages, the latest 20 messages. Searches and filtered lists still
  use `patch/index.html` until C2 is decided.
- **Rec 5 (archive mode): rejected.** The site is EQ Archives, an archive of more than patches (the database's NPCs,
  items, zones and more), and further archives are planned (for example a dynamic P99 wiki). The patch app is one
  archive among several, so its chrome stays the site's.
- **Recs 6 (summary line only) and 7 (citation): approved, built on dev.** The header has a one-line source summary
  linking to "Sources and notes"; citations say "earliest known copy: <source>", the date basis when known, with
  whitespace in the title collapsed. Line-marked notes (the rest of rec 6) await the owner (C4).
- **Rec 8 (month headings): approved, built on dev.** Year pages have a heading and `#m-YYYY-MM` id per month;
  coverage month cells link to them.
- **Rec 12 (app name): decided.** "EverQuest Patch Archive" (navbar: "Patch Archive"); the collection stays
  "Patch history".
- **Pre-launch messages (C22-adjacent): decided.** The 1999 page marks EverQuest's release (March 16, 1999) between
  the last message dated before it and the first after, citing 2007-03-14-1; the year index has a one-line note.
  Messages before it aren't labelled beta.
- **Rec 2 (topic slugs): approved, built on dev (migration 0079).** Topics are at `/patch/topic/<slug>/`, with
  `bug-fixes`, `new-content`, `class-changes` and `server-infrastructure`; `/patch/tag/<old>/` and `?tag=<old>`
  redirect or are read as the new slug.
- **Rec 4 / C2 (one address per list): approved, built on dev.** `/patch/?tag=X` and `/patch/?source=Y` with no
  search redirect (301) to the topic or source page; every other filter is a search refinement on one results page,
  with Topic and Source in the search form. The three browse views and the sticky year bar are gone.
- **Recs 6 (line notes) and 12 ("Earliest copy found"): approved, built on dev (migration 0080).** 28 notes are
  pinned to their lines (a dagger in the gutter, "Line N" links after the note, the note named in the citation box
  when the selection includes the lines); each is checked by `manage.py check --database default` (W004).
- **Recs 10 and 11 (date reliability): approved, built on dev (migration 0081).** Lists mark the date "posted" or
  "went live" where known, with a key; times show as the header writes them ("header says 7:00am"); messages
  referring to others are linked with the words as evidence (the first: 1999-12-01-1 lines 9-10 to 1999-11-16-1).
- **1999-11-01-1 (Kunark press release typed patch): left as a patch.** The owner's rule: don't disagree with
  convention; the P99 wiki lists it among the patch notes.

| Priority | Recommendation | Issues | Value | Cost |
|---|---|---|---|---|
| 1 | Commit and deploy the 31 bug fixes; B1 is broken on production now | B1–B31 | Critical | Done; deploy only |
| 2 | Decide the topic slugs before more links exist | C10 | High (permanence) | Low |
| 3 | Make `/patch/` a front page: search, years, topics, sources, latest 20. Stop rendering the archive on it | C1, C20 | High | Medium |
| 4 | Make the path pages canonical; chips on `/patch/` link to them; query strings refine | C2 | High | Medium |
| 5 | Archive-mode setting: patch-section navbar, `/` as the patch front page, database chrome hidden. Toggle, don't remove | C3 | High (owner goal) | Medium |
| 6 | One-line provenance summary in the header; line-specific notes linked to and marked on their lines | C4 | High | Medium |
| 7 | Citation built from the credited source ("earliest known copy"), date basis, text version | C4 | High | Low |
| 8 | Month headings and `#m-MM` anchors on year pages; coverage cells link to them | C7 | High | Low |
| 9 | Search: oldest-first option, paging, "N more in context" line, link back to results | C6 | Medium | Low–Medium |
| 10 | Date basis marker in lists (for the 18 known); show times as written | C5 | Medium | Low |
| 11 | Quote-backed message-to-message links (plan step 4, brought forward) | C5 | High | Medium–High |
| 12 | Name the app distinctly; one term per thing; "Earliest copy" for source | C8 | Medium | Low |
| 13 | Compact message header (definition list); versions noted at the top; labelled Previous/Next | C9 | Medium | Medium |
| 14 | Source pages: profile, home link, "also has a copy of" | C11 | Medium | Low |
| 15 | Exports on listing pages | C12 | Medium | Low |
| 16 | Phone reader padding; Plain Text tab first | C14, C15 | Medium | Low |
| 17 | Line-link feedback, touch ranges, announcements | C16 | Medium | Low |
| 18 | Remaining keyboard and screen-reader items | C18 | Medium | Low |
| 19 | One patch stylesheet with tokens; move inline CSS and JS out of templates | C19 | Enabler | Medium |
| 20 | Caching headers; drop unused vendor code | C20 | Low–Medium | Low |
| 21 | Correction flow keeps place and lines | C17 | Low | Low |
| 22 | Compare and trends polish; expansion and type facets | C21, C13 | Low | Medium |

## 7. Quick wins

Each is low cost, needs no new data, and no decision beyond approval.

1. **Deploy B1–B31.** Site search is broken on production.
2. **Plain Text tab first** on message pages (C15).
3. **Label Previous/Next with their destinations** ("← Oct 21, 1999"), and make "Index" go to the message's year
   page at its `#d-` anchor (C9).
4. **Oldest first in the search sort** (C6).
5. **"N more in context: show them"** when the default scope hides matches (HCI-4).
6. **Month subheadings and anchors on year pages** (C7).
7. **Citation from the credited source**, with whitespace collapsed in the title (C4).
8. **Rename "This date in the timeline"** to "See this date among all 1999 messages" (UXA-10).
9. **Phone padding for the plain-text reader** (C14): about 260–280 px of text at 320.
10. **`aria-pressed` on view toggles, `aria-current` on active filters, labelled landmarks, and a reduced-motion
    block** (C18).
11. **"/" fires only from the page body**, with Ctrl+/ kept (T10).
12. **Point the login `next` at the correction page** and carry `next` through registration (C17).
13. **`ConditionalGetMiddleware`**, and a check that production compresses HTML (C20).
14. **Trends: show counts, not shares, when years are tiny** (C21).

## 8. Larger structural improvements

1. **A front page instead of the archive dump (C1, C2, C20).** `/patch/` becomes search, the year index, topics,
   sources and a short latest block, rendered once. The full list lives where it already does, on the fixed year
   pages and in exports. This removes the 2.3 MB page, the three renderings, the duplicated controls and the sticky
   year bar, and it makes the fixed pages the browse structure. **Constraint:** `/patch/` keeps its address; only
   its content changes.
2. **Archive mode (C3).** A setting, consistent with the rule that server-era tools are toggled, never removed. In
   archive mode:
   - `/` is the patch front page.
   - The navbar shows the patch sections (Years · Topics · Sources · Coverage · Trends · Search) with an active state.
   - The Database and Tools menus, the database collections and the client-download footer are hidden.
   - Database cross-links on message pages are hidden.
3. **Provenance in the reading path (C4, C5).** A header summary line, line-anchored notes, and a citation that says
   only what is known. Then the quote-backed links (plan step 4): each stores the quoting words and line range, so
   the quote is the evidence. This is the largest gain in research value and stays within verified-only.
4. **A patch design system (C19).** Grow `static/css/patch.css` (started in B15) into the single home for the
   patch components: page shell, one card, one chip, one segmented control, one data table, a five-step type scale.
   Move inline scripts to `static/js/`. This makes every later change cheaper, and lets patch pages drop
   `'unsafe-inline'` from `script-src`.
5. **Facets with fixed addresses for expansion and type (C13).** These were already deferred in the approved plan,
   and the URL pattern should match the year, tag and source pages.

## 9. Accessibility findings

WCAG 2.2 AA. "Fixed" means fixed on dev (not yet deployed).

| Criterion | Issue | Finding | Status |
|---|---|---|---|
| 1.3.1 Info and Relationships | `/patch/` had no h1, only h5/h6 | A11Y-6 | Fixed (B22) |
| 1.3.1 | Listing tables keep table markup when stacked on phones | (B9) | Fixed; verify with a screen reader |
| 1.4.1 Use of Color | Links in text marked by colour alone (1.94:1, 1.49:1 against surrounding text) | A11Y-5 | Fixed (B15) |
| 1.4.3 Contrast (Minimum) | All computed text pairs pass (lowest 4.83:1); inline code was 3.7:1 | A11Y contrast table, VIS-20 | Fixed (B17) |
| 1.4.10 Reflow | Pages 523 px wide at 320 px | A11Y-9 | Fixed (B9, B23); measured at 320 |
| 1.4.11 Non-text Contrast | Focus rings about 1.3:1; coverage grid ring faint on bright cells | A11Y-3, A11Y-23 | B19 fixed; A11Y-23 open |
| 1.4.13 Content on Hover or Focus | Collection tooltip not dismissible | A11Y-13 | Fixed (B24) |
| 2.1.1 Keyboard | Search history controls mouse-only | A11Y-12 | Fixed (B18) |
| 2.1.1 / 3.2.x | Arrow keys navigated away from widgets and with Alt | A11Y-2 | Fixed (B5) |
| 2.1.4 Character Key Shortcuts | "/" opens search with no off switch | A11Y-11 | Open (T10) |
| 2.2.2 Pause, Stop, Hide | Search placeholder rotates every 3 s | A11Y-12 | Open |
| 2.3.3 Animation from Interactions (AAA, advisory) | No prefers-reduced-motion | A11Y-19 | Open |
| 2.4.1 Bypass Blocks | Navigation landmarks unlabelled | A11Y-17 | Open |
| 2.4.2 Page Titled | All message and index pages titled "EQ Archives" | A11Y-1 | Fixed (B4) |
| 2.4.3 Focus Order | Search window returned focus to the top of the page; year links don't move focus | A11Y-11, A11Y-14 | B25 fixed; year links open |
| 2.4.7 Focus Visible | Bootstrap focus styles overrode the gold ring | A11Y-3 | Fixed (B19) |
| 2.4.11 Focus Not Obscured (Minimum) | Sticky year bar hid focused cards | A11Y-4 | Fixed (B10) |
| 2.5.8 Target Size (Minimum) | Home year bars 10 px wide on phones; copy-link button small | A11Y-15, A11Y-16 | Open |
| 3.2.2 On Input | "Credited to" select reloaded on change | A11Y-8 | Fixed (B21) |
| 3.3.2 Labels or Instructions | `/patch/` search box placeholder only | A11Y-7 | Fixed (B20) |
| 4.1.2 Name, Role, Value | Search window roles wrong; view toggles and filters expose state only visually; line selection not exposed | A11Y-12, A11Y-14, A11Y-10 | Roles fixed (B25); state and selection open |
| 4.1.3 Status Messages | Results area re-read after each search; "Hide context" and line selection give no status | A11Y-12, A11Y-20, A11Y-10 | Live region fixed (B25); others open |

**Not verified:** screen-reader output (none available), and focus rings in a real browser (headless Firefox doesn't
draw them). Before further accessibility work, test with NVDA and Firefox, and with VoiceOver and Safari, on a
message page, `/patch/`, a year page and the search window.

## 10. Suggested implementation roadmap

Effort levels follow the project's convention: high for classification and data work, medium for specified builds,
low for mechanical changes.

**Phase 0: done, awaiting deploy.**
- B1–B31 are fixed on dev. Next: commit, deploy and run collectstatic.
- Then confirm on production that the site search returns results.

**Phase 1: quick wins and decisions (a few days, medium effort).**
- Owner decisions:
  - topic slugs (C10);
  - Formatted tab kept or retired (T3);
  - app name (T7);
  - the beta divider (T11);
  - 1999-11-01-1, the Kunark press release typed as a patch (C22).
- Section 7 quick wins 2–14.

**Phase 2: structure (one to two weeks, medium effort).**
- The `/patch/` front page (C1) and canonical facets (C2), done together.
- Archive mode (C3).
- `static/css/patch.css` grows into the patch design system as each page is touched (C19). Don't do a big-bang
  restyle.
- Exports on listing pages (C12) and source page profiles (C11).

**Phase 3: research features (two to three weeks; high effort for the data parts).**
- The provenance summary and line-anchored notes (C4).
- The citation rewrite (C4).
- Date basis in lists and times as written (C5).
- Quote-backed links (C5, plan step 4). Each link is a verified claim, so this is high effort.
- Search improvements: paging, cross-collection hints, highlighting on the message page (C6).

**Phase 4: polish (as time allows, low to medium effort).**
- Message header and list rows (C9).
- Line links (C16) and the remaining accessibility items (C18), after a screen-reader test.
- Correction flow (C17).
- Compare and trends (C21).
- Expansion and type facets (C13).
- Caching and vendor cleanup (C20).

**How to rerun this review:** the panel is saved as six Claude Code agents in `.claude/agents/` and a
`/design-review` skill in `.claude/skills/design-review/`. A rerun after Phase 2 would show whether C1–C3 landed.
