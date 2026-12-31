> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the UX architecture report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# UX architecture: design review round 2 (patch archive)

Reviewer: UX architect (prefix UXA-). Review server http://127.0.0.2:8765, code at commit 5802fee9 (read only).
All counts come from the **development copy** (978 messages: 932 patch history, 46 context) and haven't been
checked against production. Measurements were taken in headless Firefox at 1440, 1280, 1024 and 390 px. My own
screenshots are `shots/uxa-*.png`; scratch HTML, job files and measurements are in (review scratch files, not kept).

## Overall assessment

The structure is now basically sound. Round 1's main structural complaint was that the front door faced the
wrong way and the site had two browse systems that never met. Both are largely fixed:

- `/patch/` is a short front page.
- `?tag=` and `?source=` used alone 301 to their fixed pages (checked).
- Year, topic and source pages are the browse structure and are all in the sitemap.
- Year pages answer "what changed in month X" in three clicks from the navbar.

The message page is still the strongest screen. The citation with selected lines and pinned notes works exactly
as specified (checked on `1999-10-28-1#L13-L15`).

What remains comes from one place: **the search-and-filter results page (`patch/index.html`) is the last page of
the old generation.** Its width, row format, sort order and default collection differ from every fixed listing page,
and the front page now shares its search form. I confirm the owner's observation: the card under the
form is 976 px wide on the front page and 1,296 px after a search, at 1440 px. It is one sign of that split, and
several count mismatches and dead ends have the same cause (UXA-1 to UXA-4).

The rest is smaller:

- On the message page, relations to other messages (versions, linked messages) appear only at the bottom.
- Previous and Next are unlabelled and stay inside one collection.
- The listing pages have no exports, and the source pages don't use the source data that already exists.

On the navbar: the brief asks me to judge it against the wish that the site be "just the patch app". The owner
rejected that in round 1 (section 6: "the site is EQ Archives… the patch app is one archive among several"). One
"Patch Archive" entry beside Database, Tools and Wiki fits that decision. The Tools menu's server-era items are
already switched by `game_tools` settings (`templates/includes/navbar.html`), which follows the
toggle-never-remove rule. I don't re-propose archive mode. The only navbar finding is a missing active state
(UXA-14).

---

## Route map (as built)

Inbound and outbound links were counted from the served HTML of each page (navbar and footer excluded).

