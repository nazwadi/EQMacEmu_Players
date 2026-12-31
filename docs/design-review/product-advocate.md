> Appendix to the round 1 report, [docs/design-review/round-1.md](round-1.md). This is the specialist's report as written on December 30, 2026, against commit f47f22d1 on a development copy of the database. It was written before bugs B1–B31 were fixed, so file and line references describe the code as it was then. Screenshots it mentions were working files and are not kept.

# Product / end-user advocate review: EverQuest patch-history archive

Reviewer role: product and end-user advocate. I represent (a) an emulator developer reconstructing how EverQuest behaved
on a given date, and (b) a historian who has to cite what they found. I ran the tasks below on the review server
(http://127.0.0.2:8765) with curl and headless screenshots (files `shots/prd-*.png`), and read the templates and views
to confirm what I saw. Data observations are from the dev copy.

## Summary

The core research object is very good, and better than anything else these users have. Each message page has the
exact text with line numbers and line links, an honest date-basis sentence, the credited source with a link to it,
other copies with differences noted, and free-text provenance notes. The year pages (`/patch/year/1999/`) are the
best research view on the site: one table, oldest first, with type and source. The compare view and the coverage
page are honest about gaps in a way historians will trust.

The problems are in getting to those objects and taking them away:

1. **Search hides its own evidence.** On the default card view the matched words are almost always cut off, so a
   researcher can't tell which hits matter without opening each one (PRD-1).
2. **The landing page faces the wrong way.** `/patch/` is a 2.3 MB wall of 933 cards, newest (2026) first. The
   fixed-address chronological view that suits the audience sits at the very bottom, with counts that disagree with
   the counts at the top (PRD-2).
3. **The export's dates claim more than the sources support.** It stamps every date as UTC, and gives day-only
   messages a midnight time. That breaks the owner's verified-only rule in the very artifact developers will build
   timelines from (PRD-3).
4. **Provenance is careful but arranged for the curator, not the reader.** A 60-word collection definition appears
   twice above the fold. Facts that change what you can conclude sit below 80+ lines of text: "another version of this
   message exists" and "posted vs live unknown for 960 of 978". The citation names the archive but not where the text
   was originally published (PRD-5, PRD-6, PRD-7).

There is no single critical blocker. The three High findings are what most often stop or mislead a researcher today.

## Task walkthroughs (what actually happened)

**T1. "What did Feign Death do in November 1999, and when did it go live?"** Start: home page.
1. Navbar "Patch History" (click 1). This lands on 2026 hotfix cards.
2. Type `feign death` and press Search (click 2). 23 cards, newest first (2020, 2019, 2017...). The 1999 hits are in
   the last row.
3. Of the 23 cards, only one (Nov 16, 1999) shows the highlighted words. The others show the 100 characters *before*
   the match and are clamped to two lines (PRD-1). Two hits only match "Death" ("Till Death Do Us Part", "Falsified
   Death").
4. Open Nov 16, 1999 (click 3). It's a change notice: FD "was recently changed", and a "*FEIGN DEATH UPDATE*" says it
   will change again "on the next patch". The page says "Whether this is the day the message was posted or the day
   the change went live isn't known."
5. Nothing on the page points forward. Back (click 4). Open Dec 1, 1999 (click 5). Its line 9 says "The Feign Death
   changes which were mentioned on November 16th are now live." I only found it because I had read the search list
   (PRD-9).
6. The "<35 always forget" rule promised for "the next patch" needs another search. There is no oldest-first sort to
   walk forward in time (PRD-4).

Result: answerable in about 5-7 clicks plus careful reading. Search snippets and the lack of chronological
order/forward links are where the time goes. Typing `1999-10-28` (the slug format) into search returns 0 results;
`October 28 1999` returns the message.

**T2. "What changed in the October 28, 1999 patch?"**
- Path A: Patch History (1) → "1999 (85)" year button, which jumps to an in-page anchor (2) → scroll past ~70 cards
  (December first, because years list newest first) → card (3). Three clicks and a long scroll.
- Path B (best): there is no link to it above the fold. Either type `/patch/year/1999/`, or scroll to the bottom of
  the 2.3 MB `/patch/` page to "Browse the whole archive" → 1999 (97) → row "October 28, 1999 7:00am". Here the year
  button says 97, not 85 (PRD-2).
- On the message: Plain Text is the default (good). Line links work, and selecting lines also updates the citation
  (good). The *Formatted* tab changes the structure of this message (PRD-8).

**T3. "Is this date when it went live or when it was posted?"** Every message page answers in one sentence directly
under the date. The answer is "isn't known" on 960 of 978 messages (export `date_basis`: unknown 960, posted 12, live
6). The question gets an honest answer, but the site does almost nothing to help the user narrow it down (PRD-9).
Listings, cards and search results never show date basis, even for the 18 messages where it is known.

**T4. Cite it.** "Cite this message" (click 1, a collapsed `<details>` above the text) → Copy (click 2). The output:
`"October 28, 1999  7:00am." EQ Archives. October 28, 1999. Accessed December 30, 2026. https://…/patch/view/1999-10-28-1.`
It has a double space and the date twice. It doesn't mention the Usenet post the text is credited to, or that this is
an EverQuest Team message (PRD-7).

**T5. Export.** "Download these results" CSV/JSON on the search page works and keeps the query (good). The index's
JSON/CSV buttons download both collections even while the page shows "933 patch history messages". Only a `title`
tooltip says so. In the JSON, `patch_date` is `1999-10-28T07:00:00+00:00` and `1999-11-16T00:00:00+00:00` (PRD-3).

**T6. Versions.** In search results, `2001-03-27-1` and `2001-03-27-3` appear side by side with identical snippets and
nothing says they are versions of one message. On the message page, "Other versions of this message ... (Compare)"
appears only in the Source section at the bottom. The compare page itself is excellent (PRD-6).

---

## Findings (ordered by severity)

### PRD-1: Search result cards cut off the matched words, so results can't be triaged
- **Location:** `/patch/?q=…`, card view (the default). `patch/views.py` `excerpt()` (before=100, after=200);
  `patch/templates/patch/index.html` `.patch-preview-text { -webkit-line-clamp: 2 }` (line ~187-191), used by the
  search cards at line ~603.
- **Evidence:** `shots/prd-search-fd-1440.png`: 23 results for `feign death`. Only the Nov 16, 1999 card shows the
  highlighted term, because its match is at character 0. The other 22 show text like "... that occurs during the
  middle phases of the fight are now variable, rather than static. - - Ti…". The excerpt starts 100 characters before
  the first match, and two clamped lines hold about 90 characters, so the highlight is cut off almost every time. The
  hidden List view (`#search-results-list`) has no clamp and shows the match, but Cards is the default. Only the
  first match per message is shown, and for unquoted queries that is often a lone "Death".
- **User impact:** The main research action (search, then decide which hits matter) turns into opening every result.
  For FD that is 23 page loads. For a broad term (`q=the` returns 913 cards on one page) it isn't workable.
- **Severity:** High
- **Recommendation:** For search results, show the match. Either start the excerpt about 40 characters before the
  match and drop the clamp, or make the List view the default for searches. Better still, show each matching line
  with its line number and link each one to `/patch/view/<slug>#L<n>`; the line anchors already exist. That one change
  turns search into a research tool.
- **Confidence:** High
- **Kind:** Defect

### PRD-2: `/patch/` opens on 2026 hotfixes in a 2.3 MB card wall; the research-grade chronological view is buried at the bottom, with counts that disagree
- **Location:** `/patch/` (browse branch of `index()` in `patch/views.py`); "Browse the whole archive" `<nav>` at the end
  of `index.html`.
- **Evidence:** `shots/prd-index-tall-1440.png`. The page is 2,315,775 bytes. It renders all 933 cards, plus compact
  and expansion copies of the list (2,799 `/patch/view/` links). It opens on "2026 / 23 messages": Hotfix Notes,
  December 8, 2026. The top year strip links to in-page anchors and says "1999 (85)" (patch history only). The bottom
  strip links to the fixed pages `/patch/year/1999/` and says "1999 (97)" (both collections). The year table pages,
  oldest first with Type and Source columns (`shots/prd-year1999-tall-1440.png`), are the best view for this
  audience, and the only links to them are at the very end of a 933-card page.
- **User impact:** The audience mostly researches 1999-2004 (TAKP covers classic through Planes of Power). They have
  to scroll or jump past 20+ years of modern hotfixes, and then read a year newest-first, which is backwards for "what
  was live on date X". Two year navigations with different counts make users doubt the numbers, and doubt is costly
  on a site whose value is accuracy. The page weight hurts on mobile and slow links.
- **Severity:** High
- **Recommendation:** Make the landing page a compact year index: years with counts and a few one-line highlights, or
  the `/patch/year/` table. Link each year to `/patch/year/<y>/` and put search above it. Stop rendering every message
  on `/patch/`. Use one year count everywhere, labelled with what it counts (e.g. "85 + 12 context").
- **Confidence:** High
- **Kind:** UX problem

### PRD-3: JSON/CSV export stamps every date as UTC and gives day-only messages a midnight time
- **Location:** `/patch/export/json/`, `/patch/export/csv/`; `patch/views.py` lines ~600 and ~654
  (`pm.patch_date.isoformat()`). Compare the page's own `as_written` filter (`patch/templatetags/patch_dates.py`), which
  deliberately drops the zone.
- **Evidence:** In the export, `1999-10-28-1` has `"patch_date": "1999-10-28T07:00:00+00:00"`; its header is "October
  28th, 7:00am", with no zone. `1999-11-16-1` has `1999-11-16T00:00:00+00:00`; its header is "11-16-99", with no time.
  `2026-12-08-1` has `2026-12-08T00:00:00+00:00`. The coverage page notes that eqtrade times are CST and that Usenet
  shows placeholder times, so the times are not UTC.
- **User impact:** A developer building a timeline will read "07:00 UTC" and "00:00 UTC" as facts, and sort or convert
  zones on them. It can shift events across a day boundary, and it can't be told apart from a real timestamp. It is
  exactly the kind of claim the owner's verified-only rule forbids, and it sits in the most re-used artifact.
- **Severity:** High
- **Recommendation:** Export `date` (YYYY-MM-DD) and `time_as_written` (e.g. "7:00am", or empty) as separate fields,
  with no zone offset. Optionally add a `time_zone` field filled only where a source states it. Document the fields in
  the export.
- **Confidence:** High
- **Kind:** Defect

### PRD-4: No way to read search results in time order; search drops the browse filters and has no paging
- **Location:** `/patch/?q=…` sort `<select>` (only "Newest first" / "Best match"; `index()` reads `sort` as
  relevance or date-desc). Search branch of `index.html`.
- **Evidence:** `q=feign death` lists 2020 → 1999. The 1999 messages, which tell the story in order (Apr 28/29 →
  Nov 16 → Dec 1 → Jan 20, 2000 → Feb 17 → Mar 21), come last and in reverse. The search page shows no Topics or Source
  controls (`grep 'Topics (automatic)'` on the results HTML finds 0), although `?tag=` still filters when typed into
  the URL. `q=the` renders 913 results on one page.
- **User impact:** "When did X change, and in what order" is the main developer question, and the results come back
  in the wrong order for it. To narrow results by topic or source you have to edit the URL. Very long result pages
  make PRD-1 worse.
- **Severity:** Medium
- **Recommendation:** Add "Oldest first", and consider making it the default when a query is present (the year pages
  are already oldest first). Keep the collection, topic and source chips on the results page. Paginate or cap results,
  with a count.
- **Confidence:** High
- **Kind:** UX problem

### PRD-5: The collection definition is repeated until it's noise, the hover text explains the wrong terms, and "Context" doesn't explain itself
- **Location:** `/patch/` (search box help, and again under the Collection chips); `/patch/year/<y>/`;
  `/patch/coverage/`; message header `span.collection-name` tooltip (`title="{{ collection_rule }}"`).
- **Evidence:** `shots/index-1440.png` shows the same 60-word paragraph ("Patch history is patches, hotfixes and change
  notices; context is … A developer post is …") twice in the first screen, about 230 px apart. There are also two
  separate collection controls: a "Collection" dropdown in the search form and "Patch history / Context / Both" chips.
  On a message, the dotted-underlined "Patch history · Patch" shows a tooltip about *change notices* and *developer
  posts*, not about "patch history" or "patch".
- **User impact:** Repeating the definition everywhere shows the labels don't carry their own meaning. "Context" is the
  weak one: a newcomer can't guess it means news, press releases and developer letters. Users learn to skip the grey
  paragraphs, including the ones that matter (PRD-9). The tooltip answers a question the user didn't ask.
- **Severity:** Medium
- **Recommendation:** Rename "Context" to a self-describing label, e.g. "News & developer posts" (press releases fit
  under news). Show the definition once per page, near the one collection control, behind a short "What's included?"
  disclosure. Keep one collection control. Make the message tooltip define the label shown: "Patch history: a patch,
  hotfix or change notice", plus a one-line definition of the type.
- **Confidence:** Medium (the rename is a judgment; the duplication and tooltip mismatch are fact)
- **Kind:** UX problem

### PRD-6: "Another version of this message exists" is hidden at the bottom of the page and absent from listings; "(2)" means two different things
- **Location:** message page Source section ("Other versions of this message: … (Compare)"); search cards; titles like
  "March 27, 2001 2:00 am (2)" and "April 28, 1999 (2)".
- **Evidence:** On `/patch/view/2001-03-27-3` the versions line and the note "Which wording came first isn't known"
  come after the full text. On `2001-03-27-1` the reader would have to scroll past the whole message to learn that a
  differently worded copy exists. In `q=feign death`, both cards appear with identical snippets and nothing marks
  them as versions. "(2)" marks a variant on 2001-03-27-3, but on 1999-04-28-2 it marks a different same-day message
  (the export's `variant_of` is null there).
- **User impact:** A researcher can quote or cite one wording without knowing that another, possibly earlier, wording
  exists. That is a citation-accuracy risk, which is what the provenance work exists to prevent.
- **Severity:** Medium
- **Recommendation:** Show a one-line notice in the header block, next to the date basis: "One other version (Sony
  boards wording). Compare". Mark versions in listings ("version of Mar 27, 2001 2:00 am"). Use a different title
  suffix for variants than for second messages, e.g. "(boards version)" against "(2)", or explain "(2)" where it is
  shown.
- **Confidence:** High
- **Kind:** UX problem

### PRD-7: The citation cites the archive but not the original publication or credited source
- **Location:** `patch/citation.py` `citations()`; "Cite this message" box.
- **Evidence:** Chicago: `"October 28, 1999  7:00am." EQ Archives. October 28, 1999. Accessed …`. The title is the
  date (with a double space carried over from the stored title), so the date appears twice. Nothing in it says that
  the text is the EverQuest Team's, credited to "Usenet: alt.games.everquest, posted October 28, 1999", although the
  page shows exactly that. BibTeX `note` gives "Patch message dated October 28, 1999" and the correction date, but no
  source. Chicago leaves out the "text last corrected" date even though line anchors depend on it (plan item 6).
- **User impact:** Historians normally cite the original and where they consulted it ("originally posted to …;
  accessed via …"). As it stands they have to put that together by hand from the Source section, or they cite a fan
  archive as if it were the publisher. If the text is later corrected, a cited `#L14` can point to a different line,
  and the reader gets no warning.
- **Severity:** Medium
- **Recommendation:** Build the citation from data already on the page: `"<title>." <type> credited to <credited
  source>, <posted date if known>. In <SITE_NAME>, <URL>. Accessed …` (verified-only holds, since all of it is shown).
  Collapse internal whitespace in the title. Add "text last corrected <date>" to Chicago when it exists.
- **Confidence:** High
- **Kind:** UX problem

### PRD-8: The Formatted tab changes the message's structure
- **Location:** message page, Formatted tab (`article.patch-content`, rendered markdown; no `white-space` rule on
  `.patch-content p`, `view_patch_message.html` line ~45).
- **Evidence:** On `1999-10-28-1`, the original lines 24-29 ("Warrior - % increase on critical hits" … "Monk - +8 Fire
  resistance") render as a single `<p>` whose line breaks collapse into one run-on sentence. Line 14 ("- If the
  'Misses' chat filter is set to 'off'…") is a separate item after a blank line in the original. Formatted renders it
  as a third bullet of the clipping-plane rules list, which makes it read as a clipping-plane rule.
- **User impact:** Plain Text is the default here (good), but a reader who prefers Formatted sees a different structure
  from the message, and here a different meaning. On an archive where the original text is never edited, a second
  rendering that changes structure undermines trust.
- **Severity:** Medium
- **Recommendation:** Preserve line breaks in the Formatted view (e.g. `white-space: pre-line` on paragraphs, or a
  markdown hard-break setting). Don't merge list items that a blank line separates. Or label the tab "Formatted
  (approximate; Plain Text is exact)".
- **Confidence:** Medium-High (from rendered HTML and CSS; I didn't screenshot the tab in its clicked state)
- **Kind:** Defect

### PRD-9: The "when did it go live" workflow is manual; messages that resolve each other aren't connected
- **Location:** message page header (date-basis sentence); no forward or back links between messages; coverage "How
  the dates were decided".
- **Evidence:** Date basis is unknown on 960 of 978 messages. The Nov 16, 1999 FD notice promises a change "on the next
  patch". The Dec 1, 1999 message's line 9 says "The Feign Death changes which were mentioned on November 16th are now
  live." Neither page links to the other; I found the link only by reading search results (T1).
- **User impact:** The most valuable answer for an emulator developer ("from which date is behaviour X live?") is often
  in the archive, written in a later message, but the user has to rediscover it each time. The "isn't known" sentence
  on almost every page is honest, but on its own it's a dead end.
- **Severity:** Medium
- **Recommendation:** Bring forward the deferred "quote-backed message-to-message links" (plan step 4). For each link,
  store the quoting words and line range (e.g. Dec 1 L9 → Nov 16) and show "Later mentioned: Dec 1, 1999, line 9:
  '…are now live.'" in the header. This meets verified-only because the quote is the evidence. Also show the date
  basis in listings for the 18 messages where it is known.
- **Confidence:** Medium (value is high; effort and owner priority unknown)
- **Kind:** Opportunity

### PRD-10: Previous / Index / Next don't say where they go, and quietly stay inside one collection
- **Location:** message page top nav (`nav.nav-pills`), sidebar heading "Patch history in 1999" / "Context in 2001".
- **Evidence:** `shots/prd-msg-tall-1440.png`: three equal buttons "Previous", "Index", "Next" with no dates. On
  `1999-10-28-1`, Next goes to `1999-10-29-1`. On the context letter `2001-01-14-1`, Previous and Next skip every patch
  and jump to other context items, months away. "Index" goes to `/patch/` (2026 cards), not back to the 1999 list the
  user came from.
- **User impact:** Paging through a period day by day is the natural way to read history, and here the destination and
  scope are both invisible. "Index" sends the reader to the far end of the archive.
- **Severity:** Medium
- **Recommendation:** Label the links with destinations ("← Oct 21, 1999", "Oct 29, 1999 →"). Make "Index" a link back
  to the year ("1999 timeline", i.e. `/patch/year/1999/#d-…`). On context items, also offer "nearest patch history
  before/after".
- **Confidence:** High
- **Kind:** UX problem

### PRD-11: "Topics (automatic)" take up the main filter row but barely narrow anything; the Source row mixes kinds of filter
- **Location:** `/patch/` filter rows; `/patch/topics/`.
- **Evidence:** Topic counts are Bug Fixes 682, Items 462, Spells 443, Class Changes 418, Zones 392, against 933 patch
  history messages. Topics are keyword matches: "mana" alone means Spells, any class name means Class Changes. The
  topics page says so honestly. The Source row puts "Any / No source yet / Translated" chips next to a "Credited to…"
  dropdown. "Translated" is a property of the text, not a source.
- **User impact:** A developer who clicks "Class Changes" gets 45% of the archive, which is no better than scrolling,
  and the label "Class Changes" promises more than a keyword match delivers. The filter area costs about 200 px of
  prime space on every visit.
- **Severity:** Low
- **Recommendation:** Move topics below search, or drop them in favour of search plus suggested queries. If they stay,
  call them "Keyword topics" and show the count on each chip. Put "Translated" and "No source yet" under a separate
  "Text" or "Provenance" filter.
- **Confidence:** Medium
- **Kind:** UX problem

### PRD-12: Trends plots share of messages by default, so one or two messages look like big spikes
- **Location:** `/patch/trends/?q="feign death"&show=share`.
- **Evidence:** `shots/prd-trends-fd-1440.png`: the tallest peak is 2006 (8.3%), which is 2 messages. 2001 shows 7.3%
  from 4 messages. The table under the chart has the counts, but the chart, and the default, is share.
- **User impact:** A historian skimming the chart will read noise as a trend. The chart adds little over a list of 21
  dated hits.
- **Severity:** Low
- **Recommendation:** Default to "Number of messages" when counts are small (e.g. any year under 5), or label points
  with n. Put a dated list of matching messages under the chart, since that is what this audience wants.
- **Confidence:** Medium
- **Kind:** UX problem

### PRD-13: Cards repeat the date and omit the type
- **Location:** `/patch/` cards and search cards.
- **Evidence:** "October 28, 1999 7:00am" is followed by "October 28, 1999". "Hotfix Notes: December 8, 2026" is
  followed by "December 8, 2026". The type (patch, hotfix, change notice) appears only when the title happens to say
  it. Context items get a label; the three patch-history types don't.
- **User impact:** The second line carries no new information, and the useful distinction, such as whether the Nov 16
  FD card is a change notice or a patch, isn't visible until you open it.
- **Severity:** Low
- **Recommendation:** Replace the repeated date with the type and source (e.g. "Change notice · Usenet"), as the year
  table already does.
- **Confidence:** High
- **Kind:** UX problem

### PRD-14: Terminology drifts between "patch notes", "patch messages", "patch history" and "patch archive"
- **Location:** Search placeholder "Search patch notes…" (index and home); `/patch/year/` heading "Patch messages by
  year" and "Patch messages from 1999" (which include context); RSS title "EverQuest Patch Archive"; navbar "Patch
  History"; message button "Index".
- **Evidence:** All of the above appear on the review server.
- **User impact:** "Patch history" is now a defined collection, so using "patch messages" for a list that includes
  context, or "patch notes" for something that searches only patch history, blurs the definition the site works hard
  to establish.
- **Severity:** Low
- **Recommendation:** Pick "patch history" for the collection, "messages" for items in general, and "archive" for the
  whole. Retitle the year pages "1999: patch history and context".
- **Confidence:** High
- **Kind:** UX problem

### PRD-15: On phones, search results start below the whole form and the definition paragraph
- **Location:** `/patch/?q=…` at 390 px.
- **Evidence:** `shots/search-390.png`: the query, two date pickers, collection, sort, the Search button, then the
  60-word definition. No result is visible on the first screen.
- **User impact:** After every search the user has to scroll to reach the results.
- **Severity:** Low
- **Recommendation:** On results pages, collapse the form to the query box with a "Filters" disclosure, and drop the
  definition paragraph.
- **Confidence:** High
- **Kind:** UX problem

### PRD-16: Slug-shaped lookups fail without help
- **Location:** `/patch/?q=1999-10-28` (0 results); `/patch/view/1999-10-28` (404).
- **Evidence:** Both fail. `q=October 28 1999` and the date range 1999-10-28 to 1999-10-28 both find the message.
- **User impact:** Developers share and paste slugs. The obvious shortcut fails silently.
- **Severity:** Low
- **Recommendation:** Treat a `YYYY-MM-DD` query as a date filter. On a slug 404 that lacks `-N`, list that day's
  messages, or redirect when there is only one.
- **Confidence:** High
- **Kind:** Opportunity

### PRD-17: Pre-release (beta) messages look the same as live patches on the timeline
- **Location:** `/patch/year/1998/`, `/patch/year/1999/` (Jan-Mar rows credited to "EverQuest Phase 4 beta CD,
  eqnews.txt"); each is badged "Patch history · Patch" and "Classic".
- **Evidence:** 69 messages are dated before March 16, 1999 (from the export). They can only be told apart from live
  patches by the source name.
- **User impact:** "What was live on date X" isn't meaningful before launch, and a developer can mistake beta tuning
  for live behaviour. I know the owner rejected a test-server / applies-to field as speculative. This is narrower:
  the launch date is a single documented fact.
- **Severity:** Low
- **Recommendation:** Don't tag messages. Add one sourced divider row on the 1999 timeline and an index note: "EverQuest
  released March 16, 1999; messages above this line are from the beta". Only do it if the owner considers the launch
  date verified.
- **Confidence:** Medium
- **Kind:** Opportunity

### PRD-18: At least one patch-history "Patch" doesn't pass the site's own test
- **Location:** `/patch/view/1999-10-29-1` ("Patch history · Patch").
- **Evidence:** Full text: "Today several people were banned for using 'Hack' programs … you will be banned on the
  first offense." It states no change to the game or client. It isn't in `reverse_scan.txt`.
- **User impact:** Small on its own, but the default "patch history only" view is the reason for the whole split. Each
  non-change message in it weakens the claim that "patch history" means "what changed".
- **Severity:** Low
- **Recommendation:** Add it to the owner's reverse-scan review. The scan's keyword signs missed ban/enforcement
  notices, so consider searching for "banned", "suspended" and "cheat".
- **Confidence:** Medium (the owner's classification call)
- **Kind:** UX problem

---

## What to keep (relevant to the tradeoffs above)
- Plain Text as the default view, with line numbers, `#L5-L9` links, and citations that update to the selected lines.
  This is the best feature for both audiences; build search (PRD-1) and cross-links (PRD-9) on it.
- The year table pages and the "This date in the timeline" link: chronological, type and source visible, crawlable.
  They should be the front door (PRD-2).
- The one-sentence date basis, per-message "Other archives give a different date", and coverage's "How the dates were
  decided": honest and specific. The fix is placement and onward links, not less provenance.
- The compare view (word diff, swap, words-only toggle) is exactly what version questions need.
