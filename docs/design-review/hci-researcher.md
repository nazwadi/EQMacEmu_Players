> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# HCI / usability review: patch-history archive

Reviewer: HCI / usability researcher (Nielsen's heuristics, cognitive load, affordances, signifiers and feedback, mental models, error prevention and recovery, consistency).
Method: walked the seven brief tasks as a first-time visitor and as a returning researcher on the review server (http://127.0.0.2:8765), at 1440, 768 and 390 px. I used the provided screenshots and took my own (`shots/hci-*.png`), checked behaviour with curl, and read the templates, views and JS. I ran one read-only ORM count (markdown_edited, date_basis) on the dev copy. Counts are from the dev copy.

## Overall assessment

The message page itself is strong. It gives the full text with stable line numbers, real `#L5-L9` links in the HTML, a copy-link button, honest date-basis wording, detailed per-copy provenance notes and a good compare view. Nobody else serves this audience this carefully. The usability problems sit around it, on the routes a researcher takes to reach a message and to trust what they cite:

1. **Finding things.** Search hides its own evidence. Excerpts are clipped before the highlighted match. Topic and source filters silently drop out or go invisible when you search. The default "Patch history" scope returns "No patches found" for terms that exist in context, with no hint.
2. **Month-level browsing.** There is no first-class "what changed in month X" route. The year page has no months, and titles that are just dates give no information scent. The coverage grid's month cells lead to a newest-first "Search Results" page.
3. **Provenance and citation.** The provenance block sits under the full text. A line the notes say is missing from the credited source is not marked where a reader would cite it. The generated citation names EQ Archives as the publisher, dated 1999, and leaves out the original source.
4. **Chrome.** The site-wide search modal on the navbar and home page returns HTTP 500 for every query. The cause is an index/query mismatch. On a phone, the index puts about 2,400 px of controls before the first message, and its sticky year bar then covers over half the screen.

Many problems are consistency problems: two Collection controls, two sets of year buttons that behave differently, three different default sort orders, and the collection rule paragraph repeated on six pages. Each is small, but together they make a returning researcher's mental model harder to form than it needs to be.

---

## Findings (ordered by severity)

### HCI-1: The site-wide search (navbar and home page) fails for every query, and its patch results disagree with the patch page
- **Location:** `common/api.py` lines ~136-147 (patch part of `/common/api/search/`); `static/js/search.js` ~487-510 (error handling); navbar search button and home-page search box.
- **Evidence:** `curl /common/api/search/?q=feign` → **500**, `OperationalError (1191, "Can't find FULLTEXT index matching the column list")`. The query uses `MATCH(title, body_plaintext, body_markdown)`, but migration `0043_year_from_date_unique_date_number_fulltext.py` rebuilds the index as `(title, body_plaintext)`, and `patch/search.py` uses `FULLTEXT_COLUMNS = 'title, body_plaintext'`. The whole JSON response fails, so items, spells, NPCs and zones vanish too. The user sees "Search failed. Please try again." Retrying cannot help. Separately, when it works the modal uses `NATURAL LANGUAGE MODE` (any word, ranked), while the patch page states "All words must appear" (boolean). So "More Patch History (8+)" can lead to a page with fewer or no results. That link also opens in a new tab (`target="_blank"`), unlike every other link in the modal.
- **User impact:** The most prominent search on the site, the home-page hero placeholder "Search items, spells, NPCs, zones, patch notes...", is dead. The error message gives a false recovery path (Nielsen #9). A first-time visitor will conclude the site is broken.
- **Severity:** Critical
- **Recommendation:** Use the same column list as `patch/search.py` (share the constant). Make the modal use the patch page's boolean query builder, so the two searches agree and the "More" link reproduces the results. Send the "More" link to the same tab. If the error persists, show "Patch search is unavailable" and still render the other result groups.
- **Confidence:** High (reproduced on the review server; any database migrated to 0043 has the 2-column index).
- **Kind:** Defect

### HCI-2: Search excerpts cut off the match they exist to show
- **Location:** `patch/views.py` `excerpt()` (100 characters before the first match); `index.html` `.patch-preview-text { -webkit-line-clamp: 2; font-size: .75rem }` in roughly 300 px cards.
- **Evidence:** `shots/hci-search-tall-1440.png` (`?q=feign+death`, 23 results): only 1 of 23 cards (Nov 16, 1999) shows a highlighted term. The HTML contains `<span class="search-highlight">` in the others, but after about 100 characters of lead-in, past the 2-line clamp. For example, the April 15, 2020 card shows "... that occurs during the middle phases of the fight are now variable..." and the "Till **Death** Do Us Part" match is clipped.
- **User impact:** The core "when did X change" task depends on scanning excerpts to judge relevance (information scent). Now every result looks alike and must be opened. Users also can't tell a phrase match from a scattered-words match, which matters because unquoted queries are AND-of-words ("Till Death Do Us Part" matches *feign death*).
- **Severity:** High
- **Recommendation:** Start the excerpt about 30-40 characters before the match, or clamp to 3-4 lines in search mode only. Better still, show 1-3 short matching snippets per result, as in the List view. Mark whether the excerpt is the phrase or separate words.
- **Confidence:** High
- **Kind:** Defect

### HCI-3: Topic and source filters silently disappear, or become invisible, once you search
- **Location:** `index.html` search form (`q`, dates, scope and sort only: no hidden `tag` or `source`); the search-results branch renders no topic or source strip; `views.index` passes `tag_filter`, `active_source` and `active_copy` to `search_patches`.
- **Evidence:** Choose Topics → Spells on `/patch/` (`?tag=spells`), then type a term and press Search: the form submits without `tag`, so the filter is dropped with no notice. In the other direction, a shared or bookmarked URL such as `/patch/?q=feign+death&tag=spells` returns **20** results instead of 23. The results header says only `"feign death" 20 patch history messages found`, with no chip or text naming the Spells filter. The CSV/JSON links carry `tag=spells`, so downloads are filtered by something the page never mentions.
- **User impact:** This breaks visibility of system status (Nielsen #1) and user control (#3). A researcher combining "spells" with a spell name either loses the filter without knowing, or gets an unexplained short list and wrongly concludes that a change isn't documented. For an archive whose value is completeness, an invisible filter is an accuracy risk.
- **Severity:** High
- **Recommendation:** On the results page, show all active filters (collection, topic, source, copy, dates) as removable chips next to the count. Carry `tag`, `source` and `copy` as hidden inputs in the search form, or put the topic and source pickers in the form itself.
- **Confidence:** High
- **Kind:** Defect

### HCI-4: The default "Patch history" scope gives a dead-end "No patches found" when context has the answer
- **Location:** `index.html` search results `{% empty %}` text "No patches found matching your criteria."; default `scope=history`.
- **Evidence:** `?q=ZEM` → 0 results, "No patches found matching your criteria." `?q=ZEM&scope=all` → 1 (the January 14, 2001 Producer's Letter, which defines the Zone Experience Multiplier). Likewise `zone experience multiplier`: 4 in history, 5 in all. The page doesn't say that context had matches.
- **User impact:** This is the exact case the history/context split was meant to support ("context helps researchers"). The empty state offers no recovery (Nielsen #9) and invites the wrong conclusion that the archive has nothing. First-time visitors won't know what "Collection" means or that it filtered them.
- **Severity:** High
- **Recommendation:** Always compute the count in the other collection. In the empty state, and as a line under non-empty results, say "1 more in context (developer posts, news): show them". In the empty state, also suggest quoting or unquoting and clearing date or topic filters.
- **Confidence:** High
- **Kind:** UX problem

### HCI-5: Provenance sits below the full text, and a line not in the credited source is unmarked where it would be cited
- **Location:** `view_patch_message.html` `<section class="provenance">` after the tab content; Notes rendered as plain text.
- **Evidence:** `shots/hci-message-tall-1440.png`: the Source block starts about 2,900 px down, after 83 lines. On the January 14, 2001 context message (`hci-context-tall-1440.png`) it is further still. The Notes say: "The line about the 'Misses' chat filter is only in the copy in the EverQuest live patch archive (patches-1999.txt), from a source not yet known; the Usenet post, eqic.net, the Project 1999 wiki and Dolalin's eq-archives lack it." That is line 14, but line 14 carries no marker, and the note doesn't link to `#L14`. A user who clicks L14 and copies the link or citation gets no warning.
- **User impact:** "Where did this text come from and how reliable is it" is a primary task for this audience and the owner's core rule. Users cite what they see near the line. A line with weaker provenance looks identical to the rest, and the only caveat sits off-screen below. Recognition beats recall (Nielsen #6): the warning needs to be where the decision happens.
- **Severity:** High
- **Recommendation:** Add a one-line provenance summary in the header (e.g. "Earliest copy found: Usenet alt.games.everquest, Oct 28, 1999 · 3 other copies · notes ↓") linking to the full section. Where a note concerns specific lines, link it to the `#L` range and mark those lines in the gutter (a small dagger linked to the note). This adds no text to the message. When a selected range includes a marked line, show the caveat in the citation note.
- **Confidence:** High (the per-line marking needs a small data addition, or linkified note ranges)
- **Kind:** UX problem

### HCI-6: The generated citation names the archive as publisher, dated 1999, and leaves out the original source and the date caveat
- **Location:** "Cite this message" box (`patch/citation.py`, rendered in `view_patch_message.html`).
- **Evidence:** Chicago: `"October 28, 1999  7:00am." EQ Archives. October 28, 1999. Accessed December 30, 2026. https://…/patch/view/1999-10-28-1.` The BibTeX has `howpublished = {EQ Archives}, year = {1999}`. Nothing names Usenet alt.games.everquest, the credited copy shown on the same page. For the 960 of 978 messages whose date basis is "unknown", nothing signals that the date may be posting or go-live. The title carries a double space. When lines are selected, the URL gains `#L…`, but no text version is recorded, though the plan says a text correction shifts line numbers (`text_corrected_at` exists).
- **User impact:** Researchers paste citations verbatim. This one claims EQ Archives published the text on Oct 28, 1999, which is more than the shown source supports (the owner's hard rule). A line citation can later point at different text with no way to detect it.
- **Severity:** High
- **Recommendation:** Model the citation as "original as transcribed by the archive": title, original venue and date ("posted to Usenet alt.games.everquest, October 28, 1999"), "transcribed in EQ Archives", URL, accessed date. Append "(date basis unknown)" where applicable. For line links, include the text's version date (`text_corrected_at` or first-published date), and show the old text or a notice when a line link predates a correction.
- **Confidence:** High
- **Kind:** Defect

### HCI-7: On phones, the index buries content under controls, then a sticky year bar takes over half the screen
- **Location:** `index.html`: `.year-nav-sticky { position: sticky; top: 80px }` (60px under 768px); `.year-group-header { position: sticky; top: 140px }` (100px under 768px), `z-index: 99` under the nav's 100.
- **Evidence:** `shots/hci-index-mtall-390.png`: the first message card starts at about y = 2,450 px, roughly three screens of search form, rule text (twice), view switcher, collection, topic and source strips. The year-button block is about 445 px tall (29 buttons in 10 rows) and sticks at 60 px, leaving about 340 px of an 844 px viewport for content while scrolling. The sticky year header (top 100 px) slides under the taller nav, so it is never visible. The same happens on desktop: the nav is about 133 px tall (80-213 px), so the header at 140 px is hidden. The "Credited to…" select overflows the card's right edge at 390 px.
- **User impact:** Mobile browsing is close to unusable: little reading area, a lot of scrolling before the first result, and a sticky header that never shows (wasted design). This breaks aesthetic and minimalist design (Nielsen #8) and adds cognitive load before any content appears.
- **Severity:** High
- **Recommendation:** On small screens, make the year jump a single `<select>` or one horizontally scrolling row, and don't make it sticky. Fold the filters into a "Filters (n active)" disclosure, and show the rule text once, collapsed. Offset the sticky year header by the measured nav height, or drop one of the two sticky elements.
- **Confidence:** Medium-High (heights measured from a full-page render and the CSS; the headless tool can't capture a scrolled state)
- **Kind:** Defect

### HCI-8: "What changed in month X" has no first-class route, and the routes that exist give poor information scent
- **Location:** `/patch/year/<y>/` (`listing.html`, `listing_table.html`); coverage grid month links; search-results cards.
- **Evidence:**
  - The year page (`hci-year2001-tall-1440.png`) is one 60-row table with no month headings or month anchors (only per-day `#d-…` anchors).
  - Most Title cells repeat the Date cell ("Jan 17, 2001 | January 17, 2001 3:00 am"), with no excerpt or topics. The scannable column is redundant, and the useful one (what changed) is missing.
  - The coverage grid's month cells link to `/patch/?start_date=2001-03-01&end_date=2001-03-31` (`hci-month-1440.png`). That is a page titled "Search Results" with "× Clear search", sorted **newest first**, in a 4-column card grid that reads right-to-left in time.
  - The cards don't show type: the two March 27/28 change notices look like patches.
  - The two versions of the Fan Faire message ("2:00 am" and "2:00 am (2)") look like two separate patches. Nothing explains "(2)" in either view.
- **User impact:** This is a headline task for emulator developers. Users must open each message to learn what it contained, and must reverse the order mentally to read a month's changes in sequence. The month URL is a query string, so it isn't a permanent, archivable address, contrary to the URL policy.
- **Severity:** Medium
- **Recommendation:**
  - On year pages, add month subheadings with `#m-03` anchors and a month jump row, and link coverage cells to them.
  - Replace the redundant Title cell with a one-line summary: the first lines of the message, or its topic chips.
  - Show type for every row and card, not just context.
  - Mark versions ("version of …") instead of a bare "(2)".
  - Sort date-range results oldest first by default.
- **Confidence:** High
- **Kind:** UX problem

### HCI-9: Sort order changes from view to view, and search has no oldest-first option
- **Location:** `/patch/` (newest first), year, tag and source listings ("oldest first"), search (`sort` = "Newest first" or "Best match" only), and coverage month links (newest first).
- **Evidence:** The `index.html` sort select has only `date` (newest) and `relevance`. Topic Spells via `/patch/?tag=spells` lists newest first in cards. `/patch/tag/spells/` lists oldest first in a table. These are the same set in two presentations and opposite orders.
- **User impact:** For "when did X *first* change", the user must scroll to the end of results, and with clipped excerpts (HCI-2) can't skim on the way. The inconsistent order breaks a returning user's expectations (Nielsen #4) and causes misreading of "first" and "last".
- **Severity:** Medium
- **Recommendation:** Add "Oldest first" to search. Pick one default per kind of view and label it in the header every time ("oldest first"), as the listings already do. Consider making `/patch/?tag=` simply link to `/patch/tag/<t>/`.
- **Confidence:** High
- **Kind:** UX problem

### HCI-10: /patch/ has duplicated controls with different behaviour, and the collection rule is repeated everywhere
- **Location:** `index.html`; `listing.html`; `years.html`; `coverage.html`.
- **Evidence:** `shots/index-1440.png`:
  - A "Collection" `<select>` in the search form (applies only when you press Search) and, 300 px lower, a "Collection" pill group (applies at once as links). They look like one concept but behave differently.
  - The same 5-sentence rule paragraph ("Patch history is patches, hotfixes and change notices; context is … A developer post is developer commentary…") appears twice on one screen, and again on year, tag, source, years and coverage pages.
  - Year buttons appear twice with identical labels ("2001 (55)"). The sticky set scrolls in-page with `preventDefault()`, so the URL doesn't change and Back doesn't return. The "Browse by year" set at the bottom navigates to `/patch/year/2001/`.
- **User impact:** Redundant controls and identical labels with different results raise cognitive load and errors (Nielsen #4, #8). A dense definition repeated everywhere turns into noise users learn to skip, including on the one occasion they need it.
- **Severity:** Medium
- **Recommendation:** Keep one Collection control: pills that also set the search scope, or a select only. Show the rule as a short gloss ("Patch history: patches, hotfixes, change notices · Context: news, press, developer posts") with a "What counts as which?" link or `<details>`. Make the in-page year buttons update the hash (or drop them in favour of the year pages), and label the two sets differently ("Jump to 2001" vs "2001 page").
- **Confidence:** High
- **Kind:** UX problem

### HCI-11: Left and right arrows anywhere on a message page leave it, with no modifier check and no notice
- **Location:** `view_patch_message.html` script: `document.addEventListener('keydown', …)` → `ArrowLeft` / `ArrowRight` set `location.href` to the previous or next message; skips only `INPUT` and `TEXTAREA`.
- **Evidence:**
  - The line-number grid handles ArrowUp/Down/PageUp/PageDown/Home/End and suggests arrow navigation. Pressing Left or Right there leaves the message.
  - The handler doesn't check `altKey`, `metaKey` or `ctrlKey`, so Alt+Left (browser Back) also fires it.
  - It doesn't skip `SELECT`, `contenteditable`, buttons or summaries (e.g. the "Cite this message" summary or the copy buttons).
  - Nothing on the page reveals the shortcut.
- **User impact:** A keyboard or screen-reader user exploring lines, or a user pressing Back, is moved to another message. If they had selected lines, the selection is lost. This is an unforgiving, invisible mode (Nielsen #3, #5).
- **Severity:** Medium
- **Recommendation:** Ignore events with any modifier and those from interactive elements (`closest('a,button,select,summary,[contenteditable],.pl-lines')`). Or use a less collision-prone key (`[`/`]` or `j`/`k`) and show it in the Prev/Next tooltips.
- **Confidence:** Medium (from code; Bootstrap's tablist stops its own arrow events, so the tabs themselves are probably safe)
- **Kind:** Defect

### HCI-12: Line links give little feedback, and ranges are impossible on touch screens
- **Location:** Plain Text tab hint, "Select a line number to link to that line; shift-select a second to link to the lines between."; click handler uses `history.replaceState` and announces nothing; `.pl-copy` appears on hover or focus.
- **Evidence:**
  - Clicking a number highlights the line and silently changes the address bar. Nothing is copied, and `#pl-status` is written only when the copy button is used.
  - "Link to that line" suggests something actionable happened. In fact the user must notice the address bar or find the small hover button.
  - A range needs Shift, which phones don't have. The hint still says "shift-select" at 390 px (`hci-msg-L14-390.png`).
  - The Formatted tab comes first, but no message opens on it: 0 of 978 have `markdown_edited`, so every page defaults to the second tab. The pointer to line numbers lives in a tab users never see.
- **User impact:** Citing a line is a key task, and the result of the main action is unclear (Nielsen #1). Mobile users can't cite a passage.
- **Severity:** Medium
- **Recommendation:** After a click, show an inline toast, "Address now links to line 14. Copy link?", and announce it through `#pl-status`. On touch, make a second tap on another number extend the range, or offer "Extend to…" on the copy button. Reword the hint per input type. Put Plain Text first (it is the default and the citable form), or default to Formatted consistently.
- **Confidence:** High
- **Kind:** UX problem

### HCI-13: "Source" suggests origin, but the site means "earliest copy found"
- **Location:** Message page provenance: heading "Source", line "Source: Usenet: alt.games.everquest, posted…"; the definition appears only on listing/source pages ("the earliest known copy of its text") and coverage.
- **Evidence:** `hci-message-tall-1440.png` reads "Source: Usenet: alt.games.everquest". The 2001 year table's Source column lists "Allakhazam", "Baldio" and "neriak.com", fan sites a newcomer would read as the authors.
- **User impact:** The wrong mental model is that the fan site wrote or published the patch. Researchers may cite "Source: Allakhazam" as the publisher, or distrust messages for it. The archive's careful credited-copy model is lost at the point of reading.
- **Severity:** Medium
- **Recommendation:** Label it "Earliest copy found", with an info link, on the message page and in the listing column header ("Earliest copy"). Keep "source" for URLs and the facet if needed, but explain it where it appears.
- **Confidence:** Medium
- **Kind:** UX problem

### HCI-14: Date reliability appears only on the message page, and times are shown two ways without a time zone
- **Location:** Message header vs sidebar, listing tables, search cards.
- **Evidence:** Header "October 28, 1999 7:00am" (from the message's own header line); sidebar "Oct 28, 1999 07:00" (24-hour, looks normalised); no time zone anywhere. On the dev copy, 960 of 978 messages have date basis "unknown". Only the message page says so. Year tables, search cards and the coverage grid show bare dates.
- **User impact:** "What was live on date X" researchers compare dates across lists, and every list presents the dates as equally firm. The two formats suggest the 07:00 is a known timestamp when it is just text quoted from the message.
- **Severity:** Medium
- **Recommendation:** Show the time only as quoted text ("header says 7:00am"), never reformatted. Add a small basis marker in lists (e.g. "posted" or "live" badge, nothing for unknown, plus a legend line "Dates are as given; most aren't known to be posting or go-live dates").
- **Confidence:** Medium
- **Kind:** UX problem

### HCI-15: On a message page, history and context are hard to tell apart, and navigation silently follows the collection
- **Location:** `view_patch_message.html` header `collection-line` (a small dotted-underline tooltip), Prev/Next, the "Index" button, and the sidebar heading.
- **Evidence:** `hci-context-tall-1440.png` vs `hci-message-tall-1440.png`: the only difference is the small line "Context · Developer post" vs "Patch history · Patch" (the definition is in a hover tooltip) and the sidebar title. Previous and Next move within the collection, but the labels don't say so. On a context message, "Index" goes to `/patch/`, which defaults to patch history and doesn't list that message. Patch pages show nothing about context from the same days (plan step 4 not built).
- **User impact:** Users can't easily tell whether they are reading an official change or commentary, and that difference governs how much to trust "as of next patch…" statements. Next skipping intervening patches with no notice breaks the "read in order" mental model.
- **Severity:** Medium
- **Recommendation:** Give context messages a distinct banner ("Context: a developer post, not a patch message. It may describe plans, not changes"). Label navigation "Previous patch history message" / "Next developer post…", or offer both. Have Index return to the matching collection (`?scope=context`).
- **Confidence:** High
- **Kind:** UX problem

### HCI-16: Reporting a correction loses the reader's place and context
- **Location:** `includes/correction_form.html` (anonymous link `?next={{ get_absolute_url }}`), `corrections.py`.
- **Evidence:**
  - Anonymous users see "Spotted a mistake? Log in to suggest a correction." The `next` value drops the `#L14` selection (fragments never reach the server) and has no `#suggest-correction` anchor.
  - After logging in, the user lands at the top of the message. The form is folded in a `<details>` below the provenance block, often thousands of pixels down.
  - The form has no field or prefill for the selected lines or the quoted text, so the reporter has to retype "line 14".
  - Kinds: source, date, topic, text, other.
- **User impact:** Friction at every step of a task done by outsiders who know something the archive doesn't (Nielsen #7). Reports arrive without precise line references, which costs staff time.
- **Severity:** Medium
- **Recommendation:** Point login `next` at `/patch/view/<slug>/correction/`, the dedicated page that already exists, and add the selected range through JS (`?lines=14`). Prefill "Lines 14 (quoted: …)" into Details, or add a "Lines" field. On the message page, have "Suggest a correction" open the details and focus the first field.
- **Confidence:** High
- **Kind:** UX problem

### HCI-17: The "Hide context" toggle gives weak feedback and forgets its state
- **Location:** `listing.html` `#toggle-context`; `listing_style.html`.
- **Evidence:** The button label stays "Hide context" when pressed. Only `aria-pressed` changes, and no CSS styles it. The count line "55 patch history, 5 context" doesn't change. Using "2002 →" reloads with context shown again.
- **User impact:** Sighted users can't tell the toggle's state except by spotting missing rows. A researcher paging through years must re-hide context on every page.
- **Severity:** Low
- **Recommendation:** Swap the label ("Show context (5)"), style `[aria-pressed=true]`, and remember the choice (sessionStorage) across listing pages.
- **Confidence:** High
- **Kind:** UX problem

### HCI-18: Compare is hard to find and hard to scan
- **Location:** `/patch/compare/<a>/<b>/`; the only entry point is "Other versions of this message: … (Compare)" in the provenance block at the bottom of a message.
- **Evidence:** `hci-compare-tall-1440.png` says "13 passages differ". There is no "next difference" control. The columns are independent, so after the left column's removed paragraphs, matching passages drift apart by about 10 lines by the end. The year listing marks versions only with "(2)" (HCI-8), so users don't know a compare exists.
- **User impact:** Finding the differences takes a long visual search, and the feature is largely undiscoverable.
- **Severity:** Low
- **Recommendation:** Add "Next or previous difference" buttons and a "1 of 13" counter. Align passages row by row (or add a spacer for removed blocks). Link "Compare versions" from the message header and from version rows in listings.
- **Confidence:** Medium
- **Kind:** Opportunity

### HCI-19: The index's JSON and CSV buttons download more than the page shows
- **Location:** `index.html` browse header buttons; `views.index` `export_query`.
- **Evidence:** With no filter, the page lists 933 patch-history messages, but the JSON and CSV buttons download the whole archive (both collections). The only clue is the tooltip, "Download full archive as JSON (patch history and context)".
- **User impact:** Users expect a download to match what they see. Unnoticed context rows in a dataset can skew a researcher's counts.
- **Severity:** Low
- **Recommendation:** Label the buttons explicitly ("Whole archive: JSON · CSV"), or make them follow the visible collection, with a separate "full dataset" link.
- **Confidence:** High
- **Kind:** UX problem

### HCI-20: View switchers aren't remembered and mix layout with grouping
- **Location:** `index.html` "Cards / Compact / Expansions" and search "Cards / List" (`setBrowseView`, `setSearchView` using the global `event`).
- **Evidence:** The choice isn't saved in the URL or in storage, and the buttons have no `aria-pressed`. "Expansions" changes the grouping (and hides the year nav without a replacement), while the other two change layout.
- **User impact:** Returning researchers re-select their view every time. Two different axes in one control make the outcome hard to predict.
- **Severity:** Low
- **Recommendation:** Separate "Group by: Year | Expansion" from "Layout: Cards | Compact". Persist both (URL parameter or localStorage) and expose the state with `aria-pressed`.
- **Confidence:** High
- **Kind:** UX problem

### HCI-21: Literal search with no help for spelling variants
- **Location:** `patch/search.py` (boolean full text).
- **Evidence:** `lifetap` → 20, `life tap` → 2, `sow` → 1, `fd` → 0. Era spellings vary ("LifeTap", "Life Tap"; abbreviations are common among players), and the results page offers no "did you mean" or "also try".
- **User impact:** A "when did X change" search misses messages without warning. Recall depends on the user guessing every spelling.
- **Severity:** Low
- **Recommendation:** For zero or few results, suggest the joined or split form ("life tap" ↔ "lifetap") and quoting. A small curated synonym list (fd → feign death, sow → spirit of wolf) offered as a suggestion (not silently applied) fits the verified-only stance.
- **Confidence:** Medium
- **Kind:** Opportunity

---

## Notes on strengths that matter for trade-offs
- The line anchors are real ids in server HTML, so they survive without JS and in archives. Any fix to HCI-12 should keep that.
- The date-basis sentence and "Topics (automatic)" are honest signifiers. HCI-14 asks to extend that honesty to lists, not to remove it from pages.
- The compare page's legend (strike-through plus colour, underline plus colour) doesn't rely on colour alone. Keep it when adding difference navigation.