| Route | Page | Reached from | Links out to | Notes |
|---|---|---|---|---|
| `/` (home) | Site home with the "Patch Archive" card | navbar brand | `/patch/`, 29 year pages (year chart), 3 messages | Card says 932 (patch history); front page says 978 in all. Both are labelled, so this is fine |
| navbar "Patch Archive" | → `/patch/` | every page | — | no active state on patch pages (UXA-14) |
| `/patch/` (no query) | **Front page** (`front.html`), 1000 px shell | navbar, home card, listing breadcrumbs "← Patch Archive", message "Index", "Clear search" | search form; 29 years; 10 topics; 22 sources; coverage ×2; trends ×2; feeds; full JSON/CSV; 20 latest messages | doesn't link `/patch/year/` (the index with the release note) |
| `/patch/?q=…` and any refinement (dates, `scope`, `source=none/translated`, `copy=`, topic+source, topic+words) | **Results page** (`index.html`), full-container shell, `noindex,follow` | front form; trends year points (42); coverage gap dates (44), context counts (8), copies (14), "No source yet", "translated"; message "No source yet" badge; site-search modal "More Patch History" (new tab) | messages; results JSON/CSV; trends; "Clear search" → `/patch/` | No paging. `?q=fixed` is 548 cards, 30,218 px, 1.4 MB. `?scope=all` with no words is 978 cards, 2.19 MB (UXA-2) |
| `/patch/?tag=X` or `?source=Y` alone | 301 → topic or source page | old links, the form with only a topic or source chosen | — | the form's Collection and Sort are silently dropped (UXA-3) |
| `/patch/year/` | Years index (same table as the front page, plus the release note) | listing breadcrumbs "All years" only, plus the sitemap | year pages, topics, coverage#sources, `2007-03-14-1` | Not linked from the front page; the table repeats the front page's |
| `/patch/year/<y>/` | Year listing: month jump row, `#m-YYYY-MM`, `#d-YYYY-MM-DD`, release line on 1999 | front, home, years index, coverage cells (337 `#m-` links), message "All messages from <y>" and "This date in the timeline" | ← Patch Archive, All years, prev/next year, messages, source pages | **works well**. No export (UXA-7) |
| `/patch/topic/<slug>/` | Topic listing, grouped by year | front chips, message topic chips, topics page, search form (via 301) | ← Patch Archive, All years, All topics, year headings → year pages, messages, sources | No in-page jump; Bug Fixes is 682 rows and 31,493 px (UXA-9) |
| `/patch/topic/` | 302 → `/patch/topics/` | URL trimming | — | (UXA-10) |
| `/patch/topics/` | "How topics are assigned" (method page that doubles as the topic index) | front, message, topic breadcrumb "All topics", years index | 10 topic pages, ← Patch Archive | |
| `/patch/tag/…` | 301 → `/patch/topic/<new-slug>/` | old links | — | checked: `bugfix` → `bug-fixes` |
| `/patch/source/<key>/` | Source listing, grouped by year | front (22), list rows' source column, message "All messages credited to…", coverage | ← Patch Archive, All years, coverage#sources, messages, **43 links back to itself** in the source column | No description, home link or copies (UXA-8) |
| `/patch/source/` | 302 → `/patch/coverage/#sources` (mid-page) | URL trimming | — | (UXA-10) |
| `/patch/coverage/` | Coverage and sources | front ×2, message "About sources and coverage", source pages, years index, trends | year pages and months (fixed); gap dates, copies, context counts, no source and translated (searches) | count links mismatch (UXA-4) |
| `/patch/trends/` | Trends | front "More" (below the fold), search help line, coverage | per-year searches | fine |
| `/patch/compare/<a>/<b>/` | Compare | the message's "Other versions… (Compare)" only | the two messages, swap | reached only from the bottom of a message (UXA-5) |
| `/patch/view/<slug>` | Message | every list | Previous/Next (same collection), "Index" → `/patch/`, year page, `#d-` anchor, topics, `#provenance-heading`, credited source page, compare, linked messages, raw, correction | see UXA-5, UXA-6 |
| `/patch/view/<slug>/` | 301 → no slash (keeps query) | pasted links | — | good |
| `/patch/view/<slug>/raw/` | plain text (canonical Link header) | message "Download .txt" | — | good |
| `/patch/view/<slug>/correction/` | login-required form page | the form posts here; logged-out links go to login with `next=` the **message** | message | (UXA-13) |
| `/patch/export/json/`, `/patch/export/csv/` | downloads | front ("Download everything"), results ("Download these results") | — | no export from year, topic or source pages (UXA-7) |
| `/patch/feed/`, `/patch/feed/changes/` | RSS | front "More", `<link rel=alternate>` | — | fine |

**Orphans and dead ends:**
- `/patch/year/` is nearly orphaned: it is reached only from listing breadcrumbs and the sitemap.
- The results page's only way onward is "Clear search", which goes to the front page.
- The zero-result state ("No patches found matching your criteria.") offers nothing when the other collection has
  the answer (UXA-3).
- A guessed date address such as `/patch/view/1999-10-28` gets the generic 404, whose only link is Home (UXA-12).

**Duplicated paths to the same list:**
- Topic + words → results page (patch history only, newest first, cards). Topic alone → topic page (both
  collections, oldest first, table).
- A month: coverage cell → year page `#m-` (fixed, both collections). Form dates → results (patch history only).
- A day: coverage gap date → a one-day search. The year page's `#d-` anchor is the fixed address for the same thing.
- A source's copies: only `?copy=` (noindex), never on the source page.

## Journey table

Clicks are counted from any patch page, at 1440 px unless noted. "Scroll" means a long scroll with no in-page aid.

