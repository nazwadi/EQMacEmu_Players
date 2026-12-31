> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the Product / end-user advocacy report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# Product / end-user advocate review, round 2: EverQuest Patch Archive

Reviewer role: product and end-user advocate, standing in for (a) an emulator developer reconstructing what was live
on a date and (b) a historian citing a message. Review server http://127.0.0.2:8765 (development copy of the
database: every count below is a dev-copy observation). Method: curl, the shared screenshots, my own headless
Firefox runs through the BiDi driver (scratch files and screenshots in
`(review scratch files, not kept)`), and reading the templates and views. I changed
no project file.

## Overall assessment

Round 1's structural verdict, that the front door faced the wrong way, no longer holds. The new `/patch/` front page,
the year pages with month headings, the line-pinned notes, the "earliest known copy" citation and the quote-backed
linked messages all work, and they are the right features for this audience. The October 28, 1999 task went from
"3 clicks and a long scroll on a 2.3 MB page" to 4 short, obvious clicks. The Feign Death task now has a real
forward link from November 16 to December 1, with the quoted words as evidence.

The open problems are smaller now, and most of them fall at two moments:

1. **When a historian copies a citation.** The new line-note caveat is shown beside the citation but isn't copied
   with it, and one of the two caveats loses its subject ("Lacks the line…" without saying which copy) (PRD-1).
2. **When an emulator developer asks "when did X change".** Search still has no oldest-first order (date-range
   searches too). The facts that settle *when* (linked messages, other versions, the reason for a date basis) sit
   after the full text or aren't stated at all (PRD-2, PRD-3, PRD-5).

The home page and navbar search box also disagree with the archive's own search: a date query returns eight wrong
messages there (PRD-4). The owner's width observation is real: the front page is 1000 px wide and the results page
1320 px, with five widths across the patch pages (PRD-11).

No regressions from round 1 found. Several round-1 quick wins that the report approved (oldest-first sort,
"N more in context", labelled Previous/Next, login returning to the correction form) haven't been built; I mark
them "still open" where they still cost these users time.

## Task walkthroughs (what actually happened)

**T1. "What did Feign Death do in November 1999, and when did it go live?"** Start: home page, 1440×900.
1. Navbar "Patch Archive" (click 1). The front page opens with the search form; the year table starts at the bottom
   of the first screen (the 1999 link at y = 864).
2. Type `feign death`, then Search (click 2). 23 patch history results, **newest first**. The 1999 hits are the last
   five cards. Nov 16, 1999 is at y = 1830 of a 2493 px page; at 390 px it is at y = 5763 of 7653 (about seven
   screens down). The Sort menu offers only "Newest first" and "Best match" (PRD-2).
3. Open Nov 16, 1999 (click 3). The header says "Whether this is the day the message was posted or the day the
   change went live isn't known" and "Earliest copy found: eqic.net · 2 other copies · notes · Sources and notes".
   Nothing in the header says a later message settles the date (PRD-3).
4. Scroll past the 24-line text and the sources to "Linked messages" (y = 2014 of 2620): "Referred to by: December 1,
   1999 7:00am, lines 9–10: 'The Feign Death changes which were mentioned on November 16th are now live.'" Click
   "lines 9–10" (click 4). It lands on Dec 1 with those lines selected.

Result: 4 clicks and one long scroll, down from 5–7 clicks plus re-reading the result list in round 1. The linked
message is the biggest gain in this round. I tried a date-range search (`feign death`, 1999-01-01 to 1999-12-31,
Both) as an emulator developer would: 4 results, still newest first.

**T2. "What changed in the October 28, 1999 patch?"**
- Path A (browse): Patch Archive (1) → "1999" in the By year table (2) → "October 1999" in the month row (3)
  → "October 28, 1999 7:00am" (4). The row is on screen right after the jump (y = 339). Clear and fast.
- Path B (search): typing `october 28 1999` on `/patch/` gives exactly 1 result (3 clicks). Typing it into the
  home page or navbar search box gives 8 patch results, **none of them October 28, 1999** (PRD-4).
