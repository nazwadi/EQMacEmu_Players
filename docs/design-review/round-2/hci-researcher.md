> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the HCI / usability research report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# HCI / usability research: design review round 2, EverQuest Patch Archive

**Reviewer:** HCI / usability researcher (prefix HCI-)
**Method:** I walked the seven key tasks twice, once as a first-time visitor and once as a returning researcher who
knows the addresses. I used the review server at http://127.0.0.2:8765, headless Firefox through WebDriver BiDi (a
private copy of the driver on its own port) at 1440×900, 1024×900 and 390×844, curl, and a read of the templates,
views and inline JavaScript. All counts come from the **development copy** of the database (978 messages: 932 patch
history, 46 context) and haven't been checked against production. My screenshots are in
`(review scratch files, not kept)`.

## Overall assessment

Round 2 fixed the structural problems I reported in round 1. The front door now faces the right way. "What changed
in month X" is two clicks plus a month jump (front page → year → month), and every list has one fixed address.
Provenance is now in the reading path: the summary line, "earliest known copy" in citations, notes pinned to lines,
and linked messages. For this audience it is now a good research tool, and most of it should be left alone.

What remains falls into three groups:

1. **One accuracy problem in the citation path (HCI-1, HCI-3).** The line-note feature shows its caveat in the
   citation box, but that caveat never reaches the text a researcher copies. A citation of 1999-10-28-1 lines 13–15
   names Usenet as the "earliest known copy" for a line that the page's own note says Usenet lacks. This is the one
   finding that touches the owner's verified-accuracy rule.
2. **Inconsistency between the parts that were rebuilt and the parts that weren't (HCI-2, HCI-5, HCI-7, HCI-10).**
   The owner's width observation is **confirmed**. The front page is 1000 px wide and the results page 1320 px at
   1440, so the same search form jumps 160 px left and grows 320 px when you press Search. In all, the patch pages
   use five content widths. In the same way, the fixed lists show both collections, oldest first, while search shows
   patch history only, newest first, and the message page's Previous/Next follow only one collection.
3. **Round 1 items still open that matter for the date task:** versions aren't signalled at the top (HCI-6), linked
   evidence sits at the bottom (HCI-8), and search has dead ends (HCI-5).