| # | Journey | Best current path | Clicks | Friction observed |
|---|---|---|---|---|
| J1 | Browse a year: what changed in October 1999 | navbar Patch Archive → **1999** (above the fold) → **October 1999** (jump row) → message | 3 to the month, 4 to a message | None worth changing. From home, 1999 bar → October → message is 3 |
| J2 | What was live on Nov 20, 1999 | Patch Archive → 1999 → November → read rows → Nov 16 message → scroll to "Linked messages" to learn Dec 1 says "now live" | 4 plus a scroll of about 1,400 px (about 3,400 px at 390) | The fact that settles the date is at 77% of the page, with no cue in the header (UXA-5) |
| J3 | Find a topic across years: Feign Death, in time order | Patch Archive → type "feign death" → Search: 23 cards, **newest first**, no oldest-first option → scroll to the end of the grid for 1999 | 2 plus a scroll; time order only by reading backwards across a 4-column grid | Sort has only "Newest first" and "Best match" (UXA-2). The topic route (Spells, 443 rows) is too broad for this |
| J3b | The same, by trend | front → Trends (below the fold) → type → click 1999 point → results for 1999 | 4 | fine |
| J4 | Message → related messages | linked messages and other versions: scroll to the bottom, then 1 click; topics: 1 click (header); same date on the year page: 1 ("This date in the timeline"); next message: 1, but it skips the other collection | 1 each, but relations need a scroll to the bottom | UXA-5, UXA-6 |
| J5 | Message → its source's messages | "Sources and notes" (anchor) → "All messages credited to X" | 2 (the source name in the header summary isn't a link) | UXA-5 |
| J6 | Source → every message it has a copy of | Patch Archive → "Sources and coverage" → scroll to the table → the "Other copies" number → noindex results | 3 plus a scroll | Not offered on the source page. 4 of the 14 copy links land on a different count (UXA-4, UXA-8) |
| J7 | Search results → message → back to results | result → message → browser Back (a GET form, so the state is kept) | 2 | The "Index" button goes to the front page and loses the search. Acceptable, given that Back works |
| J8 | Cite a message or a range of lines | Cite this message → Copy; or line → shift+line → Cite → Copy | 2, or 4 | **Works well**: the line-note text appears in the box |
| J9 | Export one year (both collections) | front → From 1999-01-01 → To 1999-12-31 → Collection: Both → Search → "Download these results: JSON" | 5 interactions plus typing two dates. The default exports patch history only | No export on the year page (UXA-7) |
| J10 | Export everything | front → "Download everything: JSON" ("More" card, below the fold at y≈1,555) | 1 plus a scroll | fine |

## Labels and grouping

The main labels now match researchers' mental models:

- **"By year" / "By topic" / "By source"** on the front page.
- **"Patch history" vs "Context"**, defined once on each page.
- **"Earliest copy found"**, which says what the archive knows and no more.
- **"Topics (automatic)"**, which is honest about how topics are assigned.

Year-first organisation suits "what was live on date X". The remaining label problems are in UXA-11.

---

## Findings

### UXA-1. The page changes width after a search: the results page is the one patch list built on the old shell
- **Finding:** Confirmed: the front page and the results page share the same h1 and search form, but the form
  card is 976 px wide on the front page and 1,296 px on results at 1440 px (1,116 px at 1280). The form reflows
  when it widens: the help text goes from two lines to one, and the Search button and selects move. This isn't
  the only width. Six main content widths are in use across the patch pages.
- **Location:** `patch/templates/patch/front.html` (`container py-4 listing-page front-page`, with
  `.listing-page {max-width:1000px}` from `includes/listing_style.html`) vs `patch/templates/patch/index.html`
  (`container py-4`, no width cap). The other widths are set per template: `topics.html` 900px, `coverage.html` and
  `trends.html` 1100px, `compare.html` 1400px, `correction.html` 52rem, and the message page `col-xl-8`.
- **Evidence:** the h1's card, measured at 1440 px:

  | Page | Card |
  |---|---|
  | front, `/patch/year/`, year, topic and source pages | 232–1208 (976) |
  | search, `?source=none`, zero results | 72–1368 (1,296) |
  | topics | 876 |
  | coverage, trends | 1,076 |
  | compare | 1,356 |
  | message | 896, plus sidebar |

  At 1024 px they converge (936–940), so the jump shows only at 1200 px and wider. Compare
  `shots/front-1440.png` with `shots/search-1440.png`.
- **User impact:** the visitor stays in the same visual context (same title, same form), but every search
  makes the page jump sideways and re-lays-out the form. That reads as a different page and loses the visitor's
  place in the form. Moving between the front page, a year page and coverage also moves the left edge 50–180 px.
- **Severity:** Medium
- **Recommendation:** put the results page in the listing shell (`listing-page`, 1000 px), so the front page and
  results share one width and the form never reflows. Reduce the rest to two widths:
  - the 1000 px reading and listing width, for the front, results, listings, topics and correction pages;
  - one wide width, only where content needs it: compare's two columns and coverage's 14-column grid.

  The message page's main column already sits near 896. This is a template change only; no address changes.
- **Confidence:** High
- **Kind:** Defect (an objective layout inconsistency; it arrived with the front-page split, since round 1's
  `/patch/` and results were one template)