- Dead ends: `1999-10-28` (the slug's shape) gives "0 patch history messages found" and no hint, and so does the
  guessed address `/patch/view/1999-10-28`, a 404. `/patch/view/1999-10-28/` 301-redirects to that 404 (PRD-6, PRD-7).

**T3. "Is this date when it went live or when it was posted?"** One sentence under the date answers it on every
message. 18 of 978 have a known basis (dev copy: 12 posted, 6 live), and lists now tag them. On 1999-05-19-1 the
reason is given ("The message says the servers update 'tonight at Midnight PDT'"). On 1999-04-29-1 the page says
"Dated the day the message was posted" and gives no reason. On 1999-10-28-1 the page says "isn't known" while its
sources say "Usenet… posted October 28, 1999" (PRD-5).

**T4. Cite lines 13–15 of 1999-10-28-1.** Open `#L13-L15`. Line 13 lands 100 px from the top, highlighted, with a
dagger on line 14. Open "Cite this message" (click 1). The box says "The links go to lines 13–15" and shows two notes
on line 14. Copy (click 2). The clipboard gets only the Chicago text: "…earliest known copy: Usenet:
alt.games.everquest… #L13-L15." The line-14 caveat, that the Usenet post *lacks* that line, isn't in what was copied
(PRD-1).

**T5. Export.** The search page's CSV (1 click) keeps the query and collection. Dates are written as in the source
(`1999-04-29T16:00`, `1999-11-16`), and the file includes `date_basis`, `other_dates`, `collection` and a meaningful
file name (`everquest-patches-feign-death-1999.csv`). The year, topic and source pages have no export. A year's
file means filling both date pickers on the search form (PRD-13).

**T6. Versions.** 2001-03-27-1 and -3 are versions of one message. Each page's header gives copies and notes, but the
"Other versions of this message… (Compare)" line is only at the bottom (PRD-3). The `-3` citation quotes the title
with the site's "(2)" added (PRD-10).

## Findings

### PRD-1. A citation of noted lines doesn't carry the note, and one note loses its subject
- **Finding:** When the selected lines include a pinned note, the citation box shows the note but the Copy buttons
  copy only the Chicago or BibTeX text. That text still says "earliest known copy: Usenet: alt.games.everquest" for a
  selection whose middle line the Usenet post lacks. The box also shows a note about a *copy* without naming the copy.
- **Location:** `/patch/view/1999-10-28-1#L13-L15` → "Cite this message"; `view_patch_message.html` lines 901–927
  (`updateCitations`); `line-notes-data` JSON.
- **Evidence:** The cite box's innerText: "…earliest known copy: Usenet: alt.games.everquest… #L13-L15." then "A note
  on line 14: The line about the 'Misses' chat filter is only in the copy in the EverQuest live patch archive…; the
  Usenet post, eqic.net, … lack it." and "A note on line 14: Lacks the line about the 'Misses' chat filter and runs
  some words together." The second note is eqic.net's copy note (in Sources it reads "eqic.net. Lacks the line…");
  the JSON entry has no source name: `{"first": 14, …, "text": "Lacks the line about…"}`. The code's own comment
  says "so a citation of them carries the caveat", but `p.textContent` goes into a separate `div`, not into
  `#cite-chicago` or `#cite-bibtex`. Screenshot `prd/prd-cite-open-1440.png`.
- **User impact:** A historian who copies the citation for line 14 gets a reference that credits the line to a copy
  that doesn't contain it. This is the exact overclaim the owner's verified-accuracy rule forbids, in the artifact
  that leaves the site. The subjectless note reads as if line 14 "lacks the line", which is nonsense out of context.
- **Severity:** High
- **Recommendation:** When the selection includes noted lines, append the note to the citation's own text (Chicago:
  a trailing sentence such as "Line 14 is not in the Usenet copy; see the note."; BibTeX: in `note`), so Copy takes
  it along. Prefix copy notes with their source name in the cite box ("eqic.net's copy: lacks the line…"). Both are
  site labels; the message text is untouched.
- **Confidence:** High
- **Kind:** Defect

