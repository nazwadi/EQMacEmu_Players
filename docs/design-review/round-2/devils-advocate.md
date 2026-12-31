> Appendix to [docs/design-review.md](../../design-review.md), design review round 2. This is the Devil's Advocate (critical review) report as written on December 31, 2026, against commit 5802fee9. All counts come from the development copy of the database and haven't been checked against production. Scratch file paths have been replaced with "(review scratch files, not kept)".

# Devil's Advocate: critical review of the round 2 consolidated findings

Reviewer: Devil's Advocate (prefix DA-). Inputs: BRIEF.md, consolidated.md (B1–B16, C1–C22, the 109-finding table), the six
reports, and docs/design-review.md (round 1, decisions in section 6). Code at 5802fee9, read only. Review server
http://127.0.0.2:8765. All counts are from the **development copy** of the database and haven't been checked against
production.

My own checks (scratch files in (review scratch files, not kept), browser jobs in (review scratch files, not kept) on my own port 9377, screenshots
`shots/da-*.png`):
- I fetched all 978 message pages and extracted every pinned line note with its copy and the credited source
  (`da/notes.py`).
- I measured results-page markup with and without the card grid (`da/fixed.html`).
- I tested A11Y-1's proposed `scroll-padding-top`, FE-15's proposed `:target` rule and A11Y-3's text-spacing failure
  in headless Firefox.
- I measured listing-table cell widths against VIS-4's proposed fixed widths.
- I read the code behind B1, B2, B8, B12, B15, C1, C9, C17, C18 and C22.

## Overall verdict

The panel's work is good, and mostly honest about evidence. Where reviewers say "works well, leave it", I agree. The
bug list is mostly real, and most fixes are one-line CSS or template changes. I have four reservations.