### UXA-2. Results can't be read in time order and aren't paged; the 2 MB all-messages page is back behind "Collection: Both"
- **Finding:** "When did X change" is the audience's core question, but results offer only "Newest first" and
  "Best match". Results are a 4-column card grid read left to right, so reading in time order means reading
  backwards across rows. There's no paging. A blank search with Collection "Both", which the front-page form allows,
  renders every message as cards: round 1's C1 page, reached through the form.
- **Location:** `includes/search_form.html` (the Sort select has two options); `views.index` (`sort` is
  'relevance' or 'date' descending); `index.html` (cards and a hidden list, both rendered).
- **Evidence:**
  - `/patch/?q=feign+death`: 23 cards, the first "April 15, 2020"; Nov 16, 1999 is near the end.
  - `/patch/?q=fixed`: 548 cards, page 30,218 px tall, 1.4 MB of DOM.
  - `/patch/?q=&scope=all&sort=date`: "978 messages found", 2,194,315 bytes, 0.40 s.
  - Every fixed listing says "oldest first".
- **User impact:** researchers who reconstruct a timeline (J3) have to reverse the order in their heads, or export
  and sort. A misclick on "Both" downloads 2 MB. The archive's own order (oldest first) changes the moment you
  search.
- **Severity:** High
- **Recommendation:**
  - Add **"Oldest first"** to Sort. Make it the default when there are no search words (date, topic, source, copy
    and collection refinements), so filtered lists match the fixed pages. Keep "Newest first" and "Best match" for
    word searches, as round 1 T2 decided.
  - Show results as the listing table, with the excerpt as a second line under the title (see UXA-1), instead of
    a card grid whose order runs across rows.
  - Page at about 100 rows, with plain `?page=` links that crawlers can follow. The page is `noindex,follow`, so
    no permanent address is at stake.
  - When there are no search words and Collection is "Both", send the visitor to the year index (or show its
    table), not 978 cards.
- **Confidence:** High
- **Kind:** UX problem (round 1 C6, still open; the "Both" path is a partial regression of the C1 fix)

### UXA-3. Search defaults to patch history while every fixed list shows both collections, so scope changes silently between routes
- **Finding:** The same form gives different collections depending on whether a word is typed. Topic "Spells"
  alone 301s to the topic page (both collections), even when the form says Collection: "Patch history" and Sort:
  "Best match". Both of those choices are dropped. Topic "Spells" plus "lich" gives patch history only. A search
  whose only match is context gives a bare zero.
- **Location:** `views.py` `DEFAULT_SCOPE = 'history'`, `read_scope`; the `browsing` redirect block in `index()`;
  `credited_source_counts(collection)` for the Source select; the empty state in `index.html`.
- **Evidence:**
  - `?q=ZEM` → "0 patch history messages found… No patches found matching your criteria.", while
    `?q=ZEM&scope=all` → 1.
  - `?q=&tag=spells&scope=history&sort=relevance` → 301 `/patch/topic/spells/` ("Hide context" off, oldest first).
  - The Source option reads "Credited to eqic.net (26)", but choosing it lands on `/patch/source/eqic-net/` with
    "26 patch history, 17 context" (43 rows).
- **User impact:** counts disagree between the form and the page it leads to, and a researcher can conclude
  "the archive doesn't mention ZEM" when it does. Historians who cite the news and press releases (the context
  collection) are most affected.
- **Severity:** Medium
- **Recommendation:** keep "Patch history" as the default if the owner wants it, but make it visible and
  recoverable:
  - Under zero or few results, show the line "N more in context: show them" (round 1 quick win 5).
  - Let the Source select's counts match its destination: both collections, as the source page shows.
  - When the redirect to a topic or source page happens with scope=history, carry it so the fixed page starts
    with context hidden. This is a client-side default on the same address, with no new URL.
- **Confidence:** High
- **Kind:** UX problem (round 1 HCI-4 and C2, residual)

### UXA-4. Coverage's numbers lead to pages that show a different number
- **Finding:** The coverage page says its source counts cover "all 978 messages, patch history and context
  together". Its links go to results pages scoped to patch history. Four of the fourteen "Other copies" numbers,
  plus "translated" and "No source yet", land on a different count. The gap table's dates link to one-day searches
  when the year page's `#d-` anchors exist for exactly those days.
- **Location:** `patch/templates/patch/coverage.html`: the sources table's copies links
  (`/patch/?copy=…`), "No source yet" (`?source=none`), "translated" (`?source=translated`), and the gaps table
  (`?start_date=X&end_date=X`). Also `view_patch_message.html`, the "No source yet" badge and link
  (`?source=none`).
