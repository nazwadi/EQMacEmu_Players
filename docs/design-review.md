# Design review: the EverQuest patch-history archive (round 2)

**Date:** December 31, 2026 · **Code reviewed:** commit 5802fee9 · **Previous round:** [round 1, December 30,
2026](design-review/round-1.md) (commit f47f22d1)
**Scope:** the patch app (`/patch/…`) and the site chrome a patch visitor sees (navbar, footer, home page). The patch
archive is one archive within EQ Archives; archive mode (hiding the other apps) was rejected in round 1 and isn't
re-proposed.
**Owner's brief for this round:** the interface is much better than in round 1, so change only what needs it; say
plainly when something works. The owner reported one problem: the `/patch/` front page is a different width from the
page you get after searching.

**Method.** The six round 1 specialists reviewed the running app again, independently and in parallel: a local review
server, headless Firefox at 1440×900, 768×1024, 390×844 and 320 px (JavaScript on and off), and read-only access to
the code. The lead verified their defect claims and consolidated them into a draft. A seventh reviewer, the **Devil's
Advocate**, then challenged that draft: its assumptions, proposed changes, overengineering, conventions, tradeoffs and
consensus. It worked independently and didn't change the specialists' reports. Its assessment is section 11, and its
verdicts appear beside the recommendations in sections 4, 6–8 and 10. Full reports are appendices in
[`docs/design-review/round-2/`](design-review/round-2/):