1. **Some "consensus" was produced by the brief.** The width split (B1) was confirmed six times because the brief
   asked every reviewer to check the owner's observation. That makes it confirmed, not independently discovered.
   The citation defect (B2) and the summary-line items (C3) were both found on example pages that the brief named
   (1999-10-28-1#L13-L15, 1999-11-16-1, 2000-08-16). They are real, but four agreeing reviewers here aren't four
   independent sightings of a frequent problem. Scope on the dev copy:
   - B2 overclaims on **one** message: of 28 pinned notes, only 1999-10-28-1's says the credited copy lacks a
     selected line.
   - C3 applies to **one** reference pair and **six** version pairs.
2. **Three recommended fixes are wrong as written, and I verified each in the browser:**
   - **A11Y-1 (B8):** `html { scroll-padding-top }` stacks with the existing per-element `scroll-margin-top` rules.
     October 1999's heading would land at 192 px instead of 100, and the row under the 1999 release line at 288
     instead of 196. The report says the old rules "can stay or go". They must go.
   - **FE-15 (C22):** a plain `.pl-line:target` rule leaves a stale highlight. Line selection uses
     `history.replaceState`, which doesn't update `:target`. After arriving at `#L14` and clicking line 20, both
     lines are marked.
   - **VIS-4 (C21):** the proposed fixed widths are about half the measured content. Proposed: Date 9.5rem (152 px),
     Type 7rem (112 px). Measured: dates up to 287 px, types up to 201 px. With the proposed widths, dates and types
     wrap. With widths that fit the content, Title gets about 170 px on a 1000 px page.
3. **Several items aimed at minor issues pull in a lot of machinery:**
   - paging for search (C1);
   - a site-wide design system and type scale (C10);
   - remembering "Hide context" across pages (C9);
   - touch-gesture range selection (C8);
   - a new sources index page (UXA-10);
   - recomputing counts in JavaScript (C9).

   Each has a simpler route to the same outcome, or there's no evidence it's needed.
4. **The bug list mixes defects with improvements.** B12 (site search matching), B13's invalid-date half, and B15
   (filtered-page headings) are evidence-supported improvements, not objective defects. B15 is also not a
   regression: the "Searching only" line was removed on purpose when Topic and Source became visible, labelled
   selects (commit 5802fee9 diff). Three objective defects sit outside the bug list and should join it:
   - VIS-5: the results heading is squeezed into an 89 px column on phones.
   - The coverage caption's false wording (part of HCI-12).
   - FE-10: `?tag=nonexistent` returns a 301 to a 404.

Under the owner's rule ("change only what needs it"), I'd approve a trimmed bug list plus five design items:
oldest-first sort, results rendered once as a list, the "N more in context" hint, conditional summary-line items, and
the topic/source year row. Most of the rest should wait, be decided by the owner, or be dropped.

---

## Bugs B1–B16

### DA-1. B1: front page 1000 px vs results 1320 px; the form jumps on the first search
- **Assessment:** Endorsed, but the stated fix is not the one-class change that four reports call it.
- **Evidence or reasoning:**
  - The split is real. All six reviewers measured it, and it shows only at 1200 px and wider.
  - `index.html` does **not** include `includes/listing_style.html`, which is where `.listing-page` is defined; only
    `front.html` includes it. Adding the class alone changes nothing.
  - Including the stylesheet also applies `.listing-page .card` (flat fill, 2 px border), `.listing-page h2`
    (1.5rem top margin, which VIS-10 already flags on the front page) and `.listing-page p, li` (secondary colour)
    to the results cards and excerpts.
  - That's probably what you'd want (it matches the front page), but it needs a look, not a one-word edit.
- **Potential unintended consequences:**
  - Result cards drop from four columns to three, so the page gets longer.
  - The h2 margin rule also adds 24 px above "Search Results".
- **Alternative recommendation:** include `listing_style.html` and add `listing-page` in `index.html`, then check
  the results card at 1440 and 1920 px. Leave the other widths alone (see DA-27).
- **Verdict:** Accept (modified fix)
- **Confidence:** High

### DA-2. B2: a copied citation of noted lines leaves out the line note
- **Assessment:** Endorsed as the most rule-relevant defect. I dispute how often it happens, and I reject one of the
  proposed fixes.
- **Evidence or reasoning:**
  - I scanned all 28 pinned notes (dev copy).
  - Only **one** says the credited copy lacks a selected line: 1999-10-28-1, line 14 (credited: Usenet). The others
    describe non-credited copies, or wording differences in the credited copy (2000-05-25-1: neriak.com has
    "Cabilis").
  - So the overclaim is real, touches the owner's first rule, and today affects one message. Both reports found it
    on the brief's own example.
- **Potential unintended consequences:** PRD-1 and HCI-1's second option is to append the note text verbatim. Notes
  are long, and message-level notes carry the message's **whole** `source_notes`:
  - 2014-02-19-1, line 135: a forum URL, a 40-word quoted opening, then the relevant sentence.
  - 2008-06-03-1: "EverQuest live patch archive, patches-2008-1.txt Baldio has the part from…".

  Pasting those into a Chicago citation or a BibTeX `note` produces unusable references.
- **Alternative recommendation:** append a fixed pointer that is always true: "Line 14: see the archive's note on
  that line." (HCI-1's first option). Show the full text only in the box, as now. Don't paste notes verbatim.
- **Verdict:** Modify (keep the defect, use the pointer fix; severity High on the rule, low frequency)
- **Confidence:** High

### DA-3. B3: copy notes lose the copy's name; the same note repeats
- **Assessment:** Endorsed, and the repeat problem is wider than reported.
- **Evidence or reasoning:**
  - "A note on line 14: Lacks the line…" has no subject (confirmed in the JSON: `text` only).
  - Repeats happen not only once per copy (1999-04-28-2, three identical entries) but also when one note is pinned
    to several line ranges and a selection spans them. On the dev copy:
    - 2000-04-11-1: lines 13 and 18;
    - 2000-05-25-1: lines 37 and 59;
    - 2000-06-06-1: lines 5 and 105–117;
    - 2001-06-29-1: lines 11 and 13;
    - 2013-10-08-1: lines 34 and 106.
- **Potential unintended consequences:** none, if names come from `PatchSource` data already shown in Sources and
  notes.
- **Alternative recommendation:** pass the source name, and merge by note identity, not only by identical text:
  "A note on lines 13 and 18 (eqic.net's copy): …".
- **Verdict:** Accept (widened)
- **Confidence:** High

### DA-4. B4: coverage page links show fewer messages than its counts
- **Assessment:** Endorsed. It's a link-only fix to a page whose whole point is its counts.
- **Evidence or reasoning:**
  - The lead reproduced it (131/132, 28/31, 309/320).
  - The code shows that results default to `scope=history` while coverage counts both collections.
- **Potential unintended consequences:** none. These are noindex query links, so no permanent address is involved.
- **Alternative recommendation:** none. Also make the message page's "No source yet" badge follow the message's
  collection.
- **Verdict:** Accept
- **Confidence:** High

### DA-5. B5: "posted"/"went live" tag invisible on the active sidebar item
- **Assessment:** Endorsed as a defect, but I dispute the severity.
- **Evidence or reasoning:**
  - 1.02:1 is a real 1.4.3 failure.
  - The header states the basis in words on the same page (VIS-2 says so itself), so nothing is lost.
  - It affects 18 messages (dev copy).
- **Potential unintended consequences:** none. It's one CSS rule.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low
- **Confidence:** High

### DA-6. B6: the header summary's "Sources and notes" link is marked by colour alone
- **Assessment:** Endorsed. Underlining is cheap and matches B15's rule.
- **Evidence or reasoning:**
  - The line mixes plain text ("Earliest copy found: … · 3 other copies · notes ·") with one link, so it is "link
    in text".
  - Gold against white is 1.94:1.
  - The header's other line ("All messages from 1999 · This date in the timeline") is made only of links, so 1.4.1
    doesn't strictly require an underline there. Underline it anyway, for consistency.
  - Calling it a "regression" is generous: the element is new.
- **Potential unintended consequences:** if the topic badges sit inside `header a`, a blanket rule underlines them
  too. Use `.provenance-summary a` and the links line, as VIS-3 notes.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low–Medium
- **Confidence:** High

### DA-7. B7: four pages scroll sideways at 320 px
- **Assessment:** Endorsed. I'd prefer FE-3's fix to A11Y-2's.
- **Evidence or reasoning:**
  - The lead reproduced it (344, 384, 326 px).
  - FE-3 says 33 px of padding solves the counts table.
  - A11Y-2's visual abbreviation ("History", "All") puts a second visible label next to the defined term "Patch
    history". The app was renamed in round 1 to stop exactly that kind of term drift.
- **Potential unintended consequences:** abbreviated headings weaken the terminology work. An `overflow-x` wrapper
  adds a focusable scroll box.
- **Alternative recommendation:**
  - Use padding reductions below 400 px, plus `flex-wrap` on the results header row.
  - Merge VIS-5 into this bug, since it needs the same row fix (see DA-41).
- **Verdict:** Accept (FE-3's fix)
- **Confidence:** High

### DA-8. B8: focused element hidden under the sticky navbar
- **Assessment:** The defect is endorsed. The fix as written is wrong, and the severity is overstated.
- **Evidence or reasoning:**
  - I applied A11Y-1's exact rule in Firefox:
    - `#m-1999-10` moved from 100 px to 192 px from the top;
    - the row under the 1999 release line moved from 196 to 288.
  - The padding adds to the existing `scroll-margin-top: calc(var(--navbar-height) + 1rem)` rules:
    `listing_style.html` lines 21, 33, 43, 44 and `view_patch_message.html` lines 129, 392, 393.
  - The release-row offsets (+7rem, and +11rem on phones) were tuned to show the release line, and would break.
  - Only backward focus movement is affected.
- **Potential unintended consequences:** every permanent `#m-`, `#d-` and `#L` link lands a navbar's height lower
  than now. Because it's `main.css`, other apps' anchors move too.
- **Alternative recommendation:**
  - Add `scroll-padding-top: calc(var(--navbar-height, 84px) + 0.5rem)` on `html`.
  - In the same change, reduce each `scroll-margin-top` to its extra part only (1rem, 7rem, 11rem).
  - Re-measure the release row and `#L13-L15` at 1440 and 390 px.
- **Verdict:** Modify; Medium, not High
- **Confidence:** High (measured)

### DA-9. B9: without JavaScript, the menu is forced open inside the sticky navbar
- **Assessment:** Endorsed.
- **Evidence or reasoning:**
  - `base.html:44` applies at all widths, which also misaligns the desktop links.
  - On phones, it hides every anchor target under a 336 px bar.
  - The owner values pages that work without JavaScript, and FE-4's fix is a media query.
- **Potential unintended consequences:** `position: static` inside `<noscript>` only affects no-JavaScript readers.
  That's fine.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Medium
- **Confidence:** High

### DA-10. B10: sidebar machine-readable dates invent midnights
- **Assessment:** Endorsed. It's a one-word change (`written_iso`), in the same class as round 1's B3, and it
  touches the verified-only rule in markup.
- **Evidence or reasoning:** I'd rate it Low rather than Medium: no reader sees it, and the header's `<time>` is
  right.
- **Potential unintended consequences:** none.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low
- **Confidence:** High

### DA-11. B11: message date line zero-pads the day
- **Assessment:** Endorsed. One format character (`F j, Y`), and the same page shows "Nov 3".
- **Evidence or reasoning:** none needed.
- **Potential unintended consequences:** none.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low
- **Confidence:** High

### DA-12. B12: site-wide search matches any word, unlike the archive's search
- **Assessment:** A real inconsistency with a bad example, but it is an improvement, not an objective defect.
- **Evidence or reasoning:**
  - `common/api.py` uses NATURAL LANGUAGE MODE for patches. The other categories use `icontains` on names, which
    behaves like a phrase match.
  - For "feign death", NATURAL LANGUAGE MODE ranks the right message first, and 2 of 8 results match only "Death".
  - It fails badly on dates ("october 28 1999": none of the 8 is right). PRD-4 reproduced this.
  - The quick search is a preview with a "More" link to the real search, so it's a design choice that gives poor
    results for dates.
- **Potential unintended consequences:** all-words matching returns fewer, sometimes zero, previews for loose
  queries. The change is in `common/` (site chrome), so test it with the other apps' result panels.
- **Alternative recommendation:**
  - Reuse the patch app's `search_patches` for the patch section (PRD-4).
  - Fix the "(n+)" label to show "+" only when the limit of 8 is hit (UXA-14; see DA-44).
- **Verdict:** Modify (reclassify as an improvement; worth doing)
- **Confidence:** Medium

### DA-13. B13: a blank query or an invalid date silently returns the whole collection
- **Assessment:** Half endorsed.
- **Evidence or reasoning:**
  - The space-only query is a realistic slip, and `.strip()` fixes it.
  - Invalid dates can only arrive through hand-edited URLs: both fields are `<input type="date">`
    (`search_form.html` lines 23 and 29).
  - The realistic case is the **reversed** range (FE-10), which date inputs don't prevent. It gives a bare zero.
- **Potential unintended consequences:** none for `.strip()`.
- **Alternative recommendation:**
  - Strip `q`.
  - Add one line for a reversed range ("From is after To").
  - Ignore the invalid-date case beyond not crashing.
- **Verdict:** Modify, Low
- **Confidence:** High

### DA-14. B14: a date-shaped message address returns a 301 to a 404
- **Assessment:** Endorsed. A permanent redirect to a dead address is exactly what the URL rule should prevent.
- **Evidence or reasoning:** FE-10's `?tag=nonexistent` returns a 301 to `/patch/topic/nonexistent/`, a 404. That's
  the same class of defect, but it isn't in the bug list.
- **Potential unintended consequences:** PRD-7's optional 302 from `/patch/view/YYYY-MM-DD` to the year anchor
  invites people to cite a non-identity address. It's harmless as a 302, but it's new behaviour, and the owner
  should choose it explicitly.
- **Alternative recommendation:**
  - `view_with_slash` should 404 when there's no message or moved slug.
  - Redirect `?tag=` only for known slugs.
  - Leave the bare-date 302 for the owner to decide.
- **Verdict:** Accept (add FE-10's tag case)
- **Confidence:** High

### DA-15. B15: filtered results pages are titled and headed only "Search results"
- **Assessment:** I dispute that this is a regression, and I dispute "WCAG fail".
- **Evidence or reasoning:**
  - The 5802fee9 diff removed "Searching only: …" deliberately. Topic and Source became visible, labelled selects,
    so the filter now shows in the form itself.
  - Only the copy filter, which is a hidden field, kept its sentence. That is a consistent design.
  - "Search results" does describe the page's purpose, so a 2.4.2 failure is a stretch.
  - The useful remainder is real: arrivals from coverage or a message's "No source yet" link get a heading that
    doesn't name the list.
- **Potential unintended consequences:** restoring the "Searching only" line would duplicate the selects. Prefer
  the heading.
- **Alternative recommendation:** name the refinement in the h2 and the `<title>` when there are no search words
  ("131 patch history messages with no source yet"). Don't restore the old line.
- **Verdict:** Modify (improvement, Low)
- **Confidence:** High

### DA-16. B16: line numbers overlap under user text spacing
- **Assessment:** Endorsed. I reproduced it, which the lead hadn't.
- **Evidence or reasoning:**
  - On 1999-10-28-1 at 1440, with WCAG 1.4.12 values applied, line numbers 10–16 went from 25×22 to 25×43 px boxes
    while the line box stayed 22 px (`shots/da-textspacing-1440.png`).
  - A two-digit number wraps onto a second row and overlaps the next.
- **Potential unintended consequences:** widening the gutter (1.25ch per digit) shifts text right by a few pixels
  on every message. That's harmless.
- **Alternative recommendation:** `white-space: nowrap` alone may be enough. Try it before widening the gutter.
- **Verdict:** Accept, Medium
- **Confidence:** High (reproduced)

---

## Design issues C1–C22

### DA-17. C1: search results (oldest-first sort, paging, card default, double render, 2 MB pages)
- **Assessment:** Split. Oldest-first and rendering once are well supported. Paging isn't shown to be needed.
- **Evidence or reasoning:**
  - **Oldest first:** observed by four reviewers, and approved in round 1 (quick win 4, T2). Endorsed.
  - **Render once:** I measured `?q=fixed` (548 results, dev copy).
    - Card block: 723 KB. Hidden list block: 654 KB. Page: 1.42 MB raw, 146 KB gzipped.
    - Without the card block: **698 KB raw, 78 KB gzipped.**
  - **Paging:** the panel praises the 682-row, 320 KB Bug Fixes page as "keep on one page" (FE's feasibility
    table: "keep the fixed listings on one page each"). Yet it calls a 548-row search page a High defect that needs
    paging.
    - The weight comes from double rendering and card markup, not from the row count.
    - Paging has costs for researchers: find-in-page across all results, printing, and saving the page.
    - It also adds page controls, and the downloads export everything while the page shows 100.
  - **List default:** VIS-6 has Medium confidence and argues from reading order, not from observation. Still, every
    other list in the archive is a table, and a row-major grid fights an oldest-first sort. Reasonable.
- **Potential unintended consequences:**
  - Paging breaks Ctrl-F over a result set, which is how researchers scan 23–548 hits.
  - Dropping the Cards view removes a choice some readers may use. Nobody observed anyone using either view.
- **Alternative recommendation:**
  1. Add "Oldest first", the default when there are no search words (UXA-2 and round 1 T2).
  2. Render once, as the list, styled like listing rows with the excerpt below. Whether to keep cards as an option
     is the owner's call. Dropping the toggle also removes A11Y-8's toggle problems.
  3. Collection "Both" with no words: show the year index or link to it (HCI-10, UXA-2).
  4. Re-measure afterwards. Add paging only if a common query is still heavy after compression on production.
- **Verdict:** Modify
- **Confidence:** High (measured)

### DA-18. C2: search scope defaults, empty-result hint, the redirect dropping Collection/Sort, source counts
- **Assessment:** Partly endorsed. The hint is the right size of fix. Carrying the scope into the redirect is not.
- **Evidence or reasoning:**
  - **"N more in context":** one count query, round 1 quick win 5, and observed (`q=zem`).
  - **Carrying scope:** UXA-3 proposes carrying `scope=history` into the topic/source redirect so the fixed page
    starts with context hidden. That needs either a query string on a fixed page (a second address for one list,
    against the one-address decision) or hidden client state. The fixed page already says what it lists and offers
    "Hide context".
  - **Date-shaped queries:** observed by four reviewers. A hint link (PRD-6 and UXA-12's second option) is safer
    than redirecting the query away from what was typed.
  - **Source select counts:** dropping the counts (PRD-16's first option) is the smallest fix and ends the mismatch.
- **Potential unintended consequences:**
  - The context-count query adds one database hit per results page. That's acceptable.
  - Redirecting date-shaped queries would hide real text matches for that string.
- **Alternative recommendation:**
  - Do the context hint and a "Go to October 28, 1999 on the 1999 page" line for `YYYY-MM-DD` queries.
  - Drop the select counts.
  - Keep the default scope, as round 1 decided.
  - Don't change the redirect.
- **Verdict:** Modify
- **Confidence:** High

### DA-19. C3: the header summary doesn't mention other versions or linked messages
- **Assessment:** Endorsed, but scaled to the evidence. The consensus was primed by the brief.
- **Evidence or reasoning:**
  - All four contributing reports use the brief's example pages.
  - Frequency on the dev copy: one reference pair, six version pairs.
  - Versions matter most: reading a superseded 2000-08-16-1 is the "what was live" trap, since compare shows 652
    words only in the second version.
  - The cost is small, and the items appear only when the data exists.
- **Potential unintended consequences:**
  - VIS-11, which the lead dropped, argues the header is already eight centred lines. This adds length. The two
    positions should be weighed together, not separately (see the open disagreements).
  - "Referred to by 1 later message" placed beside "isn't known" may read as settling the date. Word it as a
    pointer, not a conclusion.
- **Alternative recommendation:** add "· another version (Compare)" and "· referred to by / refers to N message(s)",
  each linking to its section. Make the source name a link (UXA-5). Nothing else.
- **Verdict:** Accept
- **Confidence:** Medium

### DA-20. C4: Previous/Next/Index don't say where they go, and follow one collection
- **Assessment:** Partly endorsed.
- **Evidence or reasoning:**
  - Date labels are cheap, round 1 quick win 3, and they remove the surprise.
  - Pointing "Index" at the year page's `#d-` anchor duplicates "This date in the timeline", which already sits in
    the header.
  - Making Next follow both collections would put it out of step with the sidebar, which is per collection, and
    with the arrow-key shortcuts' expectations. That trades one inconsistency for another.
- **Potential unintended consequences:** a combined Next with a per-collection sidebar creates a new mismatch.
- **Alternative recommendation:**
  - Label with dates, plus "next patch history message" in the accessible name.
  - Either rename "Index" to "Patch Archive" (UXA-11) or point it at the year page and drop the header duplicate.
    Not both links.
  - The collection model is the owner's call.
- **Verdict:** Modify
- **Confidence:** Medium

### DA-21. C5: source pages don't show the source's description and home link
- **Assessment:** Endorsed. The data exists, it's already-verified metadata shown on coverage, and three reviewers
  observed the same dead end.
- **Evidence or reasoning:** dropping the self-referential source column (43 self-links on eqic.net's page) needs a
  flag on the shared `listing_table.html` include. That's fine.
- **Potential unintended consequences:** none, as long as only coverage's existing wording is reused.
- **Alternative recommendation:** don't build UXA-10's separate `/patch/source/` index or a `/copies/` address now
  (see DA-43).
- **Verdict:** Accept
- **Confidence:** High

### DA-22. C6: year, topic and source pages have no export links
- **Assessment:** Endorsed as a low-priority convenience, not a problem fix.
- **Evidence or reasoning:**
  - "Download everything: JSON" exists, one click from the front page. For a developer, filtering 978 records by
    date is trivial.
  - The real cost today is the five-step search route, which only applies to people who don't download everything.
  - The exporter defaults to both collections and accepts the filters, so it's cheap.
- **Potential unintended consequences:** `robots.txt` is `Allow: /`, so crawlers and the Internet Archive will fetch
  about 120 dynamic export URLs. That's arguably good for preservation, and the load is small.
- **Alternative recommendation:** none, beyond doing it late.
- **Verdict:** Accept, Low
- **Confidence:** Medium

### DA-23. C7: long topic and source pages have no year jump row
- **Assessment:** Endorsed.
- **Evidence or reasoning:**
  - Three reviewers observed it: Bug Fixes is 682 rows, 31,493 px.
  - The `#year-YYYY` ids exist, and the year pages' jump-row markup can be reused. No new address.
- **Potential unintended consequences:** none. UXA-9's second idea (plain-text year headings with a separate "all
  2003 messages →" link) is optional.
- **Alternative recommendation:** none.
- **Verdict:** Accept
- **Confidence:** High

### DA-24. C8: line selection (route to the citation, touch ranges, screen readers, dagger)
- **Assessment:** Split. The status message is endorsed. The dagger `tabindex="0"` and the touch gesture are
  challenged.
- **Evidence or reasoning:**
  - **Status message on selection (A11Y-5):** the live region exists, so it's cheap. Endorsed.
  - **Dagger `tabindex="0"` (A11Y-6):** it adds tab stops inside a gutter that is deliberately one tab stop with
    arrow keys. The panel's own strengths list praises "line selection and its single tab stop". Putting the note
    in the line number's accessible name ("Line 14, has a note") plus Right Arrow keeps that model. A11Y-6 lists
    both options.
  - **"Second tap extends the range" (HCI-4):** it changes what a tap means. You could no longer move a
    single-line selection by tapping another line. And it's for phone users of a mostly desk-based task, with no
    evidence of demand.
  - **"Cite lines 13–15" link:** a reasonable small affordance. Put it beside the existing copy button rather than
    adding a new control to the gutter.
  - **Dagger flush against the text (VIS-8):** confirmed by measurement (dagger right edge = text left edge,
    177 px; `shots/da-dagger-1440.png`). A 0.3–0.5rem gap is trivial.
- **Potential unintended consequences:** tab stops on daggers make the gutter's Tab behaviour unpredictable.
- **Alternative recommendation:**
  - Do the status message and `aria-current`, the accessible-name note, and the gap.
  - Change the hint so it doesn't tell touch users to "shift-select".
  - Defer touch ranges.
- **Verdict:** Modify
- **Confidence:** High

### DA-25. C9: "Hide context" (stale counts, empty months, label, not remembered)
- **Assessment:** Partly endorsed. Persistence is rejected, and recomputing counts is challenged.
- **Evidence or reasoning:**
  - Toggling the label, a pressed style, and hiding month headings that have only context are small, real fixes.
  - **Remembering the choice in `localStorage` (HCI-11, FE-11):** a researcher returning to a year page would see
    an incomplete list without having asked for one that day. That runs against the project's stated principle
    that the archive shows everything by default, with a subtle reminder when filtered.
  - **Recomputing heading counts in JavaScript:** FE-11 rightly says this makes the page disagree with its
    no-JavaScript form. A single status line ("13 context messages hidden") suffices.
- **Potential unintended consequences:** with persistence, context silently missing on pages the user didn't filter.
- **Alternative recommendation:**
  - Toggle the label ("Show context (13)"), style the pressed state, hide context-only month blocks, and add one
    status line.
  - No storage. No count rewriting.
- **Verdict:** Modify
- **Confidence:** High

### DA-26. C10: page shell (five to seven widths, three backgrounds, card styles, 15 font sizes)
- **Assessment:** Challenged beyond B1, with one exception that the lead didn't pull out.
- **Evidence or reasoning:**
  - The owner reported one problem: the same form changing width on the "same" page. B1 fixes it.
  - Different page types (coverage at 1100, topics at 900) having different widths is a consistency preference.
    No reviewer showed a task harmed by moving from a year page to coverage.
  - The type scale, card radius and gradient-versus-flat differences are aesthetic. VIS-15 itself says "none of
    these stops anyone".
  - Round 1 already said: don't do a big restyle.
  - **The exception (FE-1):** the message page is `container-fluid` with no cap. FE-1 measured 126 characters per
    line at 1920 px and 175 at 2560 px in the plain-text reader. That's a real readability problem on the archive's
    main reading surface.
- **Potential unintended consequences:**
  - A shell refactor touches every patch page's CSS. That risks regressions like B7 and B9, which came from exactly
    this kind of cross-page change.
  - Converging on 1000 px narrows coverage's grid and trends.
- **Alternative recommendation:**
  - Fix B1.
  - Cap the message page at about 1400 px.
  - Consolidate styles only as pages are touched (FE-13's own advice).
- **Verdict:** Reject (except the message-page cap: Accept)
- **Confidence:** High

### DA-27. C11: the Formatted tab sits first though Plain Text opens (owner decision pending)
- **Assessment:** Endorsed as evidence.
- **Evidence or reasoning:**
  - 0 of 978 messages open on Formatted (dev copy).
  - Every citation feature lives in Plain Text.
  - Without JavaScript, the Formatted tab is a button that does nothing.
  - Putting Plain Text first doesn't decide whether to keep the tab, and costs one template reorder.
- **Potential unintended consequences:** none. It's still one tablist with the same arrow-key behaviour.
- **Alternative recommendation:** reorder now. Hide the tab list until JavaScript runs (FE-12). Leave keep-or-retire
  to the owner.
- **Verdict:** Accept (reorder); the keep decision stays with the owner
- **Confidence:** High

### DA-28. C12: on phones, the search form fills the first screen and the plain text is 16–26 characters wide
- **Assessment:** The reader padding is endorsed. Folding the form is conditional.
- **Evidence or reasoning:**
  - **Reader padding:** measured by two reviewers. Wrapping every line at 26 characters is the strongest
    phone-reading problem in the app, and the fix is CSS only.
  - **Folding the form:** reviewers disagree on scope. UXA-15 wants it on the results page only; PRD-15 and FE-6
    want it on both pages. Folding on the front page hides search capabilities there, which matters to first-time
    visitors.
  - Nobody has a mobile-traffic share. UXA-15 says "the audience is mostly at a desk", which is an assumption.
- **Potential unintended consequences:** a folded `<details>` hides active refinements unless it opens when any is
  set. Every proposal handles that, so it's fine.
- **Alternative recommendation:**
  - Do the reader padding.
  - Fold on the results page only (UXA-15), or start with FE-6's zero-layout-change "23 results ↓" skip link.
  - Check server logs for phone share before doing more.
- **Verdict:** Modify
- **Confidence:** Medium

### DA-29. C13: date basis (reasons not given, "posted" means two things, a header giving a different date)
- **Assessment:** Mixed.
- **Evidence or reasoning:**
  - **Reasons for the basis (PRD-5):** this has a real anchor in the owner's rule. A basis stated with no shown
    reason claims more than a shown source. But writing 18 reasons is a data task, and only the owner knows the
    evidence used. It needs owner validation, not a UI change.
  - **Rewording copy timestamps (PRD-5):** "posted October 28, 1999" for a Usenet copy is literally true; the post
    was posted then. "Dated" would be less precise. Reject.
  - **"Header says August 17, 2000" (HCI-15):** three messages on the dev copy. There's no header-date field;
    `header_time` exists for times only. A header-date parser that misreads a header would put a false claim on
    the date line. The notes already explain all three.
- **Potential unintended consequences:** heuristic header parsing would violate the verified-only rule.
- **Alternative recommendation:**
  - Ask the owner whether the reasons for the 18 bases are recorded. If so, show them as site labels.
  - Leave "posted" alone.
  - Drop HCI-15, or handle its three cases as manual notes.
- **Verdict:** Needs Further Validation (PRD-5 reasons); Reject (rewording, HCI-15)
- **Confidence:** Medium

### DA-30. C14: navbar "Patch Archive" has no active state
- **Assessment:** A conventional preference, not a problem.
- **Evidence or reasoning:**
  - No navbar item has an active state today (`templates/includes/navbar.html`; only the patch link was proposed).
  - Marking only "Patch Archive" would make the patch app the one section with a "you are here" cue, which is a
    small inconsistency in site chrome.
  - Each patch page's h1 and breadcrumbs ("← Patch Archive") already orient the reader.
- **Potential unintended consequences:** the navbar treats one app differently.
- **Alternative recommendation:** if wanted, add the active state site-wide for every section, as a separate chrome
  change.
- **Verdict:** Reject for now (a site-wide version is the owner's choice)
- **Confidence:** Medium

### DA-31. C15: the accessibility bundle
- **Assessment:** This needs splitting. It mixes a Level A failure with polish.
- **Evidence or reasoning:**
  - **"/" from anywhere (A11Y-10):** a 2.1.4 Level A failure. Round 1 recommended "body only" (T10), and it's
    cheap. Accept. It's site chrome, so test the other apps.
  - **Tooltip not hoverable (A11Y-7) and tooltip content (HCI-17, PRD-17c):** I verified the content.
    `COLLECTION_RULE` (`models.py:45`) is the classification rule for change notices and developer posts. It
    doesn't define "patch history" or "context". See DA-37 for the combined fix.
  - **Cards view headings (A11Y-8):** moot if C1 renders the list only. Don't fix cards separately first.
  - **Home year bars (A11Y-9):** a real 2.5.8 failure. A row of year links meets the "equivalent" exception. A
    single "Browse by year" link arguably doesn't, because it adds a step.
  - **Search window roles, placeholder rotation and contrast (A11Y-11):** site chrome, Low. Stopping the rotation
    and the placeholder colour are one-liners.
  - **Sidebar headings and landmarks (A11Y-12):** Low. Changing the footer h5s to h2s is site-wide.
  - **Coverage ring (A11Y-13) and small targets (A11Y-15):** trivial CSS. Accept.
  - None of the screen-reader claims have been tested with a screen reader. Round 1 asked for NVDA/VoiceOver
    testing before more work, and it still hasn't been done.
- **Potential unintended consequences:** changing the "/" key and the search window affects every app's navbar.
- **Alternative recommendation:**
  - Do A11Y-10, A11Y-13 and A11Y-15 now, plus A11Y-9 with a year row.
  - Do the tooltip as in DA-37.
  - Schedule A11Y-11 and A11Y-12 after a screen-reader pass.
- **Verdict:** Modify (split)
- **Confidence:** High

### DA-32. C16: coverage cell counts differ from the month headings they link to
- **Assessment:** The defect is narrower and cheaper than proposed.
- **Evidence or reasoning:**
  - Coverage's caption says "Each number links to that month's patch history messages". The link lands on a month
    that lists both collections.
  - So the caption is a false site label: a small objective defect.
  - HCI-12's main fix ("(4 + 5 context)" in every month heading on 29 year pages) adds clutter to the archive's
    best pages, for the benefit of a cross-check on one page.
- **Potential unintended consequences:** split counts on every year-page heading.
- **Alternative recommendation:** reword the caption ("links to that month on its year page, where context is
  listed too"). Leave the headings.
- **Verdict:** Modify (caption only; move it to the bug list)
- **Confidence:** High

### DA-33. C17: the correction flow loses the reader's place
- **Assessment:** Endorsed, because the fix is one attribute.
- **Evidence or reasoning:**
  - `includes/correction_form.html:54` sends `next` to the message page.
  - A11Y's "works well" list says "the login `next` now returns to the correction page". That's true only for a
    direct GET of `/correction/`, not for the link readers use. It's an error in that report, and the lead should
    drop the line.
- **Potential unintended consequences:** none.
- **Alternative recommendation:** set `next` to the correction page. Prefilling the lines is optional. Carrying
  `next` through registration is in `accounts/`, outside the patch app; check it with the owner.
- **Verdict:** Accept (the `next` change)
- **Confidence:** High

### DA-34. C18: performance (sidebar bytes, CSRF cookie, vendor code)
- **Assessment:** Mostly challenged.
- **Evidence or reasoning:**
  - **Sidebar (FE-7):** "half the page's bytes" is 86 KB raw. The whole page is 23.6 KB gzipped (FE's own table).
    This isn't a performance problem.
    - Option 2 (current month only) removes working navigation. Reject it.
    - Option 1 (native `<details>`) is a fair no-JavaScript improvement, but low value: Wayback replays normally run
      the captured scripts.
  - **CSRF cookie (FE-9):** Medium confidence, and production headers weren't checked. `<meta name="csrf-token">`
    in `base.html` may be read by site-wide JavaScript (search history, passkeys, petitions). Removing it without
    an audit risks breaking login flows. There's no evidence that caching is needed at the site's traffic level.
  - **Vendor code (FE-14):** verified. No patch template uses `.tooltip-link`; the message page's item links are
    plain links. Trimming Tippy, the separate Popper and `item-tooltips.js` from patch pages is safe and low value.
- **Potential unintended consequences:** CSRF changes can break POSTs elsewhere on the site.
- **Alternative recommendation:**
  - Run FE-9's curl against production first.
  - Do FE-14 opportunistically.
  - Do FE-7 option 1 only if the owner wants the sidebar to work without JavaScript.
- **Verdict:** Needs Further Validation (FE-9); Accept, Low (FE-14); Reject (FE-7 option 2)
- **Confidence:** Medium

### DA-35. C19: the collection definition repeats above every list; the front page's tables start below the fold
- **Assessment:** I challenge the cross-page half and accept the same-page half.
- **Evidence or reasoning:**
  - Year, topic and source pages are entered directly from search engines, citations and Internet Archive captures.
    Each must define its own terms. Repeating across pages is right for deep-linked, preserved pages.
  - On the **front page**, though, the form's 4-line rule is immediately followed by the "By year" card's own
    definition (`shots/front-1440.png`). That's a same-page duplicate.
  - VIS-10's extra 24 px above front-page card headings is real and trivial.
- **Potential unintended consequences:** moving the definition to one "About" page leaves deep-linked pages
  unexplained.
- **Alternative recommendation:**
  - Shorten the front page's "By year" paragraph (HCI-13's wording).
  - Fix the VIS-10 margin.
  - Keep definitions on the listing pages.
- **Verdict:** Modify
- **Confidence:** Medium

### DA-36. C20: the collection label looks like a link; its tooltip defines other terms; Cite summary is blue
- **Assessment:** Mostly preference, with one content defect.
- **Evidence or reasoning:**
  - A dotted underline is the conventional cue for "has a definition" (`abbr`), not for a link.
  - HCI-17's option of linking the label to "the year page with that collection" needs a collection-filtered year
    page. None exists, and adding one would break the one-address decision.
  - The tooltip's content is wrong for the label (see DA-31).
  - The blue "Cite this message" has 7.26:1 contrast. Its colour is a consistency preference, though a cheap one.
- **Potential unintended consequences:** a collection-filtered year page creates a second address per year.
- **Alternative recommendation:** fix the tooltip content (DA-37). Recolouring the cite toggle is the owner's taste.
  Make "· notes" part of the "Sources and notes" link, or drop it.
- **Verdict:** Modify (content: Accept; colour: owner's preference; label link: Reject)
- **Confidence:** Medium

### DA-37. A11Y-7, HCI-17, PRD-17c: the collection tooltip (combined)
- **Assessment:** A combined recommendation that none of the reports gives.
- **Evidence or reasoning:**
  - Three findings target one element. The tooltip fails 1.4.13 (it isn't hoverable), and it explains the wrong
    terms.
  - A11Y-7's "show it as plain text" adds lines to a header that VIS-11 already calls too long.
  - A `<details>` adds a control.
- **Potential unintended consequences:** each separate fix makes the header longer.
- **Alternative recommendation:**
  - Drop the Bootstrap tooltip.
  - Make the label a plain link to where the collections are defined (the years index already carries the rule; an
    `id` there would serve).
  - Keep the visually hidden description, and start it with the short definition ("Patch history is patches,
    hotfixes and change notices; context is news, press releases and developer posts").
  - The owner chooses between this and a `<details>`.
- **Verdict:** Modify
- **Confidence:** Medium

### DA-38. C21: listing columns shift between month tables; count headers misaligned
- **Assessment:** The column-alignment fix is challenged on measurement. The count headers are endorsed.
- **Evidence or reasoning:**
  - I measured cell content at 1440 px:
    - 1999: date up to 287 px, type up to 201, source up to 366, in a 941 px table;
    - Spells: date up to 283, type up to 194, source up to 349;
    - 2000: date up to 209.
  - VIS-4 proposes Date 9.5rem (152 px) and Type 7rem (112 px), so dates and types would wrap into two or three
    lines on many rows.
  - Widths that fit leave Title about 170 px on a 1000 px page. Auto layout exists precisely to share space per
    table.
  - The Date column, the one researchers scan, always starts at the left edge.
  - Scanning down by Type is a claimed use (HCI-19), not an observed one.
- **Potential unintended consequences:** taller rows and lower density on every year, topic and source page, the
  archive's best pages.
- **Alternative recommendation:**
  - Leave the column layout as is, unless the owner finds the shift bothersome.
  - If so, prototype with measured widths on all 29 year pages and the largest topic page before adopting it.
  - Do VIS-9's one-selector header alignment (`.listing-table .count`).
- **Verdict:** Needs Further Validation (fixed widths); Accept (VIS-9)
- **Confidence:** High (measured)

### DA-39. C22: single line link not highlighted without JavaScript
- **Assessment:** Endorsed in intent, but the fix as written creates a JavaScript-on bug.
- **Evidence or reasoning:**
  - I injected `.pl-line:target` and loaded `1999-10-28-1#L14`, then clicked line 20.
  - Result: `hash #L20`, `:target=L14`, `selected=L20`. Two lines were marked.
  - The script uses `history.replaceState` (`view_patch_message.html:969`), which doesn't update `:target`.
- **Potential unintended consequences:** a stale highlight for every JavaScript reader who arrives on a line link
  and selects another line.
- **Alternative recommendation:** put the rule in a `<noscript><style>` block (the pattern `base.html:44` already
  uses), or scope it to a class that the script removes.
- **Verdict:** Modify
- **Confidence:** High (measured)

---

## Individual findings I dispute or want added

### DA-40. A11Y-4: "Regression of B8"
- **Assessment:** Not a regression (see DA-15).
- **Evidence or reasoning:** B8's fix was "filters kept, listed, and removable". Topic and Source are now kept as
  visible selects that the reader can change. The old line was removed on purpose in 5802fee9.
- **Potential unintended consequences:** calling it a regression invites restoring a line that duplicates the
  form.
- **Alternative recommendation:** treat it as the heading improvement in DA-15.
- **Verdict:** Modify (reclassify)
- **Confidence:** High

### DA-41. VIS-5: results heading squeezed into an 89 px column on phones
- **Assessment:** An objective defect missing from the bug list. It sits in C1 and C12.
- **Evidence or reasoning:**
  - The results header row (`index.html:20`, `d-flex justify-content-between` with no wrap) squeezes "Search
    Results 'feign death'" into four lines, and the count into four more.
  - It's the same row that overflows at 320 px (B7).
- **Potential unintended consequences:** none.
- **Alternative recommendation:** fold it into B7's fix (`flex-wrap`, with the actions on their own line below
  576 px).
- **Verdict:** Accept (move to the bug list)
- **Confidence:** High

### DA-42. VIS-11: compact message header (dropped by the lead without comment)
- **Assessment:** I agree with dropping it as a change. The tension it raises should be recorded.
- **Evidence or reasoning:**
  - Relaying the header as a left-aligned definition list is a redesign of the app's strongest screen, with Medium
    confidence and no task failure shown.
  - Its observation (eight lines; on phones, no message text in the first screen) is real, and it directly
    conflicts with C3 and with A11Y-7's plain-text option, which both add header lines.
- **Potential unintended consequences:** adding C3's items with no limit grows the header further.
- **Alternative recommendation:** keep the header as is. Add C3's items to the existing summary line only, with no
  new lines. Revisit if the header grows again.
- **Verdict:** Reject (as a change); record it as an open disagreement
- **Confidence:** Medium

### DA-43. UXA-10: make `/patch/source/` a real sources index (and later `/copies/` addresses)
- **Assessment:** Overengineering for now.
- **Evidence or reasoning:**
  - The 302 to `coverage#sources` works, and the rows already live there.
  - A second page would duplicate coverage's table or move it.
  - `/patch/source/<key>/copies/` would add permanent addresses with no shown demand.
- **Potential unintended consequences:**
  - Two places to maintain source descriptions.
  - New permanent URLs that must then be kept forever.
- **Alternative recommendation:** C5 alone (descriptions on source pages). Revisit if the owner wants copies
  crawlable.
- **Verdict:** Reject (for now)
- **Confidence:** Medium

### DA-44. UXA-14: site search "More Patch History (n+)" opens a new tab, and "+" is always shown
- **Assessment:** The "+" part is a small objective defect (3 results read "3+"). The new tab is an evidence-based
  fix (it breaks Back, which J7 relies on).
- **Evidence or reasoning:** none beyond UXA-14's.
- **Potential unintended consequences:** none. The change is site chrome, in `static/js/search.js`.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low
- **Confidence:** High

### DA-45. PRD-10: citations quote the site title with "(2)"
- **Assessment:** I challenge it.
- **Evidence or reasoning:**
  - The citation cites the EQ Archives page ("Patch message dated …; EQ Archives"), and that page's title is
    "March 27, 2001 2:00 am (2)". Quoting a web page's own title is standard.
  - Dropping "(n)" makes two same-day messages' citations identical apart from the URL.
  - Quoting the raw header instead can produce long or garbled titles.
- **Potential unintended consequences:** ambiguous citations between same-day messages.
- **Alternative recommendation:** none. Leave it.
- **Verdict:** Reject (keep open for the owner)
- **Confidence:** Medium

### DA-46. PRD-17(a)(b): "where this text was first published hasn't been identified"; compare's "Source:"
- **Assessment:** Endorsed. Both are cheap label fixes, and (a) relates to the "earliest copy, not origin" accuracy
  work.
- **Evidence or reasoning:** the lead folded only part (c) into C20. Parts (a) and (b) were dropped.
- **Potential unintended consequences:** none. These are site labels.
- **Alternative recommendation:** none.
- **Verdict:** Accept, Low
- **Confidence:** Medium

### DA-47. FE-1: message page unbounded at wide viewports
- **Assessment:** Endorsed and promoted. It's hidden inside C10.
- **Evidence or reasoning:** FE-1 measured 126 characters per line at 1920 px and 175 at 2560 px in the plain-text
  reader.
- **Potential unintended consequences:** none at 1440 px and below.
- **Alternative recommendation:** cap `container-fluid` at about 1400 px on the message page (see DA-26).
- **Verdict:** Accept
- **Confidence:** Medium (I didn't re-measure)

### DA-48. A11Y-2 and FE-3: "regression of B23"
- **Assessment:** A wording point only.
- **Evidence or reasoning:** the overflowing tables are on pages and columns built after B23 (the new front page;
  the years index's fourth column, from 7c05b352). So these are new defects that B23's check didn't cover, rather
  than a broken fix.
- **Potential unintended consequences:** none.
- **Alternative recommendation:** FE-3's real point stands: add these pages to whatever check guards B23.
- **Verdict:** Accept (reworded)
- **Confidence:** High

### DA-49. UXA-12, PRD-6, HCI-5, FE-10: date-shaped queries
- **Assessment:** Endorsed as a hint, not a redirect.
- **Evidence or reasoning:** four reviewers observed `?q=1999-10-28` returning nothing. The slug format is in every
  address on the site.
- **Potential unintended consequences:** UXA-12's redirect option sends a query away from what was typed, which
  hides text matches.
- **Alternative recommendation:** show "Go to October 28, 1999 on the 1999 page" above the results (see DA-18).
- **Verdict:** Modify
- **Confidence:** High

---

## Areas needing real user research or validation

- **Mobile share.** Several phone items (C12 form folding, C8 touch ranges, A11Y-9) rest on "the audience is mostly
  at a desk", or its opposite, with no data. Check production access logs for the share of phone user agents on
  `/patch/` pages.
- **How researchers read search results.** Do they use Ctrl-F across a full result list? Would they miss the Cards
  view? Ask two or three emulator developers and historians (TAKP and P99 communities) to find "every Feign Death
  change in time order", and watch: do they sort, scroll, Ctrl-F or export? This decides paging (C1) and the card
  toggle.
- **Screen-reader behaviour.** A11Y-5, A11Y-6, A11Y-8, A11Y-11 and A11Y-12 are reasoned from markup. Round 1 asked
  for NVDA/Firefox and VoiceOver/Safari before more work, and it hasn't happened. Run it on a message page (with
  line selection), a year page and the search window.
- **Date-basis evidence (PRD-5).** Ask the owner whether the reasons for the 18 known bases are recorded. If they
  are, showing them is cheap and fits the rule. If not, the bases themselves may need review.
- **Production caching and compression (FE-9).** Run `curl -sI -H 'Accept-Encoding: br,gzip'` on production before
  touching CSRF, and audit who reads `<meta name="csrf-token">`.
- **Column alignment (C21).** Ask the owner whether the shift bothers them. If so, prototype fixed widths on all 29
  year pages and Bug Fixes and compare row heights before adopting.
- **Whether anyone uses the Formatted tab.** Server logs can't see tab clicks. A day of logging tab switches would
  settle the deferred decision with evidence.

## Disagreements that should stay open for the owner

- **Paging search results.**
  - *For* (UXA-2, FE-2, HCI-10): 1.4–2.4 MB pages, slow on phones.
  - *Against* (DA-17): rendering once halves the page (78 KB gzipped for 548 results). Paging breaks Ctrl-F and
    printing, and the panel accepts 682-row fixed lists on one page.
- **Cards view: keep as an option or drop.**
  - *Drop* (FE-2): one markup, no toggle state problems.
  - *Keep* (VIS-6): a List default, but cards as an alternative.
- **Header length versus header content.**
  - *More in the summary line* (C3: versions, linked messages, a source link).
  - *Fewer header lines* (VIS-11: eight centred lines already; no text in the first phone screen).
  - Both are right about their part. The owner decides how much the header carries.
- **Next/Previous across collections.**
  - *Combined* (HCI-7): follow the year page's order.
  - *Collection-bound but labelled* (UXA-6, PRD-8): consistent with the sidebar.
- **"Hide context" counts.**
  - *Recompute* (HCI-11, A11Y-14: "(3 of 10)").
  - *Leave the server's counts, add a status line* (FE-11, DA-25).
- **Folding the search form on phones.**
  - *Results page only* (UXA-15).
  - *Front page too* (PRD-15, FE-6, HCI-13).
- **Search default collection.**
  - Round 1 kept "Patch history".
  - UXA-3 notes that every fixed list shows both. The context hint (C2) reduces the cost either way.
- **Citation title "(2)" (PRD-10).**
  - *Drop it* (it's not in the original).
  - *Keep it* (it's the cited page's title, and it disambiguates).
- **Formatted tab keep or retire** (deferred). The evidence is in C11. Retiring costs nothing found; keeping costs
  only tab order and a no-JavaScript fix.
- **Bare-date address `/patch/view/YYYY-MM-DD` as a 302 to the year anchor** (PRD-7, optional). It's convenient,
  but it invites citing a non-identity address.

## Classification of each consolidated item

| Item | Classification | Note |
|---|---|---|
| B1 | Objective defect | owner-reported; fix needs the stylesheet include |
| B2 | Objective defect | rule violation; 1 message on dev copy; pointer fix |
| B3 | Objective defect | wider than reported (repeats across ranges) |
| B4 | Objective defect | |
| B5 | Objective defect | Low (information is redundant) |
| B6 | Objective defect | Low–Medium |
| B7 | Objective defect | add VIS-5 |
| B8 | Objective defect | fix must remove the stacked offsets |
| B9 | Objective defect | |
| B10 | Objective defect | Low |
| B11 | Objective defect | Low |
| B12 | Evidence-supported improvement | not a defect; site chrome |
| B13 | Objective defect (blank query) / evidence-supported improvement (reversed range) | invalid dates aren't reachable from the form |
| B14 | Objective defect | add `?tag=nonexistent` |
| B15 | Evidence-supported improvement | not a regression |
| B16 | Objective defect | reproduced |
| C1 | Evidence-supported improvement (sort, render once, list default) / subjective preference (paging, until measured) | |
| C2 | Evidence-supported improvement (context hint, date hint, counts) | reject carrying scope through the redirect |
| C3 | Evidence-supported improvement | low frequency today |
| C4 | Evidence-supported improvement (labels) / owner decision (collection model) | |
| C5 | Evidence-supported improvement | |
| C6 | Evidence-supported improvement | low value; "Download everything" exists |
| C7 | Evidence-supported improvement | |
| C8 | Objective defect (selection status, 4.1.3) / evidence-supported improvement (cite link, dagger gap) / subjective preference (touch gesture) | no `tabindex` on daggers |
| C9 | Evidence-supported improvement (label, pressed style, empty months) / subjective preference (persistence: reject) | |
| C10 | Subjective preference (beyond B1) | except the message-page width cap (evidence-supported) |
| C11 | Evidence-supported improvement (Plain Text first) | keep/retire is the owner's |
| C12 | Evidence-supported improvement (reader padding) / subjective preference (form folding, pending data) | |
| C13 | Needs validation (reasons) / subjective preference (rewording "posted"; reject) | HCI-15 risks false claims |
| C14 | Subjective preference | no other navbar item has an active state |
| C15 | Objective defect ("/", year bars, coverage ring, targets, tooltip hover) / evidence-supported improvement (rest) | screen-reader items unverified |
| C16 | Objective defect (caption wording) | heading change rejected |
| C17 | Evidence-supported improvement | one attribute |
| C18 | Subjective preference (sidebar bytes) / needs validation (CSRF) / evidence-supported improvement (vendor trim, low value) | |
| C19 | Evidence-supported improvement (front-page duplicate, VIS-10) / subjective preference (cross-page repetition) | |
| C20 | Objective defect (tooltip content) / subjective preference (blue toggle, dotted label) | |
| C21 | Objective defect (VIS-9 header alignment) / subjective preference (column alignment, which costs density) | |
| C22 | Evidence-supported improvement | fix must be no-JavaScript only |