### PRD-2. "When did X change?" still has no time order in search (still open from round 1)
- **Finding:** Search results sort only "Newest first" or "Best match", and a date-range search is also newest
  first. The round-1 quick win "Oldest first in the search sort" (section 7, item 4; T2) isn't built.
- **Location:** `/patch/?q=…`; `views.py` line 243 (`sort = 'relevance' if … else 'date'`); the Sort select in
  `includes/search_form.html`.
- **Evidence:** `feign death` gives 23 results from 2020 down to Apr 28, 1999. The Nov 16, 1999 card is at y = 1830
  of 2493 (1440 px) and y = 5763 of 7653 (390 px). `feign death` from 1999-01-01 to 1999-12-31, Both, gives Dec 1,
  Nov 16, Apr 29, Apr 28: reverse order. `fixed` returns 548 results on one 1.4 MB page with no paging. The fixed
  listing pages are oldest first, so the archive itself says chronological is its natural order.
- **User impact:** The audience's defining question is chronological ("what was live before this?", "what came next
  after Nov 16?"). Today they read results bottom-up, or scroll seven phone screens to reach 1999.
- **Severity:** High
- **Recommendation:** Add "Oldest first" to the Sort select, and make it the default when a date range or a topic
  is set (round 1's T2 split: Best match stays default for words alone). This is a query-string choice on a noindex
  page, so it touches no permanent address.
- **Confidence:** High
- **Kind:** UX problem

### PRD-3. The header summary leaves out the two relations that change what a reader can conclude
- **Finding:** The one-line summary under the date lists the earliest copy, copies and notes. It doesn't mention
  "Linked messages" (a later message settles when this went live) or "Other versions of this message". Both appear
  only after the full text.
- **Location:** `view_patch_message.html`, the `provenance-summary` paragraph (about line 835 in the output) and the
  `message-references` and versions sections at the bottom.
- **Evidence:** 1999-11-16-1: the summary reads "Earliest copy found: eqic.net · 2 other copies · notes · Sources and
  notes". "Linked messages: Referred to by: December 1, 1999… lines 9–10" is at y = 2014 of a 2620 px page (1440 px),
  below 24 text lines and the sources. 2001-03-27-1: the summary says "3 other copies"; "Other versions of this
  message: March 27, 2001 2:00 am (2) (Compare)" is at line 1235 of the HTML, after the text.
- **User impact:** An emulator developer reads "isn't known" at the top and stops, without learning that the archive
  has a quoted statement that the change went live on Dec 1. Someone reading -1 doesn't learn that a differing
  version exists until they've finished it. Round 1 asked for "versions noted at the top" (C9); the summary line now
  makes that a one-item addition.
- **Severity:** Medium
- **Recommendation:** Add items to the existing summary line only when they exist: "· referred to by 1 later
  message" (linking to `#references-heading`), "· refers to 1 message", "· another version (compare)". Each claim is
  already backed by the quote or the compare page, so verified-only holds.
- **Confidence:** High
- **Kind:** UX problem

### PRD-4. The home page and navbar search disagrees with the archive's own search
- **Finding:** The site-wide search (the home page's main box and the navbar magnifier) matches patch messages in
  MariaDB NATURAL LANGUAGE MODE: any word, ranked. `/patch/` requires all words (BOOLEAN). The same query gives
  different, sometimes wrong, results. Its "More Patch History (8+)" button then opens a page with a different set.
- **Location:** `common/api.py` lines 136–149; `static/js/search.js` lines 757–761; home page search box
  ("Search items, spells, NPCs, zones, patch notes…").
- **Evidence:** `/common/api/search/?q=october 28 1999` returns 8 patches: Oct 16, 2002; Oct 16, 2012; Sep 23,
  2015… none is October 28, 1999. `/patch/?q=october+28+1999` returns exactly 1 result, the right one.
  `q=1999-10-28` returns Nov 1, Jul 27, Feb 1… but not 1999-10-28-1. `feign death` returns "Game Update Notes: May 18,
  2016" (matched only on "Death") among its 8.
- **User impact:** Typing a date into the home page's search box is the most natural first step for "what changed on
  October 28, 1999", and it fails. The page promises "patch notes" and then shows eight messages from the wrong
  dates. Round 1 found this disagreement (HCI-1); B1 fixed the crash but not the mismatch.
- **Severity:** Medium
- **Recommendation:** Run the patch part of the site search through the same `parse_query` boolean match as
  `/patch/` (all words, phrases, `-word`), keeping its LIMIT 8 and best-match order. Label the button "All N patch
  history results" with the true count. Out-of-scope apps aren't affected.
- **Confidence:** High
- **Kind:** Defect

### PRD-5. A date basis is asserted without its reason, and "posted" means two things
- **Finding:** Of the 18 messages with a known basis, some show the reason ("The message says the servers update
  'tonight at Midnight PDT'") and some just assert it. Meanwhile "posted" appears both as the date-basis label and
  as a copy's timestamp, so a page can say "isn't known" a few lines above "posted October 28, 1999".
- **Location:** The date-basis sentence (`view_patch_message.html` lines 485–490) and the "Earliest copy found: …,
  posted …" line in Sources and notes.
- **Evidence:** 1999-04-29-1: "Dated the day the message was posted." with no reason on the page; `source_notes` is
  empty in the export. The evidence a reader could assemble is "eqtrade.com, posted April 29, 1999 at 21:53 CST" in
  Sources plus line 5's "at midnight tonight". 1999-04-12-1 and 1999-05-03-1 are the same: their notes are about
  Japanese copies, not the date. 1999-10-28-1: header "isn't known"; Sources: "Usenet: alt.games.everquest, posted
  October 28, 1999." The model field `date_basis` has no evidence attached (`models.py` line 165).
- **User impact:** An emulator developer can't tell why 04-29 is a posting date and 10-28 isn't, though both have a
  same-day copy. That invites the wrong inference ("a same-day copy means posted") on the other 960, or distrust of
  the 18. A historian can't cite the reason.
- **Severity:** Medium
- **Recommendation:** For each known basis, show a one-clause reason with a line link, using the pattern that linked
  messages already use: "Dated the day the message was posted: line 5 says the servers come down 'at midnight
  tonight'." In Sources, word copy timestamps as "the Usenet copy is dated October 28, 1999", keeping "posted" for
  the date-basis label. These are site labels; with 18 messages, it's a small data task (high effort per the
  project's convention, since each reason is a claim).
- **Confidence:** Medium (that the reasons exist is inferred from the text; the owner may have others)
- **Kind:** UX problem

### PRD-6. Search dead ends: no hint when the answer is in context or the query is a date (still open)
- **Finding:** A query with no patch history matches shows "No patches found matching your criteria. No patches
  found.", the same sentence twice, with no hint that context has matches or that a date-shaped query should be typed
  differently.
- **Location:** `patch/index.html` empty state; `/patch/?q=zem`; `/patch/?q=1999-10-28`.
- **Evidence:** `q=zem`: "0 patch history messages found"; `q=zem&scope=all`: 1 found. `q=1999-10-28`: 0, while
  `october 28 1999` finds it. Round 1 quick win 5 ("N more in context: show them") isn't built.
- **User impact:** A researcher concludes "the archive has nothing on ZEM", which is false. The slug format is the
  format they see in every address on the site.
- **Severity:** Medium
- **Recommendation:** On an empty (or any) patch history result, count the context matches and show "1 match in
  context: show it" (a link to the same query with `scope=all`). When the query parses as `YYYY-MM-DD`, offer a link
  to `/patch/year/YYYY/#d-YYYY-MM-DD` above the results. Drop the duplicate sentence.
- **Confidence:** High
- **Kind:** UX problem

### PRD-7. Date-shaped addresses don't resolve, and one redirects to a 404
- **Finding:** `/patch/view/1999-10-28/` 301-redirects to `/patch/view/1999-10-28`, which is a 404.
  `view_with_slash` redirects any slug without checking that the message exists.
- **Location:** `views.py` `view_with_slash`; `urls.py` lines 17–19.
- **Evidence:** `curl`: `/patch/view/1999-10-28/` → 301 → `/patch/view/1999-10-28` → 404 ("No patch message has this
  address").
- **User impact:** The address pattern `/patch/view/<date>-<n>` invites the guess `/patch/view/<date>`. The guess
  fails, and the trailing-slash version wastes a permanent redirect on a dead address, which crawlers and the
  Internet Archive record as a 301 to a 404.
- **Severity:** Low
- **Recommendation:** Have `view_with_slash` 404 when no message (or moved slug) matches. Optionally, send a bare
  date `/patch/view/YYYY-MM-DD` with a temporary (302) redirect to `/patch/year/YYYY/#d-YYYY-MM-DD`. Use 302, not 301,
  because a date's message set can grow. It adds no new canonical address.
- **Confidence:** High
- **Kind:** Defect

### PRD-8. Message navigation doesn't say where it goes (still open)
- **Finding:** "Previous / Index / Next" give no destination. Next silently stays in the message's collection, and
  "Index" goes to the front page rather than to the message's place in its year.
- **Location:** The message page's navigation bar (`m1116.html` lines 775–799).
- **Evidence:** On 1999-11-16-1, Next goes to `/patch/view/1999-12-01-1`, skipping "Nov 23, 1999, Context · News"
  that the 1999 year page lists between them. "Index" is `href="/patch/"`. The header separately offers "All
  messages from 1999 · This date in the timeline", two links to the same year page.
- **User impact:** Walking forward through November 1999, a researcher misses the Nov 23 notice without knowing it
  exists. "Index" drops them out of the year they were reading.
- **Severity:** Low
- **Recommendation:** Label the buttons with dates ("← Nov 15, 1999", "Dec 1, 1999 →"), with "next patch history
  message" in the accessible name. Point "Index" at `/patch/year/1999/#d-1999-11-16` and call it "1999". Merge the two
  header links into one ("November 16 among all 1999 messages"). Round 1 quick wins 3 and 8.
- **Confidence:** High
- **Kind:** UX problem

### PRD-9. Topic and source pages have year headings but no year jump row
- **Finding:** Year pages have a month jump row. Topic and source pages, which run to hundreds of rows, have
  `id="year-YYYY"` headings but no row of links to them.
- **Location:** `/patch/topic/<slug>/`, `/patch/source/<key>/` (`listing.html`).
- **Evidence:** `/patch/topic/spells/`: 443 messages, 472 `<tr>`s, h2 ids `year-1998`, `year-1999`…, and no `#year-`
  link on the page. `/patch/topic/bug-fixes/` is 320 KB with the same gap.
- **User impact:** "When did spells change in 2001?" means scrolling past about 100 rows from 1998–2000.
- **Severity:** Low
- **Recommendation:** Reuse the year page's jump row as a year row ("1998 · 1999 · …") on topic and source pages,
  linking to the existing ids. No new addresses.
- **Confidence:** High
- **Kind:** UX problem

### PRD-10. Citations quote a site label as the message's title
- **Finding:** The Chicago citation puts the site's title in quotation marks, including the "(2)" the site adds to
  tell same-day messages apart. Quotation marks claim the words are the source's.
- **Location:** `patch/citation.py`; `#cite-chicago` on any message.
- **Evidence:** 2001-03-27-3: "“March 27, 2001 2:00 am (2).” Patch message dated March 27, 2001…". The raw header is
  "March 27th, 2:00 am". 12 titles carry "(2)" (dev copy). One, 1999-04-28-2 "April 28, 1999 (2)", has the header
  "April 27, 1999".
- **User impact:** A historian reproduces a title the message never had. This is small, but the citation is the one
  place where wording is copied verbatim.
- **Severity:** Low
- **Recommendation:** Drop the "(n)" from the quoted title in citations (the URL already identifies the message).
  Optionally quote the header as written ("March 27th, 2:00 am") and give the archive's date separately, as the
  citation already does.
- **Confidence:** Medium
- **Kind:** UX problem

### PRD-11. The page width changes after a search (owner's observation confirmed), and there are five widths
- **Finding:** Confirmed. `/patch/` renders in a 1000 px container, and the same form on the results page in
  1320 px. Across the patch pages there are five widths.
- **Location:** `front.html` (`container listing-page front-page`) versus `index.html` (`container`).
- **Evidence:** Measured at 1440 px (first content box, left/width): `/patch/` 220/1000; `/patch/?q=…`, `?q=zem`,
  `?source=none` 60/1320; year, topic and source pages 220/1000; `/patch/topics/` 270/900; coverage and trends
  170/1100; message and compare 30/1380. Screenshots `front-1440.png` and `search-1440.png`: the Search button
  moves from x≈887–1190 to x≈941–1350, From Date from x≈250 to x≈90.
- **User impact:** On the first search every control jumps sideways, just when the user looks for the result count.
  It's minor for research, but it makes the front page and its results look like two different tools. Results at
  1320 px get four card columns, which suits cards less than the 1000 px tables suit lists.
- **Severity:** Low
- **Recommendation:** Give the results page the front page's 1000 px shell (`listing-page`), so search lives at one
  width. Leave message and compare wide; they need it for the text and the side-by-side columns. Bring topics,
  coverage and trends to the same width unless the coverage grid needs 1100. The visual and frontend reviewers own
  the details.
- **Confidence:** High
- **Kind:** UX problem

### PRD-12. The day in the message date line is zero-padded
- **Finding:** The message header's date line uses `F d`, giving "November 03, 1999" and "December 01, 1999". Lists,
  sidebars and citations use "Nov 3, 1999" or "December 1, 1999".
- **Location:** `view_patch_message.html` line 474 (`date:"F d, Y"`).
- **Evidence:** 1999-11-03-1: "November 03, 1999 · header says 7:00am"; 1999-12-01-1: "December 01, 1999 · header
  says 7:00am". The same page's sidebar shows "Nov 3, 1999".
- **User impact:** The date line is the archive's statement of the date, and on the same page it reads differently
  from the citation. A historian copying it gets a form no style guide uses.
- **Severity:** Low
- **Recommendation:** `date:"F j, Y"`.
- **Confidence:** High
- **Kind:** Defect

### PRD-13. No export on the year, topic and source pages (still open)
- **Finding:** The fixed listing pages, where researchers actually assemble lists, have no CSV or JSON link. Only
  search results and "Download everything" do.
- **Location:** `listing.html`; `/patch/year/1999/` offers only the feed links.
- **Evidence:** `grep export` on the year, topic and source pages finds nothing. The exporter already accepts
  `start_date`, `end_date`, `tag`, `source` and `collection` (`views.py` `exported_messages`).
- **User impact:** An emulator developer who wants "everything from 1999" as data has to fill both date pickers on
  the search form, pick "Both", search, then download. That's five interactions for something the year page shows in
  full.
- **Severity:** Low
- **Recommendation:** Add "Download this list: CSV · JSON" to each listing page, linking to the existing export with
  that page's filter (for example `/patch/export/csv/?start_date=1999-01-01&end_date=1999-12-31`).
- **Confidence:** High
- **Kind:** Opportunity

### PRD-14. The sidebar's machine-readable dates invent a midnight
- **Finding:** The message page's year sidebar writes `datetime` with Django's `c` format. Day-only messages get
  `T00:00:00`, the claim round 1's B3 removed from exports.
- **Location:** `view_patch_message.html` line 806 (`date:'c'`).
- **Evidence:** On 1999-11-16-1: `<time datetime="1999-11-16T00:00:00"` in the sidebar, next to `<time
  datetime="1999-11-16">` in the header. 41 of the page's 85 `datetime`s end in `T00:00:00`. The year pages
  correctly write `datetime="1999-01-05"`.
- **User impact:** Crawlers, the Internet Archive's indexers and anyone scraping `datetime` read a time the source
  doesn't give. It's invisible to readers, but it breaks the verified-only rule in markup.
- **Severity:** Low
- **Recommendation:** Use `Y-m-d`, plus `TH:i` only when the header gives a time, as the exports and year pages do.
- **Confidence:** High
- **Kind:** Defect

### PRD-15. On phones, the year index and results start well below the form (still open)
- **Finding:** The full search form (six fields, help text, the 60-word collection rule) stacks above everything on
  phones.
- **Location:** `/patch/` and `/patch/?q=…` at 390 px.
- **Evidence:** 390×844: "By year" begins at y = 1218 on the front page; the first result card at y = 1573 on
  `?q=feign+death`. Screenshot `front-390.png` shows only the form in the first screen.
- **User impact:** On a phone the front page's best route (the years) is a screen and a half away. After every search
  the results are almost two screens away.
- **Severity:** Low
- **Recommendation:** Below 576 px, fold the date, topic, source, collection and sort fields into a "More options"
  `<details>` (open when any is set). Show the collection rule once, by the Collection field, inside it.
- **Confidence:** High
- **Kind:** UX problem

### PRD-16. Two different counts per source on the front page, unlabelled
- **Finding:** The Source select counts patch history only, while "By source", a few rows below, counts both
  collections. Neither says so. A source with only context messages is missing from the select.
- **Location:** `/patch/` (`credited_source_counts(collection)` in `views.py` around line 270, versus
  `listed_sources()`).
- **Evidence:** Select: "Credited to Allakhazam (213)", "eqic.net (26)", "Baldio (56)". By source: "Allakhazam (219)",
  "eqic.net (43)", "Baldio (67)". "Sony EverQuest website (1)" is in By source but not in the select.
- **User impact:** Round 1's B13 fixed exactly this kind of unlabelled mismatch for years. Here it comes back for
  sources, and a reader can't tell which number to trust.
- **Severity:** Low
- **Recommendation:** Either drop the counts from the select (it's a filter, not a statistic), or label them
  ("213 patch history"). List every source, so choosing Collection "Context" or "Both" can reach context-only sources.
- **Confidence:** High
- **Kind:** UX problem

### PRD-17. Terminology leftovers after the "Earliest copy found" rename
- **Finding:** A few labels still describe sources as origins, or explain the wrong type.
- **Location:** Unsourced message header; compare page; collection tooltip.
- **Evidence:** (a) 2013-12-11-1: "No source yet: where this text was first published hasn't been identified".
  Elsewhere the site carefully says a credited source is the earliest copy *found*, not the first publication.
  (b) Compare: "Source: Baldio" where every other page says "Earliest copy found". (c) On a "Patch history · Patch"
  message (1999-12-01-1) the dotted-underline tooltip explains change notices and developer posts, not patches
  (round 1 PRD-5 residual).
- **User impact:** (a) implies that sourced messages show where their text was first published, the overclaim the
  rename removed. (b) and (c) are small inconsistencies that make users ask whether the terms mean different things.
- **Severity:** Low
- **Recommendation:** (a) "No source yet: no copy of this text has been found outside the site's own records"
  (or the owner's wording). (b) "Earliest copy found:". (c) Make the tooltip define the shown type ("A patch is…",
  "A change notice is…"), or give the short collection rule only.
- **Confidence:** Medium
- **Kind:** UX problem

### PRD-18. Source pages don't say what the source is
- **Finding:** `/patch/source/<key>/` lists messages but has no description, no link to the archived source, and no
  link to the source index. The coverage page already has a "What it is" sentence for each source.
- **Location:** `/patch/source/eqic-net/`; breadcrumb "← Patch Archive · All years".
- **Evidence:** The source page has 0 `web.archive.org` links and no description. Its breadcrumb offers "All years"
  but no "All sources" (`/patch/source/` 302s to `/patch/coverage/#sources`). Coverage says "eqic.net: The patch
  archive of the EverQuest Information Compendium, as the Internet Archive saved it on February 10, 2001." Every row's
  "Earliest copy found" column repeats "eqic.net".
- **User impact:** A historian arriving from a message's "All messages credited to eqic.net" link has to go to
  coverage to learn what eqic.net is and when it was saved, which is the fact they need to judge it. Round 1 C11.
- **Severity:** Low
- **Recommendation:** Show the coverage page's "What it is" sentence (and its link) under the title. Make the
  breadcrumb "← Patch Archive · All sources". Hide the redundant column on source pages.
- **Confidence:** High
- **Kind:** Opportunity

### PRD-19. Evidence on the deferred Formatted tab
- **Finding:** For this audience the Formatted tab carries none of the research features. It comes first in tab
  order, although Plain Text is the tab that opens.
- **Location:** The message page's tabs.
- **Evidence:** 1999-10-28-1: the line daggers, line numbers, line links and the cite box's line selection exist only
  in Plain Text; the Formatted pane says "Line numbers, and links to a single line, are in the Plain Text tab."
  Screenshots `message-1440.png` and `lines-1440.png`: "Formatted" sits left of the selected "Plain Text". 0 of 978
  messages have edited formatting (round 1).
- **User impact:** It's low, but it's one more choice before the text, and a reader who switches to Formatted loses
  the note markers that tell them a line is disputed.
- **Severity:** Low
- **Recommendation:** Owner's call (deferred). If kept, put it second ("Plain Text · Formatted") and show the
  daggers there too, or say "notes on lines are marked in Plain Text". Retiring it costs these users nothing I could
  find.
- **Confidence:** Medium
- **Kind:** Opportunity

### PRD-20. Logging in to report a correction loses the reader's place (still open)
- **Finding:** "Log in to suggest a correction" sends `next` to the message page. The reader lands at the top with
  the form folded at the bottom, and the selected lines are dropped. A standalone form page already exists.
- **Location:** `includes/correction_form.html` line 54; `corrections.py` (`/patch/view/<slug>/correction/` serves
  the form on GET).
- **Evidence:** `href="/accounts/login/?next=/patch/view/1999-11-16-1"`. The form has no field for lines.
- **User impact:** A historian who spotted a wrong line 14 has to find the line and the form again after logging in.
- **Severity:** Low
- **Recommendation:** Set `next` to `/patch/view/<slug>/correction/` (plus `?lines=13-15` when lines are selected),
  and prefill "Lines 13–15:" in the details box. Round 1 quick win 12.
- **Confidence:** High
- **Kind:** UX problem

## Works well; leave as is

- **The front page** (`/patch/`): a short page with the year table starting in the first screen at 1440 px, both
  collections counted and labelled, and the latest 20 last. This is what round 1 asked for.
- **Year pages:** month headings, the month jump row (the October 28 row lands on screen), `#d-` date anchors, the
  context kept beside patch history and marked, and "Hide context". The 1999 release line quotes its evidence
  ("On March 16, 2007, EverQuest will celebrate its 8th Anniversary", 2007-03-14) and claims nothing more.
- **`?tag=` / `?source=` 301s** to the topic and source pages: one address per list.
- **Line links:** `#L13-L15` opens Plain Text, highlights the range and scrolls line 13 to 100 px from the top; the
  dagger marks the noted line.
- **The date line** "header says 7:00am" (apart from PRD-12's zero padding) and the date-basis sentence. "Other
  archives give a different date" with reasons (1999-05-19-1, 2003-06-11-1) is excellent evidence for emulator work.
- **Linked messages:** quote plus line link in both directions. This is the single biggest research gain of the
  round.
- **Citation wording:** "earliest known copy: <source>" and "the day it was posted / the day the change went live";
  this meets round 1's T5 without overclaiming. The access-date reminder too.
- **Exports:** dates as written (`1999-04-29T16:00`, `1999-11-16`), `date_basis`, `other_dates`, `collection`, and
  descriptive file names.
- **Coverage:** month cells link to the year pages' months; the per-source "What it is" text and the Allakhazam
  caveat are honest in a way historians trust.
- **Trends:** the chart's note now says the share is of the archive's own messages, with the table beside it; I
  wouldn't change the default again.
- **Compare:** clear legend, "Words only" default, swap link.
- **Topic slugs** (`bug-fixes`, `new-content`, …): settled, with old addresses redirected.