| Discipline | Prefix | Report | Findings |
|---|---|---|---|
| HCI / usability research | HCI- | [hci-researcher.md](design-review/round-2/hci-researcher.md) | 19 |
| UX architecture | UXA- | [ux-architect.md](design-review/round-2/ux-architect.md) | 15 |
| Visual / UI design | VIS- | [visual-designer.md](design-review/round-2/visual-designer.md) | 17 |
| Accessibility (WCAG 2.2 AA) | A11Y- | [accessibility-reviewer.md](design-review/round-2/accessibility-reviewer.md) | 17 |
| Product / end-user advocacy | PRD- | [product-advocate.md](design-review/round-2/product-advocate.md) | 20 |
| Frontend engineering | FE- | [frontend-reviewer.md](design-review/round-2/frontend-reviewer.md) | 15 |
| Critical review (Devil's Advocate) | DA- | [devils-advocate.md](design-review/round-2/devils-advocate.md) | 49 assessments |

All counts come from the **development copy** of the database (978 messages: patch history 932, context 46). They
haven't been checked against production.

**Three kinds of item,** kept apart throughout:
- **Objective defect:** something measurably wrong (a contrast ratio, a count that doesn't match, an inaccurate
  citation, a WCAG failure, a page that scrolls sideways).
- **Evidence-supported improvement:** a change the evidence favours, though nothing is broken.
- **Subjective preference:** a matter of taste or of the owner's priorities.

The specialists' own "Kind" labels (Defect, UX problem, Opportunity, Preference) are kept in section 3.

---

## 1. Executive summary

**Round 1's structural problems are fixed, and nothing fixed in round 1 has broken badly.** The `/patch/` front page
is now 78 KB (it was 2.3 MB) with 146 links. The year, topic and source lists work fully without JavaScript. Finding
what changed in a given month takes 3 clicks, and finding the October 28, 1999 patch takes 4. Line selection, the
citation box, context marking, the coverage heat map, the 1999 release line and the contrast throughout were endorsed
by every reviewer who looked at them. Under the owner's rule, these stay as they are.

**The owner's width problem is real and has a simple cause.** At 1440 px the front page is 1000 px wide (it uses the
listing pages' `listing-page` frame) and the results page is 1320 px (a plain Bootstrap container). The form moves
160 px left and grows by 320 px on the first search. The patch pages use five to seven widths in all.

**What remains falls into three groups:**
1. **Defects in features added since round 1** (line notes, the coverage page's links, the header summary, the
   counts tables). The most important is that a copied citation of noted lines leaves out the note, which can
   contradict the page. Section 4.1 lists 18 numbered bugs (16 objective defects, and two the Devil's Advocate reclassified as
   improvements). The owner approved all 18, and they're fixed (section 4.1).
2. **The search-results page is the one list still on the old design.** It has no oldest-first sort, a card grid
   unlike every other list, every result rendered twice, and pages up to 2.4 MB.
3. **Smaller wayfinding gaps:** the header summary doesn't mention other versions or linked messages; Previous and
   Next don't say where they go; source pages don't describe the source.

**The Devil's Advocate** accepted most of the bug list. It corrected three proposed fixes that would have caused new
problems (B8, C21, C22). It reclassified two bugs as improvements (B12, B15) and added three defects (B17, B18 and
the unknown-topic case of B14). It recommends against paging search results, against a site-wide design system and
against several other proposals, on the ground that the simpler fix is enough.

---

## 2. Overall UX/HCI assessment

**What works, and should be left alone.** The reviewers' "works well" lists agree on:
- the front page: short, fast, and pointing the right way (to the year index, topics and sources);
- the fixed listing pages: month headings, the release line, readable without JavaScript;
- line selection with its single tab stop, the copy-link button, and the citation box;
- context messages marked in text, not only colour;
- the coverage heat map;
- the gold focus ring (11:1) and overall contrast (every computed text pair passes);
- permanent addresses with 301 redirects, canonical links and a complete sitemap;
- hashed static file names;
- the Menuetto title font (the owner's choice).

**Where the friction is.** Two moments still cost users:
- **Citing a line.** A historian who selects noted lines and copies the citation gets text that can say less than
  the page does (B2, B3).
- **"When did X change?"** An emulator developer searching a spell name gets results newest first, as cards, with no
  way to read them in time order (C1).

**Consistency.** The search page differs from the lists in width, card style, sort order, default collection and
layout. Most of the cross-page inconsistencies in this round trace to that one page (UXA-1, FE-1).

**Note on consensus.** The Devil's Advocate points out that some agreement came from the brief rather than
independent discovery. All six reviewers measured the width problem because the brief asked them to. B2 and C3 were
found on example pages the brief named. Their frequency on the dev copy is low: of 28 pinned notes, only one
(1999-10-28-1, line 14) says the credited copy lacks a selected line. C3 applies to one linked pair and six version
pairs. They are real, but a count of agreeing reviewers isn't a measure of how often they occur.

---

## 3. Findings by specialist discipline

Status gives the consolidated item each finding belongs to (section 4). Every finding's evidence, location, user
impact and full recommendation is in its appendix. The bugs (B) are fixed; the design issues (C) await the owner's
choice.

### 3.1 HCI / usability research (HCI-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| HCI-1 | A copied citation of noted lines names a source that the page says lacks those lines | High | Defect | High | B2 |
| HCI-2 | The page changes width after a search, and the patch pages use five widths (owner's observation confirmed) | Medium | Defect | High | B1 |
| HCI-3 | Notes in the citation box lose their subject, and the same note can repeat | Medium | Defect | High | B3 |
| HCI-4 | Selecting lines gives no route to citing them, and on phones the range instruction can't be followed | Medium | UX problem | High | C8 |
| HCI-5 | Search works differently from the lists and dead-ends when the answer is in context | Medium | UX problem | High | C1, C2 |
| HCI-6 | A superseded first version gives no sign at the top that a fuller replacement exists | Medium | UX problem | High | C3 |
| HCI-7 | The message page's navigation follows a different model from the lists the reader came from | Medium | UX problem | High | C4 |
| HCI-8 | The evidence that settles a date sits at the bottom, while the date line says "isn't known" | Medium | Opportunity | Medium | C3 |
| HCI-9 | Source pages don't say what the source is, although the description exists | Medium | UX problem | High | C5 |
| HCI-10 | The search form ignores choices it shows, and one choice opens the 2 MB card wall | Medium | UX problem | High | C2 |
| HCI-11 | "Hide context" leaves stale counts, an empty month, an unchanged label, and isn't remembered | Low | UX problem | High | C9 |
| HCI-12 | Coverage cells and the month headings they link to give different counts | Low | UX problem | High | C16, B18 |
| HCI-13 | The browse structure starts below the fold on the front page | Low | UX problem | Medium | C19 |
| HCI-14 | The "posted" mark is invisible on the current message in the sidebar | Low | Defect | High | B5 |
| HCI-15 | "header says" covers a time but not a different date | Low | Opportunity | High | C13 |
| HCI-16 | The correction flow still loses the reader's place and lines | Low | UX problem | High | C17 |
| HCI-17 | The collection label looks like a link, and its tooltip explains other terms | Low | UX problem | Medium | C20 |
| HCI-18 | The Formatted tab comes first although no message opens on it (evidence for the deferred decision) | Low | Opportunity | High | C11 |
| HCI-19 | Columns move from month to month on a year page | Low | UX problem | High | C21 |

### 3.2 UX architecture (UXA-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| UXA-1 | The page changes width after a search: the results page is the one patch list built on the old shell | Medium | Defect | High | B1 |
| UXA-2 | Results can't be read in time order and aren't paged; the 2 MB all-messages page is back behind "Collection: Both" | High | UX problem | High | C1 |
| UXA-3 | Search defaults to patch history while every fixed list shows both collections, so scope changes silently between routes | Medium | UX problem | High | C2 |
| UXA-4 | Coverage's numbers lead to pages that show a different number | Medium | Defect | High | B4 |
| UXA-5 | The message header doesn't mention other versions, linked messages, or the source's page; they appear only at the bottom | Medium | UX problem | High | C3 |
| UXA-6 | Previous, Index and Next don't say where they go, and Next skips the other collection | Medium | UX problem | High | C4 |
| UXA-7 | Year, topic and source pages have no export, although the export endpoint already takes their filters | Medium | UX problem | High | C6 |
| UXA-8 | Source pages don't describe the source, link its site, or list its other copies, though the data exists | Medium | UX problem | High | C5 |
| UXA-9 | Topic and source pages run to hundreds of rows with no way to jump to a year | Medium | UX problem | High | C7 |
| UXA-10 | The listing families' root addresses behave three different ways | Low | Opportunity | Medium | DA-43 |
| UXA-11 | Several pages go by more than one name | Low | UX problem | High | C4 |
| UXA-12 | Date-shaped lookups still dead-end | Low | Opportunity | High | C2 |
| UXA-13 | The correction journey still returns the reader to the top of the message, with the form folded | Low | UX problem | High | C17 |
| UXA-14 | No "you are here" for the patch section, and the site search hands off in a new tab | Low | Defect | High | B12, C14 |
| UXA-15 | On phones, the front page and every results page start with about 1,200 px of form | Low | UX problem | High | C12 |

### 3.3 Visual / UI design (VIS-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| VIS-1 | The front page and the search page are different widths and surfaces, and so are four other page types (owner-reported, confirmed) | Medium | Defect | High | B1, C10 |
| VIS-2 | The "posted" / "went live" tag is invisible on the active sidebar item (1.02:1) | Medium | Defect | High | B5 |
| VIS-3 | Regression of B15: the new header summary's link is marked by colour alone | Medium | Defect | High | B6 |
| VIS-4 | Table columns jump sideways between consecutive tables on year, topic and source pages | Medium | Defect | High | C21 |
| VIS-5 | On phones, the search-results heading is squeezed into an 89 px column | Medium | Defect | High | B17 |
| VIS-6 | Search results are a four-column card wall, unlike every other list in the archive | Medium | UX problem | Medium | C1 |
| VIS-7 | The plain-text reader on phones is still 26 characters wide (18 at 320 px); still open from round 1 (C14) | Medium | UX problem | High | C12 |
| VIS-8 | The note dagger sits flush against the message text, so it reads as part of the original line | Low | UX problem | High | C8 |
| VIS-9 | Count tables put left-aligned headers over right-aligned numbers and spread four short columns across 940 px | Low | Defect | High | C21 |
| VIS-10 | Front-page card headings have an extra 24 px of top space | Low | Defect | High | C19 |
| VIS-11 | The message header is now eight centred lines before the text; still open from round 1 (C9) | Low | UX problem | Medium | DA-42 |
| VIS-12 | The 430-character collection definition is printed above the content on every search and listing page | Low | UX problem | Medium | C19 |
| VIS-13 | The heading of a filtered results page doesn't say what it shows | Low | UX problem | High | B15 |
| VIS-14 | Leftover off-palette blues on the message page | Low | Defect | High for the cite toggle; the badge colo | C20 |
| VIS-15 | Small type sizes and component variants have multiplied; still open from round 1 (C19, VIS-17) | Low | Opportunity | High | C10 |
| VIS-16 | The Formatted tab sits first although Plain Text is the open tab (evidence for the deferred decision) | Low | UX problem | High | C11 |
| VIS-17 | The navbar's "Patch Archive" item has no current-page state | Low | Opportunity | High | C14 |

### 3.4 Accessibility (A11Y-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| A11Y-1 | Moving focus backwards hides it under the sticky navbar | High | Defect | High | B8 |
| A11Y-2 | Three patch pages scroll sideways at 320 px, the new front page included | Medium | Defect | High | B7 |
| A11Y-3 | Under user text spacing, line numbers split into separate digits and print over each other | Medium | Defect | High | B16 |
| A11Y-4 | Regression: filtered result pages no longer say what they are filtered by | Medium | Defect | High | B15 |
| A11Y-5 | Line selection, which now changes the citation, is still silent to assistive technology | Medium | Defect (open since round 1) | Medium | C8 |
| A11Y-6 | The new note dagger can't be reached by keyboard, and the line's name doesn't mention its note | Medium | Defect (new feature) | High | C8 |
| A11Y-7 | The collection tooltip vanishes when the pointer moves onto it | Medium | Defect | High | C15, C20 |
| A11Y-8 | In the default Cards view, search results have no headings or list structure, and the view switch hides its state | Medium | Defect (partly open since round 1) | High | C15 |
| A11Y-9 | Home page year bars are 10 px wide targets | Medium | Defect (open since round 1) | High | C15 |
| A11Y-10 | "/" opens the site search from anywhere, including from a focused line number | Medium | Defect (open since round 1) | High | C15 |
| A11Y-11 | Site search window: invalid option roles, Home/End taken from the text field, low-contrast rotating placeholder | Low | Defect (partly open since round 1) | High for the code facts; Medium for how  | C15 |
| A11Y-12 | The message page's month sidebar: inverted headings, no landmark, and a clipped focus ring | Low | Defect (partly open since round 1) | High | C15 |
| A11Y-13 | Coverage grid focus ring is still white on gold cells | Low | Defect (open since round 1) | High | C15 |
| A11Y-14 | "Hide context" leaves counts out of date and says nothing | Low | UX problem (open since round 1) | High | C9 |
| A11Y-15 | Small targets: the copy-link button, and the front page's tightly stacked topic and source lists | Low | Defect (partly open since round 1) | Medium | C15 |
| A11Y-16 | Topic and source pages have up to 1,302 links and no way to jump by year | Low | Opportunity | High | C7 |
| A11Y-17 | The owner's width problem: confirmed, plus five more widths | Low | UX problem | High | B1 |

### 3.5 Product / end-user advocacy (PRD-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| PRD-1 | A citation of noted lines doesn't carry the note, and one note loses its subject | High | Defect | High | B2, B3 |
| PRD-2 | "When did X change?" still has no time order in search (still open from round 1) | High | UX problem | High | C1 |
| PRD-3 | The header summary leaves out the two relations that change what a reader can conclude | Medium | UX problem | High | C3 |
| PRD-4 | The home page and navbar search disagrees with the archive's own search | Medium | Defect | High | B12 |
| PRD-5 | A date basis is asserted without its reason, and "posted" means two things | Medium | UX problem | Medium | C13 |
| PRD-6 | Search dead ends: no hint when the answer is in context or the query is a date (still open) | Medium | UX problem | High | C2 |
| PRD-7 | Date-shaped addresses don't resolve, and one redirects to a 404 | Low | Defect | High | B14 |
| PRD-8 | Message navigation doesn't say where it goes (still open) | Low | UX problem | High | C4 |
| PRD-9 | Topic and source pages have year headings but no year jump row | Low | UX problem | High | C7 |
| PRD-10 | Citations quote a site label as the message's title | Low | UX problem | Medium | DA-45 |
| PRD-11 | The page width changes after a search (owner's observation confirmed), and there are five widths | Low | UX problem | High | B1 |
| PRD-12 | The day in the message date line is zero-padded | Low | Defect | High | B11 |
| PRD-13 | No export on the year, topic and source pages (still open) | Low | Opportunity | High | C6 |
| PRD-14 | The sidebar's machine-readable dates invent a midnight | Low | Defect | High | B10 |
| PRD-15 | On phones, the year index and results start well below the form (still open) | Low | UX problem | High | C12 |
| PRD-16 | Two different counts per source on the front page, unlabelled | Low | UX problem | High | C2 |
| PRD-17 | Terminology leftovers after the "Earliest copy found" rename | Low | UX problem | Medium | DA-46 |
| PRD-18 | Source pages don't say what the source is | Low | Opportunity | High | C5 |
| PRD-19 | Evidence on the deferred Formatted tab | Low | Opportunity | Medium | C11 |
| PRD-20 | Logging in to report a correction loses the reader's place (still open) | Low | UX problem | High | C17 |

### 3.6 Frontend engineering (FE-)

| ID | Finding | Severity | Kind | Confidence | Status |
|---|---|---|---|---|---|
| FE-1 | Patch pages use seven widths and two visual shells; the front page and the results page differ in width, card style and heading size | Medium | UX problem | High | B1, C10 |
| FE-2 | Search results have no paging and are rendered twice, so broad searches and empty refinements produce 1.4–2.5 MB pages | High | Defect | High | C1, B13 |
| FE-3 | Regression of B23: four pages scroll sideways at 320 px again | Medium | Defect | High | B7 |
| FE-4 | Without JavaScript, the sticky navbar with its forced-open menu covers half a phone screen and hides every anchor target; on desktop it misaligns the menu | Medium | Defect | High | B9 |
| FE-5 | Machine-readable dates in the message sidebar invent midnights (same class as B3) | Medium | Defect | High | B10 |
| FE-6 | On phones, results start 1.9 screens down; the full form is re-shown above every result list | Medium | UX problem | High | C12 |
| FE-7 | The message page's month sidebar is half of each page's bytes, and without JavaScript 11 of its 12 months are behind dead buttons | Low | Opportunity | High | C18 |
| FE-8 | Plain-text reader at 320 px is 16 characters wide (C14, still open) | Medium | UX problem | High | C12 |
| FE-9 | Anonymous pages still can't be cached: base.html puts a CSRF token on every page (C20, still open) | Low | Opportunity | Medium | C18 |
| FE-10 | Empty and error states don't say why (FE-16, still open) | Low | UX problem | High | B13, B14 |
| FE-11 | "Hide context" gives no visible feedback and leaves counts stale (C18, still open; now on three page types) | Low | UX problem | High | C9 |
| FE-12 | The Formatted tab is a dead control without JavaScript (evidence for the deferred decision) | Low | Opportunity | High | C11 |
| FE-13 | Inline CSS and JavaScript still define the patch components (C19, still open); this is the reason FE-1 and FE-3 happen | Low | Opportunity | High | C10 |
| FE-14 | Unused and duplicate vendor code on every patch page (C20, still open) | Low | Opportunity | High | C18 |
| FE-15 | Line links without JavaScript: single lines jump correctly but aren't marked; ranges don't move | Low | Opportunity | High | C22 |

---

## 4. Consolidated and deduplicated findings

### 4.1 Bugs (approved and fixed December 31, 2026)

The lead reproduced each bug by request, code reading or browser measurement, except where noted. "DA" is the Devil's
Advocate's verdict ([appendix](design-review/round-2/devils-advocate.md), DA-1 to DA-16 and DA-32, DA-41).

| Bug | Defect | Severity | Reported by | DA verdict | Classification | Status |
|---|---|---|---|---|---|---|
| B1 | Front page 1000 px wide, results page 1320 px at 1440 px; the form jumps on the first search (owner-reported) | Medium | HCI-2, UXA-1, VIS-1, A11Y-17, PRD-11, FE-1 | Accept, modified fix: `index.html` doesn't load `listing_style.html`, so adding the `listing-page` class alone does nothing; include the stylesheet too | Objective defect | Fixed |
| B2 | A copied citation of noted lines leaves out the line note, so it can credit a copy the note says lacks the line (1999-10-28-1, lines 13–15) | High | HCI-1, PRD-1 | Modify: append a short pointer ("see the archive's note on line 14"), not the note's text, which can run to 40-word quotations and URLs. Only 1 of 28 notes is affected on the dev copy | Objective defect (verified-accuracy rule) | Fixed |
| B3 | In the citation box, a copy's note doesn't name the copy ("Lacks the line…"), and the same note repeats | Medium | HCI-3, PRD-1 | Accept, widened: a note pinned to several ranges also repeats when a selection spans them (5 messages) | Objective defect | Fixed |
| B4 | Coverage page links open fewer messages than its counts (No source yet 132 → 131, Translated 31 → 28, Dolalin's 320 → 309); the links lack `scope=all` | Medium | UXA-4 | Accept | Objective defect | Fixed |
| B5 | The "posted"/"went live" tag is invisible on the highlighted sidebar item (#ccc on gold, 1.02:1) | Medium | VIS-2, HCI-14 | Accept, Low (the information is also elsewhere) | Objective defect | Fixed |
| B6 | The header summary's "Sources and notes" link is marked by colour alone (1.94:1 against the text; round 1's B15 again) | Medium | VIS-3 | Accept, Low–Medium | Objective defect | Fixed |
| B7 | `/patch/`, `/patch/year/`, `/patch/topics/` and search results scroll sideways at 320 px (344, 344, 384, 326 px wide; round 1's B23 again, from new tables) | Medium | A11Y-2, FE-3 | Accept (FE-3's fix) | Objective defect (WCAG 1.4.10) | Fixed |
| B8 | Tabbing backwards can hide the focused element under the sticky navbar (nothing sets `scroll-padding-top`) | High | A11Y-1 | Modify, Medium: the proposed `scroll-padding-top` adds to the existing `scroll-margin-top` rules (October 1999's heading would land at 192 px instead of 100); reduce those in the same change | Objective defect (WCAG 2.4.11) | Fixed |
| B9 | Without JavaScript, the menu is forced open inside the sticky navbar: 336 px of a 320 px phone screen, hiding every anchor target | Medium | FE-4 | Accept | Objective defect | Fixed |
| B10 | The sidebar's machine-readable dates add a midnight time the message never gave (`date:'c'`) | Medium | FE-5, PRD-14 | Accept, Low | Objective defect | Fixed |
| B11 | The message date line zero-pads the day ("November 03, 1999") | Low | PRD-12 | Accept, Low | Objective defect | Fixed |
| B12 | The navbar's site search matches messages with any one of the words typed (`NATURAL LANGUAGE MODE`), unlike the archive's search; "october 28 1999" returns 8 wrong messages | Medium | PRD-4 | Modify: an improvement, not a defect; worth doing by reusing the patch app's search | Evidence-supported improvement | Fixed |
| B13 | A space-only query returns the whole collection (932 cards) | Medium | FE-2, FE-10 | Modify, Low: invalid dates can't be typed into the form's date inputs, so only the blank query is reachable | Objective defect (blank query) | Fixed |
| B14 | A date-shaped address (`/patch/view/1999-10-28/`) and an unknown topic (`?tag=nonexistent`) each give a permanent redirect to a 404 | Low | PRD-7, FE-10 | Accept, with the topic case added | Objective defect | Fixed |
| B15 | Results pages filtered only by topic, source or copy are titled and headed just "Search results" | Medium | A11Y-4, VIS-13 | Modify: an improvement, Low, and not a regression; the "Searching only" line was removed on purpose when Topic and Source became visible selects | Evidence-supported improvement | Fixed |
| B16 | Under user text-spacing overrides, two-digit line numbers split and overlap (the gutter is exactly digits × 1ch) | Medium | A11Y-3 | Accept; reproduced by the DA (not by the lead). Try `white-space: nowrap` before widening the gutter | Objective defect (WCAG 1.4.12) | Fixed |
| B17 | On phones, the results heading is squeezed into an 89 px column, four lines tall | Medium | VIS-5 | Added by the DA (DA-41) | Objective defect | Fixed |
| B18 | The coverage page's caption says its cells count patch history, while its links now show both collections | Low | HCI-12 | Added by the DA (DA-32); the heading-count change HCI-12 also proposed is rejected | Objective defect | Fixed |

Not counted as a bug: "No patches found" appears twice in the results template, once in each view; only one view
shows at a time.

### 4.2 Design issues

| Issue | Summary | Contributing findings | DA verdict | Classification |
|---|---|---|---|---|
| C1 | Search results: no oldest-first sort; card grid unlike every other list; every result rendered twice (cards plus a hidden list); pages up to 2.4 MB; Collection "Both" with no words lists all 978 messages | UXA-2, HCI-5, PRD-2, FE-2, VIS-6 | Modify: add "Oldest first" (the default with no words); render once, as a list; for "Both" with no words, point to the year index; **no paging** until production measurements say it's needed | Improvement (sort, render once); preference (paging) |
| C2 | Search covers patch history by default while the fixed lists show both; an empty result gives no hint that context has matches; a date-shaped query finds nothing; source menu counts differ from the source pages | UXA-3, HCI-5, HCI-10, PRD-6, PRD-16, UXA-12 | Modify: add the "N more in context" hint and a "Go to October 28, 1999" line for date queries; drop the menu counts; keep the default scope (round 1's decision); don't carry Collection or Sort through the topic redirect | Improvement |
| C3 | The header summary doesn't mention other versions or linked messages; both appear only after the full text | UXA-5, HCI-6, HCI-8, PRD-3 | Accept: "· another version (Compare)" and "· referred to by / refers to N message(s)", shown only when they apply; nothing else | Improvement (1 linked pair, 6 version pairs) |
| C4 | Previous, Next and Index don't say where they go; they and the sidebar follow one collection | UXA-6, HCI-7, PRD-8, UXA-11 | Modify: label with dates; fix "Index" one way, not two; the collection model is the owner's call | Improvement; owner decision |
| C5 | Source pages don't show the source's description and home link, which the data already holds | UXA-8, HCI-9, PRD-18 | Accept | Improvement |
| C6 | Year, topic and source pages have no export links, though the export accepts their filters | UXA-7, PRD-13 | Accept, Low ("Download everything" already exists) | Improvement |
| C7 | Long topic and source pages (Bug Fixes: 682 rows) have no year jump row | UXA-9, A11Y-16, PRD-9 | Accept | Improvement |
| C8 | Line selection: no route from a selection to the citation box; Shift ranges impossible on touch; selection silent to screen readers; the note dagger isn't keyboard-reachable and touches the text | HCI-4, A11Y-5, A11Y-6, VIS-8 | Modify: announce the selection (a status message), add a cite link and a gap before the dagger; **no `tabindex` on daggers** (it breaks the single tab stop the panel praised); no touch gesture | Defect (4.1.3); improvement; preference (touch) |
| C9 | "Hide context": stale counts, empty month tables, unchanged label, no visible change, not remembered | HCI-11, A11Y-14, FE-11 | Modify: pressed style, label change, hide empty months, a status line; don't recompute counts or remember the state | Improvement; preference (persistence) |
| C10 | Page shell: five to seven widths, three backgrounds, several card styles, 15 font sizes, styles defined per template | VIS-1, VIS-15, FE-1, FE-13 | Reject beyond B1, except a width cap on the message page (126–175 characters per line at 1920 px and wider): Accept | Preference (except the cap) |
| C11 | The Formatted tab sits first though Plain Text opens; it's a dead button without JavaScript; 0 of 978 messages open on it | HCI-18, VIS-16, PRD-19, FE-12 | Accept the reorder; whether to keep the tab stays with the owner (deferred decision) | Improvement |
| C12 | Phones: the search form fills the first screen (first result at y=1573); the plain text is 16–26 characters wide | VIS-7, FE-6, FE-8, PRD-15, UXA-15 | Modify: reduce the reader's padding on phones; fold the form only when phone traffic is known | Improvement (padding); preference (folding) |
| C13 | Date basis: some known bases give no reason; "posted" also labels copies' timestamps; a header that gives a different date isn't mentioned | PRD-5, HCI-15 | Needs validation (are the reasons recorded?); reject the rewording of HCI-15, which risks stating things not proven | Needs validation |
| C14 | The navbar's "Patch Archive" item has no active state | VIS-17, UXA-14 | Reject for now: no other navbar item has one; a site-wide version is the owner's choice | Preference |
| C15 | Accessibility: the collection tooltip closes on hover (1.4.13); "/" opens search from anywhere (2.1.4); cards view lacks headings and list markup; home year bars 10 px wide on phones; search window roles; sidebar headings and landmark; coverage focus ring 1.58:1; small targets | A11Y-7–A11Y-13, A11Y-15 | Modify (split): the WCAG failures are defects; the screen-reader items are unverified | Defect (failures); improvement (rest) |
| C16 | Coverage cell counts (patch history) differ from the month headings they link to (both collections) | HCI-12 | Modify: fix the caption only (now B18) | Defect (caption) |
| C17 | Logging in to report a correction returns the reader to the top of the message | HCI-16, UXA-13, PRD-20 | Accept (set `next` to the correction page) | Improvement |
| C18 | Performance: the month sidebar is half a message page's bytes; a CSRF cookie on every page blocks caching; unused vendor code (Popper twice) | FE-7, FE-9, FE-14 | Validate the CSRF claim on production first; trim vendor code (Low); reject the sidebar change | Mixed |
| C19 | The collection definition repeats above every list; the front page's browse tables start below the first screen; extra space above front-page card headings | VIS-12, HCI-13, VIS-10 | Modify: remove the front page's duplicate and the extra space; keep the definition on listing pages | Improvement; preference |
| C20 | The collection label looks like a link; its tooltip text is the change-notice rule, not a definition; "Cite this message" is the only blue text | HCI-17, VIS-14, A11Y-7 | Modify: fix the tooltip's content (DA-37); the blue is the owner's preference; keep the label | Defect (content); preference (colour) |
| C21 | Listing columns shift between month tables (up to 192 px); count headers left-aligned over right-aligned numbers | VIS-4, HCI-19, VIS-9 | Needs validation for fixed widths: the proposed widths are about half the measured content, and widths that fit leave the title column about 170 px; Accept the header alignment | Defect (headers); preference (columns) |
| C22 | A single line link isn't highlighted without JavaScript | FE-15 | Modify: a plain `:target` rule leaves a stale highlight once JavaScript changes the selection; apply it only without JavaScript | Improvement |

Individual findings assessed separately by the DA: VIS-11 (a more compact message header; DA-42, reject as a change
and keep open), UXA-10 (a sources index page; DA-43, reject for now), UXA-14 (site search's "More Patch History (n+)"
opens a new tab and always shows "+"; DA-44, accept, Low), PRD-10 (citations quote the site's "(2)" in the title;
DA-45, keep open for the owner), PRD-17 (two terminology leftovers; DA-46, accept, Low).

---

## 5. Conflicting opinions and tradeoffs

Each disagreement is stated with both positions. The lead's recommendation follows.

1. **Paging search results.** *For* (UXA-2, FE-2, HCI-10): 1.4–2.4 MB pages, slow on phones. *Against* (DA-17):
   rendering once halves the page (`?q=fixed` goes from 1.42 MB to 698 KB, 78 KB gzipped). Paging breaks Ctrl-F and
   printing, and the panel accepts 682-row fixed lists on one page. **Recommendation:** render once first and
   measure on production; decide on paging afterwards.
   **Decided December 31, 2026: no paging for now.**
2. **Cards view: keep it as an option or drop it.** *Drop* (FE-2): one markup and no toggle problems. *Keep* (VIS-6):
   a list by default with cards as an alternative. **Recommendation:** owner's call; dropping is simpler.
   **Decided December 31, 2026: dropped.** Results are one list, with no layout toggle. The owner's guide for the
   interface: simple and calm, without too much to look at.
3. **Header length versus header content.** *More in the summary* (C3). *Fewer header lines* (VIS-11: eight centred
   lines already, and no text in the first phone screen). Both are right about their part. **Recommendation:** add
   C3's items only when they apply (seven messages), and leave the header otherwise.
   **Decided December 31, 2026: left as it is.**
4. **Next and Previous across collections.** *Combined* (HCI-7): follow the year page's order. *One collection but
   labelled* (UXA-6, PRD-8): consistent with the sidebar. **Recommendation:** label them now; the model is the
   owner's call.
   **Decided December 31, 2026: left as it is** (one collection, labelled with dates).
5. **"Hide context" counts.** *Recompute* (HCI-11, A11Y-14). *Keep the server's counts and add a status line* (FE-11,
   DA-25). **Recommendation:** the status line.
   **Decided December 31, 2026: left as it is.**
6. **Folding the search form on phones.** *Results page only* (UXA-15). *Front page too* (PRD-15, FE-6, HCI-13).
   **Recommendation:** wait for the phone share from production logs.
   **Decided December 31, 2026: left as it is** until the phone share is known.
7. **Search's default collection.** Round 1 kept "Patch history"; UXA-3 notes that every fixed list shows both.
   **Recommendation:** keep the default and add the context hint (C2), which removes most of the cost.
   **Decided December 31, 2026: left as it is** ("Patch history").
8. **The "(2)" in citation titles (PRD-10).** *Drop it* (it isn't in the original). *Keep it* (it's the cited page's
   title and tells versions apart). Owner's call.
   **Decided December 31, 2026: kept.**
9. **Formatted tab:** keep or retire (deferred). The evidence is in C11.
   **Decided December 31, 2026: retired.** A Formatted tab was built and reviewed, but the part that helped most
   was the overview, and that works on the text itself. So the page shows the text once, as published, with:
   - **A list of sections** above the text, for messages with three or more (426 on the dev copy). Each links to
     the line that heads its section (`#L14`); with JavaScript, a click scrolls there without selecting the line.
   - **Heading lines in bold gold:** asterisk lines, underlined lines and their rules, and short lines standing
     alone over their content. Only the colour and weight change; every character stays as written.
   - **The rules** are in `patch/sections.py`. Checked on the dev copy: every message's page renders, every
     section links to a marked heading line, and 3,000 random texts break nothing.
   - **Kept from the build:** `body_markdown` changes don't count as text corrections. The column stays, unshown.
10. **A bare-date address `/patch/view/YYYY-MM-DD` redirecting to the year page** (PRD-7, optional). Convenient, but
    it invites citing an address that isn't the message's identity. **Recommendation:** fix B14's 404 only.
    **Decided December 31, 2026: not added.**

**Weak or challenged evidence** (from DA's checks):
- The "consensus" on B1, B2 and C3 was partly produced by the brief (section 2).
- Three proposed fixes were wrong as written: B8's stacked offsets, C21's column widths, C22's stale highlight.
- B15 was called a regression; it was a deliberate change.
- B13's invalid-date half can't be reached from the form.
- A11Y's "works well" note that login returns to the correction page is wrong for the link readers actually use.
- Screen-reader findings (A11Y-5, -6, -8, -11, -12) are reasoned from markup, not tested with a screen reader.
- FE-9 (caching) rests on the dev server; production headers weren't checked.
- The report totals: 103 findings, not the 109 the lead's draft stated.

---

## 6. Prioritized recommendations

**Built December 31, 2026.** The owner approved the 26 recommendations that passed both the Devil's Advocate and the
lead's checks, and they're built:
- **Search (C1, C2):**
  - oldest first when there are no words (the order is sent only when the reader picks one);
  - results rendered once, as a list, with Cards kept as a layout of the same list until decision 2;
  - Collection "Both" with nothing else points to the year index;
  - "N more in context" on patch history searches;
  - a date typed as words points to its day on the year page;
  - no counts in the Source menu.
- **Message page:**
  - other versions and linked messages named under the date (C3);
  - Plain Text first (C11);
  - Previous and Next labelled with dates, and "Index" renamed "Patch Archive" (C4);
  - line selection announced, with a "Cite these lines" bar and a gap after the dagger (C8);
  - width capped at 1400 px (C10);
  - less padding on phones (C12; about 31 characters a line, up from 26);
  - login for corrections returns to the form (C17).
- **Listing pages:**
  - source descriptions (C5);
  - a year jump row on topic and source pages (C7);
  - CSV and JSON downloads on year, topic and source pages (C6);
  - "Hide context" relabels itself, hides months left empty and says how many are hidden (C9);
  - count headers aligned over their numbers (C21);
  - the front page's repeated definition and extra heading space removed (C19).
- **Accessibility (C15, C20):**
  - "/" opens search only when nothing has focus;
  - the collection label is a link to the definition instead of a tooltip;
  - year links under the home page chart;
  - a two-tone focus ring on the coverage grid.
- **Small fixes:**
  - the site search's "+" only at its limit, opening in the same tab;
  - "No source yet" wording;
  - compare's "Earliest copy found";
  - a linked line marked without JavaScript only;
  - Popper loaded once.

The decisions in section 5 remain open.


Bugs (section 4.1) came first and are fixed. Nothing below is decided yet; each item is a proposal for the
owner.

| Priority | Recommendation | Items | Kind | DA verdict |
|---|---|---|---|---|
| 1 | Fix the approved bugs, using the DA's corrected fixes for B1, B2, B8 and B16 | B1–B18 | Defects (B12, B15 improvements) | See 4.1 |
| 2 | Search: add "Oldest first" (default with no words), render results once as a list, point "Both, no words" to the year index | C1 | Improvement | Modify (no paging) |
| 3 | Add the "N more in context" hint and a date-query hint to empty or short results; drop the source menu counts | C2 | Improvement | Modify |
| 4 | Add "another version" and "referred to by / refers to" to the header summary, only when they apply | C3 | Improvement | Accept |
| 5 | Show each source's description and home link on its page | C5 | Improvement | Accept |
| 6 | Add the year jump row to topic and source pages | C7 | Improvement | Accept |
| 7 | Put Plain Text first in the tabs | C11 | Improvement | Accept |
| 8 | Label Previous and Next with dates; fix "Index" | C4 | Improvement | Modify |
| 9 | Line selection: a status message, a cite link, a gap before the dagger | C8 | Defect / improvement | Modify (no `tabindex`, no touch gesture) |
| 10 | Fix the WCAG failures in C15 ("/" shortcut, hover tooltip, year bars, coverage focus ring) and the tooltip's content | C15, C20 | Defects | Modify (split) |
| 11 | Cap the message page's width at wide screens; reduce the plain-text reader's padding on phones | C10, C12 | Improvement | Accept (cap); Modify (C12) |
| 12 | Login for corrections returns to the correction page | C17 | Improvement | Accept |
| 13 | Export links on year, topic and source pages | C6 | Improvement | Accept, Low |
| 14 | "Hide context": pressed style, label change, hide empty months, a status line | C9 | Improvement | Modify |
| 15 | Align the count headers | C21 (VIS-9) | Defect | Accept |

**Not recommended now** (DA rejected or wants validation first): paging (C1), a site-wide page shell and type scale
(C10, beyond the B1 fix and the message-page cap), fixed column widths (C21), remembering "Hide context" (C9), touch
range gestures (C8), carrying Collection and Sort through the topic redirect (C2), a sources index page (UXA-10), a
navbar active state (C14), rewording the date basis (C13), the month sidebar's bytes (C18), removing the collection
definition from listing pages (C19), changing the CSRF setup before checking production (C18).

---

## 7. Quick wins

Each is a one-line or few-line change. The bugs listed here are fixed.
- B1 (include `listing_style.html` and use `listing-page` in `index.html`).
- B5, B6, B10, B11, B13 (strip the query), B17.
- B4 (add `scope=all` to the coverage links) and B18 (the caption).
- C11 (tab order), C17 (`next`), C21's header alignment, C19's extra front-page space (VIS-10).
- UXA-14 (only show "+" when the limit is hit) and PRD-17's two terminology leftovers.

The DA notes that B8 *looks* like a one-line fix but isn't: the existing scroll margins must be reduced at the same
time and the landing positions re-measured.

---

## 8. Larger structural improvements

- **Search results rebuilt as a list** (C1): one rendering, oldest-first sort, the same row style as the listing
  tables, with the excerpt below each row. DA: accept, **without paging** until measured on production.
- **Search hints** (C2): context matches and date queries. DA: accept, but keep the default scope and the redirect.
- **A shared page shell** (C10). DA: **reject** beyond B1 and the message-page cap. Unifying seven widths, three
  backgrounds and 15 type sizes is a design-system project with no defect behind it; the owner has said the UI looks
  good.
- **Cross-collection navigation** (C4). Owner decision before any build.

---

## 9. Accessibility findings

By WCAG 2.2 criterion. "Unverified" means reasoned from markup: no screen reader was available, and headless Firefox
draws no focus rings.

| Criterion | Level | Finding | Item | Status |
|---|---|---|---|---|
| 1.3.1 Info and Relationships | A | Cards view has no headings or list markup (A11Y-8); sidebar heading order and landmark (A11Y-12) | C15, C1 | Open; resolved by C1's list if built |
| 1.4.3 Contrast (Minimum) | AA | Rotating search placeholder 3.63:1 (A11Y-11); "posted" tag 1.02:1 (B5) | C15, B5 | Fixed |
| 1.4.10 Reflow | AA | Four pages scroll sideways at 320 px (A11Y-2) | B7 | Fixed |
| 1.4.11 Non-text Contrast | AA | Coverage grid focus ring 1.58:1 on two colour levels (A11Y-13) | C15 | Open |
| 1.4.12 Text Spacing | AA | Line numbers overlap (A11Y-3) | B16 | Fixed |
| 1.4.13 Content on Hover or Focus | AA | The collection tooltip closes when the pointer moves onto it (A11Y-7) | C15, C20 | Open |
| 2.1.1 Keyboard | A | Note dagger unreachable by keyboard (A11Y-6); an indirect route exists | C8 | Open; DA: no `tabindex` |
| 2.1.4 Character Key Shortcuts | A | "/" opens the site search from anywhere (A11Y-10) | C15 | Open since round 1 |
| 2.2.2 Pause, Stop, Hide | A | Rotating placeholder (A11Y-11) | C15 | Open |
| 2.4.2 Page Titled / 2.4.6 Headings and Labels | A / AA | Filtered results titled "Search results" (A11Y-4) | B15 | Fixed |
| 2.4.7 Focus Visible | AA | Coverage ring (A11Y-13); clipped sidebar ring (A11Y-12) | C15 | Open; unverified rendering |
| 2.4.11 Focus Not Obscured (Minimum) | AA | Focus hidden under the sticky navbar (A11Y-1) | B8 | Fixed |
| 2.5.8 Target Size (Minimum) | AA | Home year bars 10 px wide on phones (A11Y-9); copy-link button and front-page lists marginal (A11Y-15) | C15 | Open |
| 4.1.2 Name, Role, Value | A | Search window option roles (A11Y-11); selection state and view toggle state not exposed (A11Y-5, A11Y-8) | C15, C8 | Open; unverified |
| 4.1.3 Status Messages | AA | Line selection silent (A11Y-5); "Hide context" silent (A11Y-14) | C8, C9 | Open; unverified |

**Not verified:** screen-reader announcements (A11Y-5, -6, -8, -11, -12) and focus ring rendering. Round 1 also asked
for an NVDA/Firefox and VoiceOver/Safari pass; it hasn't happened yet.

---

## 10. Suggested implementation roadmap

Each phase only after the owner approves it.

1. **Phase 1, bugs.** B1–B18, done December 31, 2026, using the DA's corrected fixes (B1 stylesheet include; B2 pointer, not
   note text; B8 scroll offsets reduced together; B16 `nowrap` first). Tests and a browser check at 1440, 390 and
   320 px.
2. **Phase 2, search.** C1 (oldest first, render once as a list) and C2 (hints). Measure page sizes on production
   afterwards; decide on paging then (DA: no paging now).
3. **Phase 3, small wayfinding items.** C3, C5, C7, C11, C4's labels, C17, C6.
4. **Phase 4, accessibility.** C15's WCAG failures, C8's status message, C9's feedback; then a real screen-reader
   pass.
5. **Later or never** (DA rejected or wants evidence first): paging, a shared page shell, fixed column widths, the
   navbar active state, CSRF changes, phone form folding.

---

## 11. Critical Review and Devil's Advocate Assessment

The Devil's Advocate assessed all 18 bugs, all 22 design issues and 10 individual findings (49 entries,
[appendix](design-review/round-2/devils-advocate.md)). It endorsed the panel's "works well" lists. The lead checked its
factual claims: `index.html` indeed doesn't include `listing_style.html`, `?tag=nonexistent` does give a 301 to a 404,
and the "Searching only" line was indeed removed on purpose in 5802fee9.

### 11.1 Recommendations that survived scrutiny
- **Bugs accepted as defects:** B1 (with the stylesheet include), B3 (widened), B4, B5, B6, B7, B9, B10, B11, B14
  (with the topic case), B16; B2 and B8 with modified fixes; B13's blank-query half; and the two it added, B17 and
  B18.
- **Design items accepted:** C3 (summary items when they apply), C5 (source descriptions), C7 (year jump row on topic
  and source pages), C11 (Plain Text first), C17 (`next` for corrections), C6 (exports, Low), the message-page width
  cap from C10, VIS-9 (header alignment), UXA-14 and PRD-17.
- **Its own short list under the owner's rule:** the trimmed bug list plus oldest-first sort, results rendered once
  as a list, the "N more in context" hint, the conditional summary items, the topic and source year row, source
  descriptions, Plain Text first, and phone padding for the plain-text reader.

### 11.2 Recommendations to modify, and why
| Item | Modification | Reason |
|---|---|---|
| B2 | Append a fixed pointer to the note, not its text | Notes can include URLs and 40-word quotations; a pointer is always true |
| B8 | Reduce the existing `scroll-margin-top` values in the same change | They stack: October 1999's heading would land at 192 px instead of 100, the release row at 288 instead of 196 (tested) |
| B12, B15 | Reclassify as improvements | Nothing is broken; B15 was a deliberate change |
| B13 | Strip the query only; ignore invalid dates beyond not crashing | The form's date inputs can't produce invalid dates |
| C1 | Sort, render once, list; no paging yet | Rendering once halves the page; paging breaks Ctrl-F and printing |
| C2 | Hints only; keep the default scope and the redirect | Round 1 decided the scope; the hint removes most of the cost |
| C4 | Labels now; collection model is the owner's call | Two positions with merit (section 5) |
| C8 | Status message, cite link, dagger gap; no `tabindex`, no touch gesture | `tabindex` breaks the praised single tab stop; no evidence for touch use |
| C9 | Pressed style, label, hide empty months, status line | Recomputing counts and remembering state is machinery for a minor control |
| C12 | Reader padding now; form folding when phone share is known | No data on phone use |
| C15 | Split failures from unverified items | The screen-reader items rest on markup only |
| C16 | Fix the caption (B18), not the headings | The caption is the false part |
| C19, C20 | Remove the front page's duplicate; fix the tooltip's content | Repetition on listing pages helps a reader arriving from search; the tooltip text is the wrong rule |
| C22 | No-JavaScript only | A plain `:target` rule leaves a stale highlight (tested) |

### 11.3 Recommendations rejected, and why
- **Paging search results** (for now): see 11.2, C1.
- **A site-wide page shell and type scale** (C10, beyond B1 and the cap): a large change with no defect behind it.
- **Fixed column widths** (C21): the proposed widths are about half the measured content; widths that fit leave the
  title column about 170 px. Needs a prototype on all 29 year pages first.
- **Navbar active state** (C14): no other navbar item has one.
- **Rewording "posted" and adding "header says <date>"** (C13, HCI-15): risks stating what isn't proven.
- **A sources index page** (UXA-10) and **a more compact header** (VIS-11, kept open as a disagreement).
- **Carrying Collection and Sort through the topic redirect** (C2).
- **Shrinking the month sidebar** (C18, FE-7).

### 11.4 Potential unintended consequences
- B8's padding, added alone, would push every month heading and line anchor about 90 px further down.
- C22's `:target` rule, added alone, would leave two lines highlighted after a reader changes the selection.
- Pasting note text into citations (B2) would put long quotations and URLs into a reader's bibliography.
- `tabindex` on daggers would add a tab stop for every noted line, undoing the single-stop line numbers.
- Fixed column widths would wrap dates and types, making rows taller and pages longer.
- Paging would stop Ctrl-F and printing from covering a whole result list.

### 11.5 Areas needing real user research or validation
- **Phone share:** production access logs for phone user agents on `/patch/` pages. Decides C12's folding, C8's
  touch ranges and A11Y-9's priority.
- **How researchers read results:** ask two or three emulator developers and historians to find "every Feign Death
  change in time order" and watch whether they sort, scroll, use Ctrl-F or export. Decides paging and the cards view.
- **Screen readers:** NVDA/Firefox and VoiceOver/Safari on a message page with line selection, a year page and the
  search window.
- **Date-basis reasons (PRD-5):** are the reasons for the 18 known bases recorded? If so, showing them is cheap.
- **Production caching and compression (FE-9):** check production headers before touching CSRF.
- **Column alignment (C21):** does the shift bother the owner? If so, prototype first.
- **The Formatted tab:** a day of logging tab switches would settle the deferred decision.

### 11.6 Important disagreements
Listed with both sides in section 5: paging; keeping cards; header length versus content (VIS-11 against C3);
Next/Previous across collections; "Hide context" counts; folding the phone form; the default search collection; the
"(2)" in citations; the Formatted tab; a bare-date address. The DA also disagrees with the lead's draft on B12 and
B15 (improvements, not defects), on B8's severity (Medium, not High), and on the count of agreeing reviewers as
evidence of frequency.

### 11.7 Classification
| Classification | Items |
|---|---|
| Objective defects | B1–B11, B13 (blank query), B14, B16, B17, B18; C8's selection status; C15's WCAG failures; C20's tooltip content; C21's header alignment |
| Evidence-supported improvements | B12, B15; C1 (sort, render once, list); C2; C3; C4's labels; C5; C6; C7; C9's feedback; C10's message-page cap; C11; C12's reader padding; C17; C19's front-page duplicate; C22 |
| Subjective preferences or owner decisions | Paging; the cards view; C10's shell beyond the cap; C14; C21's column widths; C9's persistence; C12's form folding; C20's blue toggle; PRD-10; VIS-11; C4's collection model; the Formatted tab |
| Needs validation first | C13's reasons; C18's CSRF and caching |
