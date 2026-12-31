> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# UX architecture review: patch app (information architecture, navigation, journeys)

Reviewer: UX architect. Prefix UXA-. Evidence from the review server (http://127.0.0.2:8765), the screenshots in
`shots/` (mine are `uxa-*`), and read-only code (patch/urls.py, views.py, listing.py, templates).

## Summary

The archive now has two complete, parallel structures that never meet. One is the old dynamic one: `/patch/`, a 2.3 MB
page that draws all 933 patch-history messages three times (cards, compact, expansions) and filters them with query
strings (`?tag=`, `?source=`, `?copy=`, `?scope=`, dates). The other is the new fixed-address one: `/patch/year/`,
`/patch/year/<y>/`, `/patch/tag/<t>/`, `/patch/source/<k>/`. The fixed pages are good: plain tables, oldest first, both
collections marked, links between them. But they sit behind the old structure. The main entry points (navbar, home
chart, index year chips, index topic chips, the "Credited to…" menu, the coverage grid) all lead into the query-string
world. The only index links to the fixed pages come after every card, tens of thousands of pixels down. The same
facet therefore has two or three destinations, each with different scope, counts, order and indexing.

Around that, the site chrome still describes a game database with a patch section (navbar Database / Tools / Patch
History / Wiki, a home page of "Collections" for items and NPCs, a footer of client downloads). It does not describe
the patch archive the owner wants. Inside the app the patch section has no navigation of its own. Years, topics,
sources, coverage and trends are reached through inline text links and buttons. Three things break journeys
outright: message, index and search pages all share the browser title "EQ Archives"; search drops topic and source
filters; and context messages link only to other context messages.

Strengths worth keeping when trading off: a message has a single permanent address with a slash redirect. Line links
update the citation. Listing breadcrumbs (`← Patch History · All years`) and the previous/next year links are clear.
"This date in the timeline" is the right idea, a date anchor on the year page.

### Route map as it is

| Route | Reached from | Links out to | Notes |
|---|---|---|---|
| `/` (home) | brand, every page | `/patch/` ("Browse all patch notes"), `/patch/#year-Y` (chart bars), 3 message pages | DB hub. "Collections" = Patch History, Items, NPCs… |
| `/patch/` | navbar "Patch History", message "Index", every breadcrumb | messages; `?tag=`, `?source=`, `?scope=` chips; `#year-Y` anchors; exports, feeds, coverage; fixed pages only in the bottom "Browse the whole archive" nav | 2,315,775 bytes, 2,799 message links (933 × 3 views) |
| `/patch/?q=…` | search form, global search modal ("More Patch History", opens a new tab), trends marks | messages, CSV/JSON of results, "Clear search" | noindex; no topic/source controls; unpaginated (`q=fixed`: 548 cards, 1.4 MB) |
| `/patch/view/<slug>` | every list | prev/next (same collection), Index → `/patch/`, `/patch/year/Y/`, `/patch/year/Y/#d-date`, `/patch/tag/t/`, source page or `?source=`, compare (versions only), raw, topics, coverage | `<title>` = "EQ Archives" |
| `/patch/year/` | bottom of `/patch/`, listing breadcrumbs | year pages, topics, coverage#sources | not linked from the top of `/patch/` or the home page |
| `/patch/year/<y>/` | message "All messages from Y", coverage year labels, bottom of `/patch/` | messages, sources, prev/next year | no month headings or jump links |
| `/patch/tag/` | — | 302 → `/patch/topics/` | |
| `/patch/tag/<t>/` | message topic chips, topics table, bottom of `/patch/` | messages, year pages, "All topics" (= methodology page) | up to 711 rows on one page |
| `/patch/source/` | — | 302 → `/patch/coverage/#sources` | |
| `/patch/source/<k>/` | message "All messages credited to X", listing Source column, coverage, bottom of `/patch/` | messages, year pages | no description of the source, no copies |
| `/patch/topics/` | index "How topics are assigned", message, `/patch/tag/` redirect | tag pages | titled "How topics are assigned" |
| `/patch/coverage/` | index "Coverage" button, message "About sources and coverage", `/patch/source/` redirect | year pages, `?start_date&end_date` month searches, `?copy=`, `?source=`, source pages, trends | the only index of sources and the only door to `?copy=` |
| `/patch/trends/` | search help text link, coverage paragraph | `/patch/?q=…&dates` | no other entry point |
| `/patch/compare/a/b/` | message "Other versions … (Compare)" only | the two messages, swap | fine for its purpose |
| `/patch/feed/`, `/feed/changes/`, `/export/*` | index header buttons, search results (exports) | — | not offered on any fixed listing page |
| `/patch/view/<slug>/correction/` | "Log in to suggest a correction" | login → back to the message | registration drops the return path |
| `/patch/type/…` | — | 404 | planned facet (plan step 2), not built |

### Main journeys, with click counts

| Journey | Best path today | Clicks / friction |
|---|---|---|
| Browse 1999 | Home → chart bar 1999 → `/patch/#year-1999` | 1 click, but it lands in the 2.3 MB card page, patch history only, **newest first within the year** (December before January). The fixed `/patch/year/1999/` (oldest first, with context) is reachable from the index only after all 933 cards: Patch History → scroll past every card → "1999". From a message it is 1 click ("All messages from 1999") |
| Find a topic across years ("Spells", then "charm") | Patch History → "Spells" chip | 2 clicks to a `?tag=spells` card list (patch history only). Typing "charm" in the search box **drops the tag** (the form has no hidden tag field). Combining the two needs a hand-edited URL, and the results header then hides the tag filter |
| Message → related messages | prev/next, year sidebar, topic chip, "This date in the timeline" | 1 click each. Same-day context is visible only through the timeline link. From a context message, prev/next and the sidebar stay inside context (Jan 14, 2001 letter → next is April) |
| Source → its messages | message → "All messages credited to X" | 1 click. Learning what the source is takes 2 more clicks (about sources → find the row on coverage). Messages where it is a copy: coverage → copies count → `?copy=` (3+) |
| Search results → message → back | results → message → "Index" | "Index" goes to unfiltered `/patch/`; the query is lost. Only browser Back returns to the results. The message page does not highlight the terms |
| Cite a passage | message → "Cite this message" → copy | 2 clicks (3–4 with a line range: select line, shift-select, then copy). Good |
| Export one year | Patch History → From 1999-01-01 → To 1999-12-31 → (Collection: Both) → Search → CSV | about 6 actions. The year page itself has no export. The index's own "JSON" button downloads 978 messages while the page says 933 |

---

## Findings (by severity)

### UXA-1. The fixed listing pages are hidden behind a 2.3 MB all-messages page; every main entry point skips them
- **Location:** `/patch/` (patch/templates/patch/index.html lines 745–862); home chart (accounts/templates/accounts/index.html line 91); message "Index" button (view_patch_message.html line 428).
- **Evidence:** `/patch/` is 2,315,775 bytes with 2,799 message links: the 933 messages are rendered in cards, compact and expansion views at once. The sticky year chips link to `#year-1999` anchors in this page, not to `/patch/year/1999/`. The home chart bars link to `/patch/#year-1999`. The only index links to `/patch/year/`, `/patch/tag/…` and `/patch/source/…` are in the `<nav class="browse-pages">` placed after the expansion view, below every card. The 1440×4000 capture `uxa-index-tall-1440.png` only gets down to 2024. Within a year the index runs newest first (`order_by('-patch_year', '-patch_date', …)`), so reading 1999 there means reading December first.
- **User impact:** A researcher who wants "all of 1999 in order" lands on the wrong page from every obvious control. The page they need (oldest first, context marked, a date anchor per day, a stable address to cite) is effectively undiscoverable unless they happen to come from a message. On mobile and slow connections the index is a heavy load just to reach a year. Crawlers do follow the bottom nav, but people don't scroll there.
- **Severity:** High
- **Recommendation:** Make the fixed pages the browse structure. Point the year chips, the home chart bars and the message "Index" link at `/patch/year/<y>/` and `/patch/year/`. Turn `/patch/` into a short front page (search box; years with counts; topics; sources; latest N messages; links to coverage, trends, feeds, exports) instead of the whole archive drawn three times. Keep the full list available as the year pages and as exports.
- **Confidence:** High
- **Kind:** UX problem

### UXA-2. Every facet has two or three destinations with different scope, counts, order and indexing
- **Location:** year: `/patch/#year-Y` vs `/patch/year/Y/` vs coverage month cells `/patch/?start_date…`. Topic: index chips `?tag=spells` vs message chips and topics table `/patch/tag/spells/`. Source: index "Credited to…" select `?source=` vs the listing Source column and message link `/patch/source/<k>/`.
- **Evidence:** On the same `/patch/` page the sticky chip reads "1999 (85)" (patch history) and the bottom nav reads "1999 (97)" (both collections). `?tag=spells` lists patch history only, as newest-first cards, and is noindex. `/patch/tag/spells/` lists both collections in an oldest-first table (472 rows) and is canonical. A message's "Spells" chip goes to the second and the index's "Spells" chip to the first. The source select, the "No source yet" and "Translated" chips, and `?copy=` exist only as query filters. The listing pages (listing.py docstring) say a source without a profile falls back to `?source=`, so one Source column mixes path and query links.
- **User impact:** Researchers get two "Spells" lists, or two "1999" lists, that disagree in count and order with nothing on screen to explain it. They can't tell which one is the archive's real list or which to cite. It also undercuts the owner's preservation goal: the list people actually use and share is the noindex query one.
- **Severity:** High
- **Recommendation:** Pick one canonical destination per facet value, the path page. Make the query strings refinements of it, not alternatives. Topic and source chips on the index should link to `/patch/tag/<t>/` and `/patch/source/<k>/`. A query-filtered list should carry a line such as "This is a filtered view of /patch/tag/spells/" with a link. Use one count convention per label: when two counts are needed, show both ("85 + 12 context").
- **Confidence:** High
- **Kind:** UX problem

### UXA-3. Message, index and search pages all have the browser title "EQ Archives"
- **Location:** patch/templates/patch/view_patch_message.html and index.html define no `{% block title %}` (templates/base.html line 39 falls back to `SITE_NAME`).
- **Evidence:** `curl` titles: `/patch/`, `/patch/?q=feign+death`, `/patch/view/1999-10-28-1` and `/patch/view/2001-01-14-1` all return `<title>EQ Archives</title>`. The listing pages, topics, coverage, trends and compare do have specific titles ("Patch messages from 1999 - Patch History - EQ Archives"). The message page fills `og_title` but not `title`.
- **User impact:** Browser tabs, history, bookmarks, and Back/Forward long-press menus can't tell messages apart. A researcher comparing five messages in tabs sees five identical "EQ Archives" tabs. Search engines and Internet Archive listings also get the same title for 978 pages, which works against the archive's main preservation and citation goal.
- **Severity:** High
- **Recommendation:** Add title blocks: message `"{title} ({date}) - Patch History - {SITE_NAME}"`; index `"EverQuest patch history - {SITE_NAME}"`; search `"Search: {q} - Patch History - {SITE_NAME}"`.
- **Confidence:** High
- **Kind:** Defect

### UXA-4. Search and filters don't combine: the search form drops topic and source, and results hide the filter controls
- **Location:** index.html search form (lines 487–537: no hidden `tag`, `source` or `copy` inputs); search branch (lines 540–650: no topic or source strip); results header (lines 546–558).
- **Evidence:** From `/patch/?tag=spells`, typing "charm" and pressing Search submits only `q`, dates, scope and sort, so the tag is lost. The backend supports the combination (`search_patches(…, tag, …, source, copy, collection)`), and `/patch/?tag=spells&q=charm` returns "77 patch history messages found". But that header doesn't mention Spells, and the only way out is "× Clear search", which clears everything. The search results page (`uxa-search.html`) has no topic chips, no source control and no "copy" control.
- **User impact:** "When did charm change, among spell messages, before 2002?" is a core research query, and the UI can't build it. Users either lose a filter without noticing or end up with a silently filtered result set they can't see or adjust. That is the worst case for a verified-accuracy archive.
- **Severity:** High
- **Recommendation:** Treat search and filters as one form. Carry the active tag, source and copy filters as hidden fields (or visible chips) in the search form. Show the topic and source controls on results too. List every active filter in the results header with an individual remove (×) link.
- **Confidence:** High
- **Kind:** Defect

### UXA-5. The site chrome contradicts "the site is just the patch app", and the patch section has no navigation of its own
- **Location:** templates/includes/navbar.html (Database mega-menu lines 31–158 with no `game_tools` guard, Tools, Patch History line 275, a hard-coded Wiki link at line 282); home page (accounts/templates/accounts/index.html: "Collections" grid, game-data notice); templates/footer.html (Download the Client, Server Source Code, TAKP links); brand tagline "EverQuest Database & History".
- **Evidence:** Every patch page shows four top-level entries, and three of them aren't the archive. "Patch History" is one plain link to `/patch/`, with no active state (the navbar has no `active` or `aria-current` code). Years, Topics, Sources, Coverage, Trends and Feeds have no persistent navigation: Trends is reached only from the search help text and a coverage paragraph, the years index only from breadcrumbs and the bottom of `/patch/`. `GAME_SERVER_TOOLS` can switch off server tools, but nothing switches off the Database menu or the home page's DB hub. Message pages can also link into quest, NPC, item, spell and zone pages (view_patch_message.html lines 657–713), which would dead-end if those apps were hidden.
- **User impact:** Visitors read the site as a game database with a patch section, and the patch archive's own sections can't be found without knowing where the text links are. On mobile, the hamburger menu leads to DB menus first.
- **Severity:** High
- **Recommendation:** Add an archive-mode setting, consistent with the operator-template rule (toggle, don't remove). In archive mode: `/` becomes the patch front page; the navbar becomes the patch sections (Browse by year · Topics · Sources · Coverage · Trends · Search), with an active state; the Database and Tools menus, the DB "Collections" and the client-download footer are hidden; DB cross-links on message pages are hidden when their app is off. The footer should carry the archive's own links (about, coverage, feeds, exports, sitemap).
- **Confidence:** High
- **Kind:** Opportunity

### UXA-6. "Patch History" names the app, one of the two collections and the home-page card; "Collection" means two different things
- **Location:** navbar "Patch History"; `/patch/` heading "EverQuest Patch History"; collection label "Patch history · Patch" on messages; listing headings "Patch messages from 1999" over "85 patch history, 12 context"; home "Collections" (Patch History, Items, NPCs…) vs the patch app's "Collection: Patch history / Context / Both"; feed title "EverQuest Patch Archive"; message button "Index"; "patch notes" (home, search placeholder, global search) vs "patch messages" (listings).
- **Evidence:** The breadcrumb on a context message's year page reads "← Patch History", meaning the app, while the same page uses "patch history" to mean the collection that excludes the context it lists. `/patch/year/1999/` is titled "Patch messages from 1999" yet includes 12 messages that by the site's own rule are not patch messages. On the home page, "Collections" means site sections; inside the app, "Collection" is the history/context split.
- **User impact:** The history/context distinction is the archive's most important classification, and it shares a name with the whole app. Researchers can't tell from a label whether a count or list includes context.
- **Severity:** Medium
- **Recommendation:** Give the app a name distinct from the collection (for example "EverQuest Patch Archive", already the feed title) and keep "patch history" only for the collection. Retitle listing pages "Messages from 1999" (or "1999: patch history and context"). Rename the message "Index" button to what it opens ("All messages" / "Browse"). Keep "Collection" for history/context only, and rename the home grid heading.
- **Confidence:** High
- **Kind:** UX problem

### UXA-7. Topics vs tags: the topic index is a methodology page, slugs don't match labels, and the broadest topic covers 73% of the archive
- **Location:** `/patch/tag/` → 302 → `/patch/topics/` ("How topics are assigned"); listing breadcrumb "All topics" (listing.html line 14); tag slugs.
- **Evidence:** Slugs vs labels: `bugfix` = "Bug Fixes", `content` = "New Content", `server` = "Server Infrastructure", `class_changes` (underscore) = "Class Changes". These addresses are meant to be permanent and aren't deployed yet. Row counts: bugfix 711, items 491, spells 472, class_changes 447, zones 421 out of 978 messages. The topics page says a message mentioning "mana" once is tagged Spells. The UI says "Topics (automatic)", the URL `/tag/`, the sitemap `sitemap-tags.xml`.
- **User impact:** The "All topics" link opens an explanation of keyword matching instead of a topic directory. A topic that matches three quarters of the archive doesn't narrow anything, so for most real questions it's just a slower route than search. Mismatched slugs will be permanent once crawled.
- **Severity:** Medium
- **Recommendation:** Before deploying, settle the slugs to match the labels (`bug-fixes`, `new-content`, `server-infrastructure`, `class-changes`, with redirects from the old ones) and use one word, "topic", in the URL and UI. Make `/patch/tag/` (or `/patch/topic/`) a real directory page: topics with counts, split by collection, and the method text as a short note linking to the full explanation. Consider keeping the very broad topics only as search refinements.
- **Confidence:** High (Medium on the slug-rename cost)
- **Kind:** UX problem

### UXA-8. Source pages don't say what the source is or show its copies; the source index lives inside coverage
- **Location:** `/patch/source/<k>/` (listing.html; `source()` in listing.py); `/patch/source/` → 302 → `/patch/coverage/#sources`; coverage sources table (coverage.html lines 151–190).
- **Evidence:** `/patch/source/eqtrade-com/` shows only "Patch messages credited to eqtrade.com", the counts and the table. The source's description and home link (`SourceProfile.description`, `home_url`) appear only in the coverage table. Messages that list a source as another copy appear only via `?copy=<name>`, a noindex query page reached only by clicking the "copies" number on coverage. The breadcrumb on a source page offers "All years" but not "All sources".
- **User impact:** Provenance is central to the owner's verified-only rule, but the page for a source can't answer "what is eqtrade.com and how reliable is it?" or "which other messages does it have a copy of?" Researchers have to cross to coverage and read a long table.
- **Severity:** Medium
- **Recommendation:** Put the profile (description, home link, date range, credited count, copies count) at the top of each source page. Add a second section, "Also has a copy of", from the copies data. Add an "All sources" breadcrumb. Give the sources table its own page at `/patch/source/` rather than redirecting into coverage.
- **Confidence:** High
- **Kind:** UX problem

### UXA-9. Search scent and return path: excerpts hide the match, the message doesn't show the terms, and "Index" loses the search
- **Location:** search result cards (index.html lines 587–610; `.patch-preview-text` is clamped to 2 lines at lines 187–191; `excerpt(before=100)` in views.py); the message "Index" button.
- **Evidence:** For `?q=feign+death`, 22 of 23 excerpts start the highlighted match 105–118 characters in, past what two clamped lines show at card width. The capture `uxa-search-tall-1440.png` shows no visible highlight except on the November 16, 1999 card. The result link is a bare `/patch/view/<slug>` with no query, so the message page doesn't mark the terms. The message "Index" button goes to unfiltered `/patch/`.
- **User impact:** Users can't judge from the list which results are relevant: most titles are just dates, so the excerpt is the only clue, and the clue is clipped. Once on a 80-line message they have to find the term themselves, and the visible way back discards the search.
- **Severity:** Medium
- **Recommendation:** Start excerpts about 30–40 characters before the match, or drop the clamp in search mode. Pass the query to the message (for example `?hl=feign+death`, kept out of canonical) to highlight terms and jump to the first matching line (the `#L` anchors already exist). When the user came from results, show "← Back to results for 'feign death'".
- **Confidence:** High
- **Kind:** UX problem

### UXA-10. Context and patch history are disconnected in navigation
- **Location:** view_patch_message.html prev/next and the year sidebar (`same_collection` in `view_patch_message`, views.py); `message-context-1440.png`.
- **Evidence:** On the January 14, 2001 Producer's Letter (context), the sidebar reads "Context in 2001", with 4 months, and Next jumps to April. A patch page shows no context posted around its date, and a context page shows no patches. The plan's step 4 ("Context" linked items and "Posted around this date") is not present. The only bridge is the small "This date in the timeline" link to the year page anchor.
- **User impact:** The owner keeps context because it helps explain changes. In practice a researcher reading a producer letter can't step to the patches it discusses, and a researcher reading a patch never learns that a developer explanation exists two days later.
- **Severity:** Medium
- **Recommendation:** Add a small "Around this date" block to every message: the nearest messages of the other collection within ±N days, labelled "posted near this date, not necessarily related", as planned. Add the verified ContextLink section when it exists. Rename "This date in the timeline" to "See this date among all 1999 messages", which says what it does.
- **Confidence:** High
- **Kind:** Opportunity

### UXA-11. Exports and feeds are missing where researchers list things, and the index export doesn't match the list shown
- **Location:** listing.html and years.html (no export or feed links); index header buttons (index.html lines 669–683); `export_query` logic in views.py.
- **Evidence:** `/patch/year/1999/`, `/patch/tag/spells/` and `/patch/source/…/` offer no CSV, JSON or RSS. Exporting one year means rebuilding it as a date-range search (about 6 actions) and switching Collection to "Both" to match the year page. On unfiltered `/patch/` the header says "933 patch history messages", but the "JSON"/"CSV" buttons download all 978. Only the hover title says "(patch history and context)".
- **User impact:** The pages a researcher has just read and wants to cite as a dataset can't be downloaded as shown. The main download silently includes messages the page excluded.
- **Severity:** Medium
- **Recommendation:** Add "Download this list (CSV / JSON)" to each listing page, using existing filters (`start_date`/`end_date`, `tag`, `source`, `collection=all`). Label the index buttons with what they hold ("Whole archive, 978: CSV / JSON"), or make them match the visible list and offer the whole archive separately.
- **Confidence:** High
- **Kind:** UX problem

### UXA-12. Expansion era and message type aren't browsable facets
- **Location:** index "Expansions" view (a JS toggle, `setBrowseView('expansion')`, with no URL state); expansion badge on messages (a non-link `<span>`); no type filter in `search_patches`; `/patch/type/` returns 404 though plan step 2 specifies it.
- **Evidence:** You can't link to "Kunark-era messages" or combine an expansion with search. The Cards/Compact/Expansions choice resets on reload. You can't list change notices or developer posts on their own: `?scope=context` mixes news, press releases and developer posts.
- **User impact:** The primary audience, emulator developers working on a client or server era (TAKP is classic through Planes of Power), thinks in expansions, and that model exists only as a throwaway view. Historians looking for producer letters or change notices have no list of them.
- **Severity:** Medium
- **Recommendation:** Add expansion and type as path facets in the same pattern (`/patch/expansion/kunark/`, `/patch/type/developer-post/`), plus an expansion filter in search. Link the message's expansion and type badges to those pages.
- **Confidence:** Medium (expansion-as-primary-model is inferred from the audience brief)
- **Kind:** Opportunity

### UXA-13. Large lists have no in-page wayfinding
- **Location:** listing.html (tag and source pages regroup by year under `<h2 id="year-Y">` with no jump list); year pages (no month grouping); search results (no pagination).
- **Evidence:** `/patch/tag/bugfix/` has 711 rows, items 491, spells 472, class_changes 447, all on one page with no year index at the top. `/patch/year/1999/` runs 97 rows with no month headings, although every date has an `#d-YYYY-MM-DD` anchor. `/patch/?q=fixed` returns 548 cards in one 1.4 MB page.
- **User impact:** Finding "spells messages from 2003" means scrolling hundreds of rows. The date anchors that exist can't be reached from the page itself.
- **Severity:** Medium
- **Recommendation:** Add a year jump bar at the top of tag and source pages, linking the existing `#year-Y` ids. Add month subheadings and a month jump bar on year pages, with an id per month. Consider a "jump to date" field that goes to the nearest `#d-` anchor, which directly serves "what was live on date X". Paginate or chunk search results, or offer the list view by default above about 100 results.
- **Confidence:** High
- **Kind:** UX problem

### UXA-14. Sort order is inconsistent across views, and search offers no "oldest first"
- **Location:** `/patch/` (newest first, even within a year); search sort options "Newest first" and "Best match" (index.html lines 521–524); listing pages and exports (oldest first); message sidebar (chronological).
- **Evidence:** The same 1999 messages appear December→January on `/patch/#year-1999` and January→December on `/patch/year/1999/`. Search can't be sorted oldest first, although exports of the same search come out oldest first.
- **User impact:** Researching "when did X change" is a chronological reading task. The default views run backwards, and switching between views reverses the order.
- **Severity:** Low
- **Recommendation:** Add "Oldest first" to the search sort, and make chronological order the default for any list scoped to a year, topic or source. Keep newest-first only for a "latest messages" block.
- **Confidence:** High
- **Kind:** UX problem

### UXA-15. Duplicated controls and repeated rule text on the index
- **Location:** `/patch/`: the "Collection" select in the search form, plus the "Collection" chip strip in the browse panel; the collection rule paragraph (`collection_rule`) printed twice on one screen (index.html lines 532–535 and 707); repeated again on each listing page and in the message tooltip.
- **Evidence:** `index-1440.png` shows the same 3-sentence definition twice within one viewport, and two controls for the same scope, one applying on submit and the other on click.
- **User impact:** Repeating the rule takes space and makes it easier to skim past. Two controls with different behaviour for one setting invite the "which one counts?" question, especially since the browse chips keep tag and source and the search form doesn't (UXA-4).
- **Severity:** Low
- **Recommendation:** Keep one Collection control per page. State the rule once per page in a compact form ("Patch history: patches, hotfixes, change notices · Context: news, press, developer posts", linked to the full definition), with the full text on an about/coverage page.
- **Confidence:** High
- **Kind:** UX problem

### UXA-16. Coverage drills into noindex searches rather than the fixed pages
- **Location:** coverage.html: month cells link to `/patch/?start_date…&end_date…` (line 90); gap endpoints link to single-day searches (lines 119–120); the context column links to `?scope=context&dates` (line 98).
- **Evidence:** A month cell for March 1999 opens a search-results page. The gap row "after" date opens a one-day search instead of the message itself, although the year page has a `#d-1999-03-…` anchor for every date.
- **User impact:** Coverage is a hub researchers use to orient themselves, and its drill-downs leave the stable structure for query pages that aren't preserved or meant for citing. One-day searches add a click before the message.
- **Severity:** Low
- **Recommendation:** Link month cells to `/patch/year/Y/#m-MM` (with month anchors per UXA-13), and gap endpoints to the message permalink, or to the `#d-` anchor when a date has several messages.
- **Confidence:** High
- **Kind:** UX problem

### UXA-17. The correction journey loses the visitor's place
- **Location:** correction_form.html line 25 (`?next=<message URL>` without `#suggest-correction`); accounts/templates/accounts/login.html line 43 ("Create an account" with no `next`); `register_request` redirects to `accounts:index`.
- **Evidence:** After login the visitor lands at the top of the message, while the folded "Suggest a correction" sits at the very bottom (after up to 80+ lines of text in `uxa-message-tall-1440.png`). A visitor without an account who registers is sent to the home page. The login page gives no hint of why they're there.
- **User impact:** A historian who spots an error (the contribution the archive most needs) has to find the message again and then the form. Some will give up.
- **Severity:** Low
- **Recommendation:** Use `next=<url>#suggest-correction` and open the `<details>` when the hash targets it. Carry `next` through registration. Show a line on the login page such as "Log in to suggest a correction to *October 28, 1999 7:00am*".
- **Confidence:** High (code-traced; login not exercised)
- **Kind:** UX problem

### UXA-18. Secondary tools are reachable only through incidental links
- **Location:** Trends (search help text, coverage paragraph); Compare (only "Other versions … (Compare)" on messages with variants); "Added or corrected" feed (index header only); the years index (breadcrumbs and the bottom of `/patch/`).
- **Evidence:** No page lists the archive's tools. The global search modal's "More Patch History" opens `/patch/?q=…` in a new tab (static/js/search.js line 755), which splits the session.
- **User impact:** Useful research tools (term frequency by year, change feed) are found by accident. A new tab from the global search breaks Back navigation.
- **Severity:** Low
- **Recommendation:** Fold these into the patch-section navigation proposed in UXA-5 and the short `/patch/` front page in UXA-1. Open the global-search "More" link in the same tab.
- **Confidence:** Medium
- **Kind:** Opportunity