- **Evidence:**

  | Link | Coverage shows | Page shows | With `&scope=all` |
  |---|---|---|---|
  | Dolalin's eq-archives copies | 320 | 309 patch history | 320 |
  | TAKP wiki copies | 249 | 243 | 249 |
  | Project 1999 wiki copies | 220 | 210 | 220 |
  | eqic.net copies | 15 | 14 | 15 |
  | translated | 31 | 28 | 31 |
  | No source yet | 132 | 131 | 132 |

  The context message `1999-10-29-1` has no source. Its "No source yet" badge links to a list of 131 that leaves
  it out.
- **User impact:** a historian checking "how many messages does the P99 wiki have" gets two answers one click
  apart, on an archive whose standing rule is verified accuracy. The gap links send researchers to noindex
  searches instead of the fixed year pages.
- **Severity:** Medium
- **Recommendation:**
  - Add `scope=all` to every coverage link that counts both collections, and to the message page's "No source
    yet" link. (Or make that link follow the message's collection.)
  - Point gap dates at `/patch/year/<y>/#d-<date>`.
  - These are link-only changes, with no new addresses.
- **Confidence:** High
- **Kind:** Defect

### UXA-5. The message header doesn't mention other versions, linked messages, or the source's page; they appear only at the bottom
- **Finding:** The one-line provenance summary (new since round 1, and good) covers copies and notes. It doesn't
  mention the two relations researchers most need for dating: **other versions** (a replacement message) and
  **linked messages** (another message that dates this one). Both sit after the full text. The source name in the
  summary is bold text, not a link, so getting to the source's messages takes two steps.
- **Location:** `view_patch_message.html` `.provenance-summary` (lines around 505–520), with "Other versions of
  this message" inside `section.provenance` and "Linked messages" in `section.message-references`, both after
  `#patch-lines`.