No regressions of fixed round 1 bugs were found. Three findings are new defects in the features built since then
(HCI-2's width split, which came with the front page; HCI-3; HCI-14).

---

## Findings

### HCI-1. A copied citation of noted lines names a source that the page says lacks those lines

- **Finding:** When the selected lines include a pinned note, the citation box shows the note, but the Chicago and
  BibTeX texts the copy buttons put on the clipboard don't change apart from the `#L` fragment. They still say
  "earliest known copy: <credited source>", even when the note says that source doesn't have the line.
- **Location:** `view_patch_message.html` lines 907–927 (`updateCitations`: the note goes into a separate
  `.cite-line-notes` div), and 837–849 (the copy button copies only `#cite-chicago` / `#cite-bibtex`).
- **Evidence:** I opened `/patch/view/1999-10-28-1#L13-L15` and then "Cite this message"
  (`shots/hci-lines-cite-1440.png`). The copied Chicago text is: "“October 28, 1999 7:00am.” Patch message dated
  October 28, 1999; earliest known copy: Usenet: alt.games.everquest. EQ Archives. Accessed December 31, 2026.
  https://…/patch/view/1999-10-28-1#L13-L15." Under it, the box shows the message's note: "A note on line 14: The
  line about the "Misses" chat filter is only in the copy in the EverQuest live patch archive (patches-1999.txt),
  from a source not yet known; **the Usenet post**, eqic.net, the Project 1999 wiki and Dolalin's eq-archives **lack
  it**." The note is visible but not copied. Line notes exist on 20 messages (28 notes, dev copy).
- **User impact:** A historian who cites the line about the chat filter carries away a citation that, read
  normally, attributes the line to the Usenet post. The page has already verified the opposite, and the
  verified-accuracy rule exists to prevent exactly this overclaim. The caveat that the feature was built to deliver
  stops at the clipboard.
- **Severity:** High
- **Recommendation:** When the selection includes a pinned note, put the caveat into the copied text itself. For
  example, append "Line 14: see the archive's note on that line" to the Chicago text and to the BibTeX `note`, or
  append the note text verbatim. That claims nothing beyond the shown note. When nothing noted is selected, the
  citation stays as it is now.
- **Confidence:** High
- **Kind:** Defect

### HCI-2. The page changes width after a search, and the patch pages use five widths (owner's observation confirmed)

- **Finding:** The front page and the results page share the same search form (`includes/search_form.html`), but
  they sit in containers of different widths. Across the archive, I measured five content widths.
- **Location:** `front.html` line 10 (`container py-4 listing-page front-page`, capped at 1000 px by
  `listing_style.html` line 2), `index.html` line 14 (plain `container py-4`, Bootstrap's 1320 px), `topics.html`
  (900), `coverage.html` and `trends.html` (1100), `compare.html` (1400), and the message page (`container-fluid`,
  1380 at this viewport).
- **Evidence:** Measured with BiDi at 1440×900 (container width / card left edge):

  | Page | Width | Card left |
  |---|---|---|
  | `/patch/` (front) | 1000 | 232 |
  | `/patch/?q=…`, `?source=none`, `?scope=all` (results) | 1320 | 72 |
  | `/patch/year/`, `/patch/year/1999/`, `/patch/topic/spells/`, `/patch/source/eqic-net/` | 1000 | 232 |
  | `/patch/topics/` | 900 | 282 |
  | `/patch/coverage/`, `/patch/trends/` | 1100 | 182 |
  | `/patch/compare/…` | 1380 | 42 |
  | `/patch/view/…` | 1380 (card 896 + sidebar) | 100 |

  Compare `front-1440.png` with `search-1440.png`. The search box, the four selects and the Search button move 160
  px left and widen by 320 px. The help text unwraps from two lines to one, so every field below it also moves up
  22 px. "Clear search" reverses the jump. At 1024 px all of these pages are within 4 px of each other, so this is a
  wide-screen problem only.
- **User impact:** The control the user just used moves out from under the pointer and the eye at the moment they
  look for feedback. Refining a search means finding the fields again. Moving between the front page, a result and
  the year pages produces a series of different page frames, which weakens the sense of being in one archive. This
  is spatial consistency, not decoration: the form is identical, so it should stay put.
- **Severity:** Medium
- **Recommendation:** Give `index.html` the front page's container (`listing-page`, 1000 px), so the form doesn't
  move. Bring topics (900) and coverage and trends (1100) to the same 1000 px unless a grid needs the width; the
  coverage grid fits in 976 px. Keep the wider frame only where two columns need it: compare's side-by-side texts
  and the message page's sidebar. One width token in `static/css/patch.css` would stop this from coming back.
- **Confidence:** High
- **Kind:** Defect (new since round 1; it came with the front page)

### HCI-3. Notes in the citation box lose their subject, and the same note can repeat

- **Finding:** The citation box writes every pinned note as "A note on <lines>: <note text>". A note that belongs to
  one copy (a `PatchSource.note`) loses the name of the copy it describes. Where several copies share the same note
  text, the box lists it several times with nothing to tell the copies apart.
- **Location:** `views.py` lines 454–455 (`line_notes_data` sends `first`, `last`, `lines` and `text`, but not the
  source's name); `view_patch_message.html` line 924.
- **Evidence:**
  - 1999-10-28-1, lines 13–15: the second note reads "A note on line 14: Lacks the line about the "Misses" chat
    filter and runs some words together." It doesn't say who lacks it; on the page, the note sits after "eqic.net".
  - 1999-04-28-2: `line-notes-data` holds three identical entries for lines 9–33 ("Has only the part from "Here's
    a summary" to "help correct it.""), one per copy. Selecting those lines shows the sentence three times, with no
    subject.
  - Of the 28 notes, about 9 are copy notes (dev copy).
- **User impact:** The caveat is unreadable at the point of citing. "Lacks the line" without a subject reads as if
  the message, or the credited source, lacks it, which contradicts the text on screen. The reader has to go down to
  Sources and notes to decode it.
- **Severity:** Medium
- **Recommendation:** Pass the source's name with each copy note and render "A note on line 14 (eqic.net's copy):
  …". Merge identical texts into one line: "A note on lines 9–33 (copies at X, Y and Z): …".
- **Confidence:** High
- **Kind:** Defect

### HCI-4. Selecting lines gives no route to citing them, and on phones the range instruction can't be followed

- **Finding:** The citation box is a closed `<details>` in the header, above the tabs. Selecting lines in the
  plain text updates it silently and gives no sign of where it is. The hint says "shift-select a second to link to
  the lines between", and there is no Shift key on touch screens.
- **Location:** `view_patch_message.html` lines 544–562 (cite box in `<header>`), 607–608 (hint), 962–973 (a range
  needs `e.shiftKey`).
- **Evidence:**
  - Opened at `#L13-L15` (1440): the page scrolls to the lines, and the cite box ends 496 px above the top of the
    viewport (`hci-lines-initial-1440.png`).
  - At 390×844: the cite box is at y=588, line 13 at y=1,933, and the note that line 14's dagger points to at
    y≈5,594. Selecting a line and finding its citation means scrolling 1,300 px up, and reading its note means
    scrolling 3,600 px down.
  - `pl-status` (the live region) is never written on selection; only the copy button writes to it.
  - Round 1 C16 is partly addressed: the highlight and copy-link button are good.
- **User impact:**
  - "Read a message and cite one line" is the historian's main task. After selecting, the user has to know, unprompted, that a collapsed control far above now holds a line-specific citation.
  - On a phone, citing a range means editing the URL by hand.
- **Severity:** Medium
- **Recommendation:**
  - When a selection is made, add a small "Cite lines 13–15" link beside the copy-link button on the selected line. It opens the cite box and scrolls to it. This needs no new state, since `updateCitations()` already runs.
  - For touch, let a second tap on another number while a line is selected extend the range, or add an "extend to here" control on the copy button. Change the hint to describe whichever is chosen.
- **Confidence:** High
- **Kind:** UX problem (round 1 C16, open in part)

### HCI-5. Search works differently from the lists and dead-ends when the answer is in context

- **Finding:**
  - Search defaults to patch history only and newest first, and it has no oldest-first option. The fixed lists, by contrast, show both collections, oldest first.
  - When the default collection has no match, the page says "No patches found matching your criteria" with no hint that the other collection has results.
  - Queries shaped like dates or slugs ("1999-10-28") return nothing, with no help.
- **Location:** `search_form.html` lines 74–79 (Sort: "Newest first" and "Best match" only); `views.py` line 94
  (`DEFAULT_SCOPE = 'history'`); `index.html` lines 87–91 (empty state).
- **Evidence:**
  - `?q=zem`: "0 patch history messages found". `?q=zem&scope=context`: 1.
  - `?q=feign+death`: 23 results; the first card is April 15, 2020 and the 1999 messages are at the end (`search-1440.png`).
  - `?q=1999-10-28` and `?q=Oct+28+1999`: 0, although `/patch/view/1999-10-28-1` exists.
  - Every fixed list says "oldest first" in its count line.
  - Round 1 HCI-4, HCI-9 and PRD-16 (C6) are still open.
- **User impact:**
  - "When did Feign Death change?" asks for chronological order. The user has to read 23 cards from the bottom up.
  - A user who has learned from the year pages that lists show context, marked, will read "0 found" as "not in the archive".
  - A returning researcher who types a slug-shaped date gets nothing.
- **Severity:** Medium
- **Recommendation:**
  - Add "Oldest first" to Sort.
  - On a zero (or partial) result, add one line: "N more in context: show them", linking to the same search with `scope=all`.
  - Recognise a `YYYY-MM-DD` query and offer that date's messages, using the year page's `#d-` anchor or a link to the slug.
  - Leave the default collection as it is: the round 1 decision stands, and the hint removes the dead end.
- **Confidence:** High
- **Kind:** UX problem (round 1 C6, open)

### HCI-6. A superseded first version gives no sign at the top that a fuller replacement exists

- **Finding:** "Other versions of this message" appears only in Sources and notes, below the full text. It is
  missing from the header's summary line and from list rows.
- **Location:** `view_patch_message.html` lines 647–653 (versions), 508–520 (summary line, which doesn't mention
  versions); `includes/listing_table.html` (no versions mark).
- **Evidence:**
  - On `/patch/view/2000-08-16-1` the header shows the date, the date basis, "Other archives give a different date", and "Earliest copy found: Baldio · 4 other copies · notes · Sources and notes". There's nothing about the second version.
  - The second version, 2000-08-16-2, begins "This patch message is a replacement for the one posted earlier". Compare says "4 words only in the first version, 652 only in the second" (`compare-1440.png`).
  - On the 2000 year page the two rows look unrelated.
  - There are 6 version pairs (dev copy). Round 1 PRD-6 (C9) is still open.
- **User impact:** An emulator developer who reads 2000-08-16-1 to learn what changed that day misses most of the
  changes unless they scroll past the whole text to the provenance block. This is the "what was live on date X"
  task.
- **Severity:** Medium
- **Recommendation:** Add "· another version (compare)" to the summary line, linking to `#provenance-heading` or
  straight to the compare page. Put a small "version 1 of 2" style mark beside the title in list rows. This is a
  site label from existing `variant_of` data; nothing in the message changes.
- **Confidence:** High
- **Kind:** UX problem (round 1 C9, open)

### HCI-7. The message page's navigation follows a different model from the lists the reader came from

- **Finding:** The year, topic and source pages list both collections together. On a message page, though:
  - Previous and Next stay inside the message's own collection, and their labels don't say where they go.
  - "Index" goes to the front page.
  - The sidebar lists only one collection ("Patch history in 1999" or "Context in 2000").
- **Location:** `views.py` lines 353–362 (`same_collection`); `view_patch_message.html` lines 432–458 (labels,
  "Index" → `patch:index`) and 783.
- **Evidence:**
  - The 1999 year page lists 97 messages: 84 patch history and 13 context.
  - Opening a patch from it and pressing Next skips any context row in between.
  - Opening the May 31, 2000 press release shows "Context in 2000" with only February, March, April, May and August, and Next goes to the next context message months away (`context-1440.png`).
  - "Index" lands on `/patch/`, not on the year page where the reader was.
  - Round 1 PRD-10, HCI-15 and quick win 3 are still open.
- **User impact:** Reading a month in order, the natural flow from the year page, silently drops messages, and the
  way back loses the reader's place. When the order in one place disagrees with the order in another, researchers
  stop trusting either.
- **Severity:** Medium
- **Recommendation:**
  - Label the destinations: "← Oct 21, 1999" and "Nov 1, 1999 →".
  - Point "Index" at the year page's `#d-` anchor; the page already builds this as `timeline_url`.
  - Either make Previous and Next follow the year page's combined order, or keep them collection-bound and say so ("Next patch history message →"). The labelled version is the smaller change.
- **Confidence:** High
- **Kind:** UX problem (round 1 C9, open)

### HCI-8. The evidence that settles a date sits at the bottom, while the date line says "isn't known"

- **Finding:** "Linked messages" is the quote-backed evidence that one message refers to another. It comes after
  the full text and Sources and notes. The header's date and provenance lines don't mention it.
- **Location:** `view_patch_message.html` lines 665–689 (section after provenance), 484–493 (date-basis sentence),
  508–520 (summary line).
- **Evidence:**
  - `/patch/view/1999-11-16-1`: the header says "Whether this is the day the message was posted or the day the change went live isn't known."
  - Further down the page (after line 1,000 of the rendered text), "Referred to by: December 1, 1999 7:00am, lines 9–10: "The Feign Death changes which were mentioned on November 16th are now live.""
  - There is one reference pair today (dev copy).
- **User impact:** This message is the canonical "what was live on November 20, 1999?" case. The one piece of
  evidence that answers it is out of view, and a reader who stops at the header concludes the question is open.
- **Severity:** Medium (low frequency now, but this is the feature's whole purpose, and the pattern will repeat as
  links are added)
- **Recommendation:** Add "· referred to by 1 later message" (or "· refers to 1 message") to the summary line,
  linking to `#references-heading`. This only points at the quoted evidence and claims nothing about the date
  itself, so it stays within the verified-accuracy rule.
- **Confidence:** Medium
- **Kind:** Opportunity

### HCI-9. Source pages don't say what the source is, although the description exists

- **Finding:** `/patch/source/<key>/` gives counts, the collection rule and the list. It doesn't describe the
  source or link to its home page, although `SourceProfile.description` and `home_url` exist and are shown in the
  coverage page's table. Every row's "Earliest copy found" cell repeats the page's own source.
- **Location:** `listing.html` lines 19–23 (source pages get only "see about sources"); `models.py` lines 366–377
  (`SourceProfile`).
- **Evidence:** `source-1440.png`: "Patch messages credited to eqic.net", then "26 patch history, 17 context …
  see about sources". Every row reads "eqic.net" in the last column. A reader who follows "All messages credited to
  Usenet: alt.games.everquest" from a message page learns nothing there about what that source is.
- **User impact:** "Where did this text come from?" stops at a name. Historians judging a source's reliability
  have to go to coverage and find the row.
- **Severity:** Medium
- **Recommendation:** Show the profile's description and home link under the h1 on source pages. On source pages,
  drop the last column, or replace it with the copy's "posted" value.
- **Confidence:** High
- **Kind:** UX problem (round 1 C11, open)

### HCI-10. The search form ignores choices it shows, and one choice opens the 2 MB card wall

- **Finding:** Choosing a Topic or a Source alone 301-redirects to the fixed page. Collection and Sort are dropped
  silently, and the destination shows both collections, oldest first. Choosing Collection "Both" with nothing else
  renders every message as cards.
- **Location:** `views.py` lines 263–269 (redirect when `browsing`); `views.py` line 93 (`('all', 'Both')`);
  `index.html` (no paging).
- **Evidence:**
  - `/patch/?tag=spells&scope=history&sort=date` (what the form submits with Topic = Spells and the defaults) gives 301 → `/patch/topic/spells/`, "440 patch history, 3 context, oldest first".
  - `/patch/?scope=all` gives 200: 2,194,315 bytes, 978 cards, newest first, in 0.40 s.
  - `?q=fixed&scope=all` is 1.43 MB with 551 results on one page.
- **User impact:**
  - The form said "Patch history, Newest first" and the result shows something else, with no explanation. The redirect itself is right; the surprise is that the form offered choices it doesn't honour.
  - "Both" with no words brings back the round 1 card wall (C1), with the same weight and scrolling.
- **Severity:** Medium
- **Recommendation:**
  - Topic or Source alone with no words: keep the redirect (it is the owner's rule), but have the topic and source pages say, in one line, that they always list both collections in date order.
  - Collection "Both" with no words or dates: redirect to `/patch/year/` (or to the front page with a note) rather than rendering 978 cards.
  - Add paging, or a cap with "refine your search", to results.
- **Confidence:** High
- **Kind:** UX problem

### HCI-11. "Hide context" leaves stale counts, an empty month, an unchanged label, and isn't remembered

- **Finding:** The toggle hides rows only. Counts and headings stay as they were, a month with only context
  becomes an empty table header, and the button keeps saying "Hide context". The choice is lost on the next page.
- **Location:** `listing.html` lines 29–30 and 63–78; `listing_style.html` line 31.
- **Evidence:**
  - `/patch/year/2007/` after a click: "23 patch history, 3 context" is unchanged, and "August 2007 (1)" is followed by a bare Date/Title/Type header with no rows (`hci-hide-2007-1440.png`).
  - `aria-pressed` becomes true, but there is no visual pressed style: there's no `[aria-pressed]` rule in `patch.css` or in the templates.
  - On `/patch/year/2008/` the toggle starts off again.
  - Round 1 HCI-17 is partly addressed (`aria-pressed` added).
- **User impact:** Small, but it erodes trust in the counts. A researcher who wants patch history only, year after
  year, has to click on every page.
- **Severity:** Low
- **Recommendation:**
  - Hide headings whose rows are all context, plus their tables.
  - Switch the label to "Show context" and give the pressed state a style.
  - Remember the choice in `localStorage`; the markup stays complete, so crawlers are unaffected.
- **Confidence:** High
- **Kind:** UX problem

### HCI-12. Coverage cells and the month headings they link to give different counts

- **Finding:** A coverage cell counts patch history and says it links to "that month's patch history messages".
  The year page's month heading it lands on counts both collections, without saying so.
- **Location:** `coverage.html` (cell text and caption); `listing.html` lines 42–43 (`({{ month.rows|length }})`).
- **Evidence:** Coverage 1999: Aug 4, Sep 7, Dec 6. The year page headings are "August 1999 (9)", "September 1999
  (8)" and "December 1999 (7)". August 2007 is a blank "None" cell on coverage, but has a heading "(1)" on the year
  page.
- **User impact:** A historian checking a gap sees 4, clicks, and reads 9, then has to work out why. This is the
  coverage page, where counts are the point.
- **Severity:** Low
- **Recommendation:** Split the heading count, for example "August 1999 (4 + 5 context)". Alternatively, make the
  coverage caption say "links to that month on the year page, where context is listed too".
- **Confidence:** High
- **Kind:** UX problem

### HCI-13. The browse structure starts below the fold on the front page

- **Finding:** On the front page, the first screen at 1440×900 is the search form and the 4-line collection
  definition. The "By year" card repeats the definition before its table. On a phone the years start at 1.4
  screens, and search results at 1.9.
- **Location:** `search_form.html` lines 82–84; `front.html` lines 17–19.
- **Evidence:** BiDi measurements:
  - 1440: "By year" at y=680, and the first year row (1998) at about y=833 of 900 (`front-1440.png`).
  - 390: the years heading at y=1,218, and the latest messages at y=3,894.
  - 390, `?q=feign+death`: the results heading at y=1,194 and the first card at y=1,573.
  - Round 1 PRD-15 and HCI-10 are still open.
- **User impact:** First-time visitors see a form, not the years that answer "what changed in …". On phones,
  results need about two screens of scrolling after every search.
- **Severity:** Low
- **Recommendation:** Show the definition once per page. On the front page, keep the form's help and cut the "By
  year" paragraph to "Each year, both collections, in date order". On phones, the results page could put the five
  secondary fields in a `<details>` ("Dates, topic, source, collection, sort") that is open when any of them is set.
  The front page keeps them open.
- **Confidence:** Medium
- **Kind:** UX problem

### HCI-14. The "posted" mark is invisible on the current message in the sidebar

- **Finding:** On the active sidebar item (a gold background), the date-basis mark keeps its grey text and has no
  fill.
- **Location:** `static/css/patch.css` line 71 (`.date-basis`); the sidebar item at `view_patch_message.html`
  line 807.
- **Evidence:** On `/patch/view/2000-05-31-1`, computed colour rgb(204,204,204) on rgb(252,199,33), about 1.0:1
  (`context-1440.png`, the sidebar item "May 31, 2000 [posted]").
- **User impact:** The date-basis mark, a new reliability signal, disappears exactly where the reader is. It
  affects the 18 messages with a known basis (dev copy).
- **Severity:** Low
- **Recommendation:** Give `.list-group-item.active .date-basis` dark text and a dark border.
- **Confidence:** High
- **Kind:** Defect (new since round 1)

### HCI-15. "header says" covers a time but not a different date

- **Finding:** The date line quotes the header's time ("header says 7:00am"). When the header gives a different
  date, the line says nothing, and the reader sees an unexplained contradiction between the title and line 2.
- **Location:** `view_patch_message.html` line 474 (`header_time` only).
- **Evidence:** On `/patch/view/2000-08-16-2` the h1 and date line read "August 16, 2000", and line 2 of the text is
  "AUGUST 17, 2000". The header block cites only Baldio's August 17. The reason for the August 16 date is in Notes,
  below the text. Three messages have this (dev copy): 1999-04-28-2 (header "April 27, 1999"), 2000-08-16-2 and
  2005-12-13-1 (header "December 13, 2006").
- **User impact:** This is minor, but the reader who checks a date against the message's own header is exactly the
  reader the date-basis work is for.
- **Severity:** Low
- **Recommendation:** When the header gives a date that differs, write "header says August 17, 2000; see notes" on
  the date line. This quotes the header and doesn't edit it.
- **Confidence:** High
- **Kind:** Opportunity

### HCI-16. The correction flow still loses the reader's place and lines

- **Finding:**
  - An anonymous reader's "Log in" link returns to the message's top, where the form is folded at the very bottom.
  - The selected lines aren't carried into the report, and the form has no way to name lines.
  - The login page's "Create an account" drops `next`.
- **Location:** `includes/correction_form.html` line 53 (`next` = the message URL, not `patch:correction`);
  `accounts/templates/accounts/login.html` line 43; `corrections.py` `CorrectionForm` (no lines field).
- **Evidence:** I read this from the code; the correction page needs a login. A dedicated page,
  `/patch/view/<slug>/correction/`, already shows the form open, but the login link doesn't use it. Round 1 C17 is
  still open.
- **User impact:** The most valuable reports for this archive are line-level ("line 14 isn't in the Usenet post").
  Reporting one takes a login, a long scroll, unfolding the form and retyping the line number.
- **Severity:** Low
- **Recommendation:**
  - Set `next` to the correction page.
  - Carry `next` through registration.
  - When the form opens with lines selected, prefill Details with "Lines 13–15: ". This is a few lines of JavaScript; the hash never reaches the server.
- **Confidence:** High
- **Kind:** UX problem

### HCI-17. The collection label looks like a link, and its tooltip explains other terms

- **Finding:** "Patch history · Patch" is gold, bold and dotted-underlined, so it reads as a link, but it does
  nothing when clicked. Its tooltip defines "change notice" and "developer post", not "patch history" or "context".
  In the summary line, "· notes" is a bare word between two links.
- **Location:** `view_patch_message.html` lines 466–470 and 517.
- **Evidence:** Tooltip text (BiDi): "A change notice is an official statement … A developer post is developer
  commentary …". Round 1 VIS-9 and PRD-5 are open in part.
- **User impact:** False affordance. Keyboard and pointer users try the label, get no response, and the
  explanation doesn't answer "what is patch history?".
- **Severity:** Low
- **Recommendation:**
  - Start the tooltip with the definition already used on list pages ("Patch history is patches, hotfixes and change notices; context is news, press releases and developer posts.").
  - Or make the label a link to the year page with that collection.
  - Make "notes" part of the "Sources and notes" link, or drop it.
- **Confidence:** Medium
- **Kind:** UX problem

### HCI-18. The Formatted tab comes first although no message opens on it (evidence for the deferred decision)

- **Finding:** This is evidence for the owner's deferred decision, not a recommendation to remove the tab.
  - 0 of 978 messages open on Formatted (dev copy). `default_tab` is "markdown" only when `markdown_edited` is set.
  - Line numbers, daggers, selection and line citations exist only in Plain Text. The Formatted pane's first line sends readers to Plain Text.
  - Yet Formatted is the first tab.
- **Location:** `view_patch_message.html` lines 566–600; `views.py` line 438.
- **Evidence:** I scanned all 978 message pages. In every one the active tab is the second.
- **User impact:** The tab order suggests that Formatted is primary. Every citation workflow happens in the other
  tab.
- **Severity:** Low
- **Recommendation:** Whatever the keep decision, put Plain Text first; this was round 1 quick win 2. If the tab is
  kept, that's the only change needed.
- **Confidence:** High
- **Kind:** Opportunity

### HCI-19. Columns move from month to month on a year page

- **Finding:** Each month is its own auto-layout table, so the Title, Type and source columns start at different x
  positions in each month.
- **Location:** `listing.html` lines 41–45; `listing_style.html` line 11 (no `table-layout` or column widths).
- **Evidence:** On the 2000 page at 1440 (`hci-year2000-may-1440.png`), Title starts at x=444 in May, 471 in June and
  462 in July. Type starts at 930 in May and 812 in June. The 2007 page shows the same (`hci-hide-2007-1440.png`).
- **User impact:** Scanning down a year by column (looking for "Change notice", say, or one source) means
  re-finding the column at each heading.
- **Severity:** Low
- **Recommendation:** Give the listing table fixed column widths for Date, Type and Source, with Title taking the
  rest, so every month lines up. Leave phones unchanged, since they already stack.
- **Confidence:** High
- **Kind:** UX problem

---

## Works well; leave as is

- **Front page → year → month.** This is now the right answer to "what changed in month X". Each month has a
  heading and an `#m-` anchor, there's a month jump row and `#d-` date anchors, and the 1999 release line quotes its
  source. Coverage cells link to months. Keep the structure and the addresses.
- **Context in lists.** Rows read "Context · News" in italics with a left rule, and keep that meaning when stacked
  on phones (`hci-year2000-may-390.png`). Telling history from context in a list works at a glance.
- **Line links.** `#L13-L15` opens Plain Text, highlights the range, scrolls to it and places a copy-link button.
  The dagger links to the note, and the note's "(Line 14)" links back. Arrow keys stay out of the gutter. Only HCI-4
  needs work.
- **Citation wording.** "earliest known copy: <source>" and "Patch message dated …" say only what is known. The
  T5 resolution from round 1 holds.
- **Date-basis wording.** On the message page ("Whether this is the day the message was posted or the day the
  change went live isn't known") and the list key are both honest and plain. "header says 7:00am" removes the old
  two-ways time display.
- **The provenance summary line** under the date: earliest copy, how many copies, a link to the detail. Extend it
  (HCI-6, HCI-8); don't redesign it.
- **Topic and source 301s to fixed pages,** with old `/patch/tag/` addresses redirected. One address per list is
  now true.
- **Compare.** The one-sentence summary ("4 passages differ: 4 words only in the first version, 652 only in the
  second"), the "Words only" toggle and swap are clear.
- **Listings without JavaScript.** "Hide context" is `hidden` until the script runs, so a JavaScript-off or
  archived copy never shows a dead button.

Not judged: the citation URLs read `https://localhost:8000/...` on the review server. That comes from the dev
`SITE_URL`, not a defect.