- **Evidence:**
  - `1999-11-16-1` (Feign Death): "Linked messages" ("Referred to by: December 1, 1999 7:00am, lines 9–10: 'The
    Feign Death changes which were mentioned on November 16th are now live.'") is at y=2,014 of 2,620 at 1440, and
    y=4,171 of 6,108 at 390. The header says only "Earliest copy found: eqic.net · 2 other copies · notes".
  - `2000-08-16-1`: its summary is "Earliest copy found: Baldio · 4 other copies · notes · Sources and notes".
    The other version (whose text begins "This patch message is a replacement for the one posted earlier") and
    the Compare link come only at y=1,120.
  - Compare is reachable from nowhere else.
- **User impact:** the date question (J2) has its answer on the page, but only for readers who scroll past the
  whole text. A developer reading `2000-08-16-1` may not realise a corrected version exists.
- **Severity:** Medium
- **Recommendation:** extend the existing summary line. Only add items that the page's own data shows, so
  verified-accuracy holds:
  - "· 1 other version (Compare)";
  - "· referred to by 1 message";
  - "· refers to 1 message";

  each linking to its section. Make the source name link to its source page. Leave the header and text untouched.
- **Confidence:** High
- **Kind:** UX problem (round 1 PRD-6 and C9; the linked-message part is new)

### UXA-6. Previous, Index and Next don't say where they go, and Next skips the other collection
- **Finding:** The year page interleaves both collections in date order. The message page's Previous and Next
  follow only the message's own collection, and they don't say so or name the destination. "Index" goes to the
  front page, not to the list the reader came from. "This date in the timeline" is still the label for the year
  page's `#d-` anchor.
- **Location:** `view_patch_message.html` lines 431–457; `views.view_patch_message` (`same_collection`).
- **Evidence:**
  - Context message `2000-05-31-1`: Next → `2000-08-31-1`, which skips every patch from June to August 2000.
  - Patch `1999-10-28-1`: Next → `1999-11-01-1`, which skips the October 29 news item that the 1999 page lists
    between them.
  - `shots/message-1440.png` shows three equal buttons: "‹ Previous", "⌂ Index", "Next ›".
- **User impact:** a developer stepping through the history message by message (a common emulator task) gets
  a sequence that differs from the year page. A reader who opens a context item and presses Next jumps three months.
- **Severity:** Medium
- **Recommendation:**
  - Label the buttons with their destinations ("‹ Oct 21, 1999", "Nov 1, 1999 ›"), and add "in patch history" or
    "in context" to the tooltip or visible text.
  - Rename "Index" to "Patch Archive" (the navbar's and the breadcrumbs' word) or "1999" (the year page at this
    message's `#d-` anchor).
  - Rename "This date in the timeline" to "This date on the 1999 page".

  Whether Next should follow both collections is the owner's choice. Labelling alone removes the surprise.
- **Confidence:** High
- **Kind:** UX problem (round 1 C9, PRD-10, quick wins 3 and 8, still open)

### UXA-7. Year, topic and source pages have no export, although the export endpoint already takes their filters
- **Finding:** The pages where researchers actually build their lists can't be downloaded. Exports exist only for
  the whole archive (front page) and for search results (patch history by default).
- **Location:** `patch/templates/patch/listing.html` (no export links); `views.exported_messages` already accepts
  `start_date`, `end_date`, `tag`, `source` and `collection`.
- **Evidence:** the year, topic and source pages link to no `/patch/export/` URL (link census in the route map).
  J9 takes 5 interactions plus typed dates, and silently drops context unless "Both" is chosen.
- **User impact:** an emulator developer who wants "every 1999 message as JSON" either downloads all 978 and
  filters them, or rebuilds the year as a search.
- **Severity:** Medium
- **Recommendation:** add "Download this list: JSON · CSV" to each listing page, built from existing parameters.
  For example, `/patch/export/json/?start_date=1999-01-01&end_date=1999-12-31` for a year, `?tag=spells` for a
  topic, and `?source=<name>` for a source, all with both collections, as the page lists. This needs no new routes
  and no permanent-address decisions, and the links are plain, crawlable `<a download>`.
- **Confidence:** High
- **Kind:** UX problem (round 1 C12, still open)

### UXA-8. Source pages don't describe the source, link its site, or list its other copies, though the data exists
- **Finding:** `SourceProfile` stores a `description` and a `home_url` for every source with a page. Only the
  coverage table shows them. The source page shows a list, with the source's own name repeated as a self-link
  in every row. The messages a source holds a copy of (but isn't credited for) are reachable only through
  coverage's noindex `?copy=` links.
- **Location:** `listing.source()` and `listing.html` (no profile fields passed or shown); `listing_table.html`
  (the source column); `coverage.html` (`row.profile.description`, `home_url`, `?copy=`).
- **Evidence:**
  - `/patch/source/eqic-net/` (`shots/source-1440.png`) opens "Patch messages credited to eqic.net. 26 patch
    history, 17 context…" with no word on what eqic.net was.
  - Its "Earliest copy found" column is 43 links to the page itself.
  - Coverage says eqic.net has 15 more copies, at `/patch/?copy=eqic.net`.
- **User impact:** a historian arriving from a citation ("earliest known copy: eqic.net") can't learn what the
  source is without finding the coverage page and scrolling to its last table (J6). The P99 wiki's 220 copies and
  the TAKP wiki's 249 have no crawlable page.
- **Severity:** Medium
- **Recommendation:**
  - On the source page, show the profile's description and "Site" link under the heading. These are
    already-verified site metadata.
  - Add "Also has a copy of N messages" linking to `/patch/?copy=<name>&scope=all`.
  - Drop the source column (or its link) on a source's own page.
  - If the owner wants copies crawlable, a later fixed address under the source
    (`/patch/source/<key>/copies/`) would fit the identity-based URL rule, but it isn't needed for the first step.
- **Confidence:** High
- **Kind:** UX problem (round 1 C11, still open)

### UXA-9. Topic and source pages run to hundreds of rows with no way to jump to a year
- **Finding:** Year pages got a month jump row. Topic and source pages, grouped by year, got only year headings,
  each with an id (`#year-2005`) that nothing links to. Each heading's link goes out to the full year page, which
  quietly leaves the topic.
- **Location:** `listing.html`, the `{% else %}` branch (`regroup … by patch_year`; `h2 id="year-…"` containing an
  `<a href="{% url 'patch:year' %}">`).
- **Evidence:** `/patch/topic/bug-fixes/` has 682 rows and is 31,493 px tall (52,593 px at 390). The 2005 heading
  is at y=9,261 (14,061 at 390). No jump navigation is present (checked in the DOM).
- **User impact:** "Spells changes in 2003" means scrolling about ten screens. A visitor who clicks the "2003"
  heading to narrow the list gets every 2003 message instead.
- **Severity:** Medium
- **Recommendation:**
  - Add the same jump row as the year pages, linking each year's `#year-YYYY` on the topic and source pages
    (the ids already exist).
  - Make the heading itself plain text, and put "all 2003 messages →" as a small separate link, so the scope
    change is explicit.
- **Confidence:** High
- **Kind:** UX problem (round 1 C7, the topic part, still open)

### UXA-10. The listing families' root addresses behave three different ways
- **Finding:**
  - `/patch/year/` is a real index page.
  - `/patch/topic/` 302s to `/patch/topics/` (plural, a method page).
  - `/patch/source/` 302s to the middle of the coverage page.
  - Meanwhile the real years index isn't linked from the front page, which repeats its table without the release
    note.
- **Location:** `listing.topic_root`, `listing.source_root`; `front.html` (no link to `patch:years`).
- **Evidence:** `curl` shows `/patch/topic/` → 302 `/patch/topics/`, and `/patch/source/` → 302
  `/patch/coverage/#sources`. The only inbound links to `/patch/year/` are listing breadcrumbs ("All years").
- **User impact:** a researcher who trims a URL, following the owner's "predictable" rule, gets three behaviours.
  The source index, which would be the natural home for UXA-8's descriptions, is the last table on a long
  statistics page.
- **Severity:** Low
- **Recommendation:**
  - Make `/patch/source/` a real sources index (name, description, site, credited count, copies count, with the
    rows moved or shared from coverage). Coverage links to it.
  - Optionally serve the topic list at `/patch/topic/`, and keep `/patch/topics/` working as the method page.
  - Both changes turn temporary redirects into pages, so no permanent address breaks.
  - Add "All years" to the front page's "By year" card.
- **Confidence:** Medium
- **Kind:** Opportunity

### UXA-11. Several pages go by more than one name
- **Finding:** Navigation labels for the same destination vary, and the filter-only lists are titled "Search
  Results".
- **Location and evidence:**
  - The coverage page (h1 "Coverage and sources") is linked as "Coverage", "Sources and coverage" (both on the
    front page), "About sources and coverage" (message), "about sources" (source pages) and "source" (years index).
  - The topics page (h1 "How topics are assigned") is linked as "All topics" in breadcrumbs.
  - `/patch/` is "Patch Archive" in the navbar and breadcrumbs, but "Index" on messages.
  - The message's "Messages with no source yet" link lands on an h2 "Search Results" with
    `<title>Search results…</title>` (`shots/filtered-1440.png`).
- **User impact:** small, but it adds up. Readers can't tell whether "Coverage" and "Sources and coverage" are
  two pages, and a filtered list looks like a failed search.
- **Severity:** Low
- **Recommendation:**
  - Use one link label per page: "Coverage and sources", "Topics" (with "how they're assigned" as body text),
    "Patch Archive".
  - On the results page, when there are no search words, use the filter as the heading ("Messages with no source
    yet", "Context messages, 1999"). The h1 stays.
- **Confidence:** High
- **Kind:** UX problem (round 1 C8, residual)

### UXA-12. Date-shaped lookups still dead-end
- **Finding:** The archive's identity is the date, but a date typed into search, or a guessed date address,
  finds nothing and offers no route on.
- **Location:** `search.py` (literal full-text); the `patch:view` route; `templates/404.html` (one link, Home).
- **Evidence:** `/patch/?q=1999-10-28` → "0 patch history messages found". `/patch/view/1999-10-28` (no `-1`) →
  404. On this debug server the 404 is Django's page; the production template links only to Home.
- **User impact:** researchers working from a date (most citations) take the long way: front page → year → month.
- **Severity:** Low
- **Recommendation:**
  - In the results view, recognise a `YYYY-MM-DD` query and redirect to `/patch/year/<y>/#d-<date>`, or show "Go
    to October 28, 1999 on the 1999 page" above the results.
  - For a missing message slug in the date form, have the 404 offer that day's year-page anchor.
  - Neither creates a new permanent address.
- **Confidence:** High
- **Kind:** Opportunity (round 1 PRD-16, still open)

### UXA-13. The correction journey still returns the reader to the top of the message, with the form folded
- **Finding:** The logged-out link sends `next` to the message address. After login the reader lands at the
  top, and the "Suggest a correction" form is folded away about 2,000–20,000 px down. Selected lines (`#L13-L15`)
  aren't carried over.
- **Location:** `includes/correction_form.html`, the logged-out branch
  (`?next={{ patch_message.get_absolute_url|urlencode }}`).
- **Evidence:** the template line above. Direct GET of `/correction/` redirects to
  `/accounts/login/?next=/patch/view/1999-10-28-1/correction/`, so the correction page itself would be a better
  `next`.
- **User impact:** the visitor most willing to help has to find their place again. That costs little but loses
  goodwill.
- **Severity:** Low
- **Recommendation:** point `next` at `/patch/view/<slug>/correction/` (the form open on its own page), and have
  the line-selection script append the current `#L…` to it.
- **Confidence:** High (from code; logged-in flow not run)
- **Kind:** UX problem (round 1 C17, still open)

### UXA-14. No "you are here" for the patch section, and the site search hands off in a new tab
- **Finding:** The navbar's "Patch Archive" link has no active state or `aria-current` on any patch page. The
  site-wide search window's "More Patch History (n+)" opens `/patch/?q=` in a new tab and always appends "+".
- **Location:** `templates/includes/navbar.html` lines 274–278 (a static `class="nav-link"`);
  `static/js/search.js` lines 757–761 (`target="_blank"`, `${results.patches.length}+`).
- **Evidence:** the served navbar HTML on `/patch/year/1999/` and on messages (no `active`). The search API
  returns at most 8 patches, so 3 results read "(3+)".
- **User impact:** minor. On a site with several archives, the active state is the only cue to which archive
  you're in. The new tab breaks Back, the return path J7 relies on.
- **Severity:** Low
- **Recommendation:**
  - Mark the link active (and `aria-current="page"` on `/patch/` itself) when `request.resolver_match.app_name ==
    'patch'`.
  - Open "More" in the same tab, and show "+" only when the API hit its limit of 8.
- **Confidence:** High
- **Kind:** Defect

### UXA-15. On phones, the front page and every results page start with about 1,200 px of form
- **Finding:** At 390 px the seven-field search form stacks to a full screen and a half. On results, the form
  comes back in full above the matches.
- **Location:** `includes/search_form.html` (every field always shown); `front.html` and `index.html`.
- **Evidence:** at 390×844, the front page's "By year" heading is at y=1,218 (topics at 2,748). The results
  heading is at y=1,194 and the first card at y=1,573 (`shots/front-390.png`, `shots/search-390.png`).
- **User impact:** phone users re-scroll the form on every search. The audience is mostly at a desk, so this is
  secondary.
- **Severity:** Low
- **Recommendation:** on the results page only, below 576 px, show the search box and Search button and fold the
  other five fields into a `<details>` labelled with the active refinements ("Filters: Spells · Patch history"). It
  works without JavaScript. Leave the desktop form as it is.
- **Confidence:** High
- **Kind:** UX problem (round 1 PRD-15, still open)

---

## Works well; leave as is

- **Front page composition:** search, then years with both counts, topics, sources, "More", then the latest 20.
  It is the order round 1 T1 recommended, and the years are above the fold at 1440.
- **One address per list:** `?tag=` and `?source=` used alone 301 to `/patch/topic/<slug>/` and
  `/patch/source/<key>/`. Old `/patch/tag/bugfix/` 301s to `/patch/topic/bug-fixes/`. `/patch/view/<slug>/` 301s
  to the no-slash address with its query. `/patch/year/1999` 301s to the slash form.
- **Year pages:** the month jump row, month headings with counts, `#d-` anchors with the target-row highlight, the
  release line on 1999 (sourced and quoted), and prev/next year. Coverage month cells link to `#m-` (337 links).
  J1 takes 3 clicks.
- **Breadcrumbs** on the listing pages ("← Patch Archive · All years · All topics").
- **Citation box:** "earliest known copy: <source>"; line-range URLs; the line note named when the selection
  covers it; the access-date caveat.
- **Linked messages** with the quoting words and line links, in both directions (`1999-11-16-1` ⇄
  `1999-12-01-1`). Only their placement needs work (UXA-5).
- **Sitemap:** pages, years, topics, sources, messages and raw text, all fixed addresses. Results pages are
  `noindex,follow`, which is right.
- **Page titles** are distinct and descriptive (e.g. "“feign death” - Search results - Patch Archive - EQ
  Archives").
- **The navbar's single "Patch Archive" entry,** with server-era tools under Tools switched by `game_tools`
  settings, fits the owner's "one archive among several" decision.
- **Trends ↔ search:** the search help links to trends for the same term, and each trend point opens that year's
  search.
- **Formatted tab (deferred, evidence only):** every message I opened selects Plain Text by default, while the
  Formatted tab sits first (`shots/message-1440.png`, `referenced-1440.png`). Line links, line notes and line
  citations work only in Plain Text, and the Formatted pane says so. From a wayfinding view, the tab order is the
  only cost of keeping it.
