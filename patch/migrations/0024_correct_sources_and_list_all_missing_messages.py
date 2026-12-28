"""
Correct and extend what 0022 recorded about where patch messages came from, and list every message known to be
missing.

The beta messages from July to October 1998 come from the Beta 3 CD's revision.txt and eqnews.txt, and the English
beta messages from January 1999 from the Phase 4 beta CD's eqnews.txt, as Dolalin's eq-archives and the patcheq
repository's commit messages record. The messages from November 1998 to February 1999, and June 13, 1999, are
translated from Japanese fan sites, as eq-archives records. Three messages from 2000 are given the sources named in
patcheq's commit messages. September 24, 1999's text is on Allakhazam only as part of September 28's message, so
it loses the Allakhazam source 0022 gave it.

The known missing list is every entry in eq-archives whose text isn't on the site, compared with every message
rather than only those near the same date. Every entry on Allakhazam's pages is on the site.

A value is changed only if it is still what 0022 set (or empty), so anything edited by hand since is left alone.
"""
import datetime
import hashlib
import re

from django.db import migrations, transaction

DOLALIN_PATCHES = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt'
DOLALIN_BETA = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt'

# Address: (text fingerprint, source, the page or file, the language it was translated from)
SOURCES = {
    '1998-07-07-1': ('ea48f456fc09', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-07-2': ('56d4addf2d0a', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-13-1': ('e6058d57b6ee', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-15-1': ('3b814ef54773', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-16-1': ('bf71535f8027', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-17-1': ('453a4df4a2f7', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-17-2': ('7d0a5fbdad9e', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-20-1': ('275f437dfcba', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-22-1': ('eb5978493243', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-07-30-1': ('13f3948a4476', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-08-03-1': ('cc171efb6b3a', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-08-03-2': ('ad64bce721a3', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-08-04-1': ('bf548a37308c', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-08-04-2': ('f17a36917a2d', 'EverQuest Beta 3 CD, revision.txt', DOLALIN_BETA, ''),
    '1998-08-05-1': ('567787362441', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-08-06-1': ('5a1a01b38942', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-08-11-1': ('e975e809d021', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-08-22-1': ('81b116099024', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-08-31-1': ('f2c023f3d129', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-01-1': ('31379c99ccc0', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-04-1': ('04824b3410bd', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-08-1': ('aa3cb10789a5', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-15-1': ('ee7fc0e92ffa', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-28-1': ('b1f984442f9b', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-09-30-1': ('b40db79b0fd8', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-10-01-1': ('68e7d1e705ac', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-10-06-1': ('1444eed9b49b', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-10-17-1': ('2ad6b67ee942', 'EverQuest Beta 3 CD, eqnews.txt', DOLALIN_BETA, ''),
    '1998-11-04-1': ('6516ddace264', 'jcss.net', 'http://web.archive.org/web/20001005195341/http://www3.jcss.net/~rpg/eqi/news/98-11-1.htm', 'Japanese'),
    '1998-12-01-1': ('188bb0df2425', 'jcss.net', 'http://web.archive.org/web/20010312012904/http://www3.jcss.net/~rpg/eqi/news/98-12-1.htm', 'Japanese'),
    '1998-12-02-1': ('6e0a8eebf36f', 'jcss.net', 'http://web.archive.org/web/20010312012904/http://www3.jcss.net/~rpg/eqi/news/98-12-1.htm', 'Japanese'),
    '1998-12-03-1': ('9b3890aaedde', 'jcss.net', 'http://web.archive.org/web/20010312012904/http://www3.jcss.net/~rpg/eqi/news/98-12-1.htm', 'Japanese'),
    '1998-12-10-1': ('576746d4f235', 'jcss.net', 'http://web.archive.org/web/20010312012904/http://www3.jcss.net/~rpg/eqi/news/98-12-1.htm', 'Japanese'),
    '1998-12-11-1': ('6f1563492677', 'jcss.net', 'http://web.archive.org/web/20010312012904/http://www3.jcss.net/~rpg/eqi/news/98-12-1.htm', 'Japanese'),
    '1998-12-16-1': ('cd6afc89a0ed', 'jcss.net', 'http://web.archive.org/web/20001006000352/http://www3.jcss.net/~rpg/eqi/news/98-12-16.htm', 'Japanese'),
    '1998-12-31-1': ('1b068a262a69', 'jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese'),
    '1999-01-05-1': ('82c1611c65f4', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-05-2': ('9cfdef5a60d4', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-08-1': ('a7871677794b', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-09-1': ('b4042aa488a1', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-11-1': ('99c7e398ea1e', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-11-2': ('ed6f7cc57526', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-12-1': ('c6f8d07496d4', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-14-1': ('681a5b243e30', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-14-2': ('134027c4ba18', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-14-3': ('59a6915cac9d', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-18-1': ('13b0e9e5ab81', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-18-2': ('c9d65d73ea4e', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-20-1': ('1561f27431c7', 'EverQuest Phase 4 beta CD, eqnews.txt', DOLALIN_BETA, ''),
    '1999-01-28-1': ('cd859c11c182', 'jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese'),
    '1999-01-28-2': ('98a5f67f2ccd', 'jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese'),
    '1999-02-01-1': ('beacc7209719', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-02-01-2': ('df8b6b028ce7', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-02-03-1': ('d89e61bccc04', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-02-04-1': ('ef7ead029340', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-02-05-1': ('3326ee99013d', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-02-10-1': ('d078bb3f4e9d', 'jcss.net', 'http://web.archive.org/web/20010312011630/http://www3.jcss.net/~rpg/eqi/news/99-2-1.htm', 'Japanese'),
    '1999-06-13-1': ('8d730af775b1', 'big.or.jp', 'http://web.archive.org/web/20020812174059fw_/http://www4.big.or.jp/~kenzi/eq/old-06.html', 'Japanese'),
    '2000-01-20-1': ('9329762f5aac', 'Usenet: alt.games.everquest', 'https://groups.google.com/g/alt.games.everquest/c/JnDyJE1SdRs/m/GDyzC4OScIoJ', ''),
    '2000-01-28-1': ('1db2686b86d2', 'Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', ''),
    '2000-07-20-1': ('6eeb8653f92b', 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000720.html', ''),
}

# What 0022 set, by address: (source, page). A row still holding this is changed or cleared.
SET_BY_0022 = {
    '1998-07-07-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-07-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-13-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-15-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-16-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-17-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-17-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-20-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-22-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-30-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-03-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-03-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-04-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-04-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-05-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-06-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-11-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-22-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-31-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-01-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-04-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-08-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-15-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-28-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-30-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-01-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-06-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-17-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1998-12-31-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-05-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-05-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-08-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-09-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-11-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-11-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-12-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-3': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-18-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-18-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-20-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-28-1': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-28-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-02-01-2': ("Dolalin's eq-archives", DOLALIN_BETA),
    '1999-09-24-1': ('Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '2000-01-20-1': ("Dolalin's eq-archives", DOLALIN_PATCHES),
    '2000-01-28-1': ("Dolalin's eq-archives", DOLALIN_PATCHES),
}

# 0022's source for these turned out to be wrong, and nothing else is known
CLEAR = ['1999-09-24-1']

# Address, text fingerprint, the date given elsewhere, by whom, where, and what the sources say
DATE_CLAIMS = [
    ('1999-04-29-2', 'a87bc8207ced', '1999-04-27', 'patcheq', '',
     "patcheq's header for this message gives April 27. Allakhazam and Dolalin's eq-archives have the same text under April 29, and it reports the router upgrade that the April 28 message says was done that morning."),
    ('1999-05-19-1', '3d2b1ebc04a6', '1999-05-18', "Dolalin's eq-archives", DOLALIN_PATCHES,
     'eq-archives took it from eqtrade.com. The message says the servers update "tonight at Midnight PDT".'),
    ('1999-05-25-1', '892b895d0ffb', '1999-05-24', "Dolalin's eq-archives", DOLALIN_PATCHES,
     'eq-archives heads it "May 24th, 6:00pm" and took it from the everquest Yahoo group. The message says the servers come down "tonight at Midnight PDT".'),
    ('1999-06-08-1', '97e30a29f105', '1999-06-07', "Dolalin's eq-archives", DOLALIN_PATCHES,
     'eq-archives took it from Baldio, a Japanese site, whose page for it is named 19990607. The message says the servers come down "tonight at Midnight PDT".'),
    ('1999-06-13-1', '8d730af775b1', '1999-06-15', "Dolalin's eq-archives", DOLALIN_PATCHES,
     'eq-archives dates it June 15, a Tuesday. The message is headed 6/13/99 3:30 pm and says the servers come down Tuesday at 7:00 am.'),
    ('1999-07-27-1', '0f043743e9e6', '1999-07-26', "Dolalin's eq-archives", DOLALIN_PATCHES,
     'eq-archives heads it "July 26th, 8:30pm". The message says the servers come down "at 7:00 AM Pacific, tomorrow morning".'),
    ('1999-02-01-2', 'df8b6b028ce7', '1999-02-02', "Dolalin's eq-archives", DOLALIN_BETA,
     'eq-archives files it under February 2, 1999. The message inside is headed 2/1/99 5:30 pm.'),
    ('1999-09-24-1', 'a4a5cf13f517', '1999-09-28', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html',
     'Allakhazam and Dolalin\'s eq-archives have this text only as part of the longer September 28 message, and the September 26 message says the servers come down "Tuesday, September the 28th".'),
    ('2000-08-16-1', '935f0c9cb0f5', '2000-08-17', 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000817a.html',
     'Baldio, a Japanese site, names its page for this message 20000817a. Allakhazam heads it "August 16, 2000 7:00 am". Dolalin\'s eq-archives has it under both dates.'),
    ('2003-06-11-1', '6a5635227eb0', '2003-05-27', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html',
     'Allakhazam files this message under May 27, 2003. Dolalin\'s eq-archives heads it "May 27, 2003 (May 27 on Test; Live was June 11)".'),
]

# The notes 0022 gave its date claims, which are replaced by the notes above
NOTES_BY_0022 = {
    ('1999-05-19-1', '1999-05-18', "Dolalin's eq-archives"): 'Posted the evening before: the message says the servers update tonight at midnight Pacific.',
    ('1999-05-25-1', '1999-05-24', "Dolalin's eq-archives"): 'Posted the evening before: the message says the servers update tonight at midnight Pacific.',
    ('1999-06-08-1', '1999-06-07', "Dolalin's eq-archives"): 'Posted the evening before: the message says the servers update tonight at midnight Pacific.',
    ('1999-07-27-1', '1999-07-26', "Dolalin's eq-archives"): 'Posted the day before: the message says the servers come down at 7:00 AM Pacific tomorrow morning.',
    ('2000-08-16-1', '2000-08-17', 'Baldio'): 'Japan time: 7:00 AM Pacific on August 16 was already August 17 in Japan.',
    ('1999-04-29-2', '1999-04-27', 'patcheq'): "patcheq's header for this message gives April 27, but it includes the summary of the last two days that Allakhazam and Dolalin's eq-archives date April 29.",
}

# Where the date is known to be the day the change went live, or the day the message was posted: an archive says
# so, or the message says when the change happens and its header or another archive gives the day it was posted.
LIVE = [('1999-05-19-1', '3d2b1ebc04a6'), ('1999-05-25-1', '892b895d0ffb'), ('1999-06-08-1', '97e30a29f105'), ('1999-07-27-1', '0f043743e9e6'), ('2003-06-11-1', '6a5635227eb0')]
POSTED = [('1998-07-17-1', '453a4df4a2f7'), ('1999-01-18-1', '13b0e9e5ab81'), ('1999-04-12-1', 'a18d9d82e4b7'), ('1999-04-29-1', 'f81db9a33d77'), ('1999-05-03-1', '6f4964d92597'), ('1999-06-13-1', '8d730af775b1')]

# Messages in eq-archives that aren't on the site: (date or None, description, source, url, language, note)
KNOWN_MISSING = [
    (None, 'Welcome message for Phase 4 of the beta test, shown on the test server', "Dolalin's eq-archives", DOLALIN_BETA, '',
     'Undated. eq-archives places it at the start of Phase 4 of the beta, in February 1999.'),
    (None, 'Character restoration instructions for Phase 3.0 and 3.5 players', "Dolalin's eq-archives", DOLALIN_BETA, '',
     'Undated. eq-archives places it at the start of Phase 4 of the beta, in February 1999.'),
    ('1999-02-15', 'Patch: tutorial added (2/15/99 12:30am)', 'EverQuest release CD, eqnews.txt', DOLALIN_BETA, '',
     "English text from the release CD's eqnews.txt, as given in eq-archives. A Japanese copy is on jcss.net."),
    ('1999-02-16', 'Patch: server and zone stability fixes (2/16/99 11:40am)', "Dolalin's eq-archives", DOLALIN_BETA, '',
     ''),
    ('1999-02-18', 'Deadline for restoring Phase 3 characters (99/2/18 6:30 pm)', 'jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese',
     ''),
    ('1999-02-19', 'Notes for merchants (99/2/19 9:00 pm)', 'jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese',
     ''),
    ('1999-02-22', 'Patch server message: players removed from the beta', 'jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese',
     ''),
    ('1999-02-23', 'New patch on the test server', "Dolalin's eq-archives", DOLALIN_BETA, '',
     ''),
    ('1999-02-24', 'Patch: bug fixes (2/24/99 4:12 pm)', 'jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese',
     ''),
    ('1999-02-27', 'Patch for all servers, including the test server', 'jcss.net', 'http://web.archive.org/web/20010410221655/http://www3.jcss.net/~rpg/eqi/news/99-2-16.htm', 'Japanese',
     ''),
    ('1999-03-06', 'Test server bug fixes', 'jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese',
     ''),
    ('1999-03-08', 'Patch server message: latest fixes', 'jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese',
     ''),
    ('1999-03-09', 'Patch server message: the end of the Phase 4 beta', 'jcss.net', 'http://web.archive.org/web/20001006113622/http://www3.jcss.net/~rpg/eqi/news/99-3-1.htm', 'Japanese',
     ''),
    ('1999-03-11', 'Patch: sound and crash fixes', 'jcss.net', 'http://web.archive.org/web/20010312012332/http://www3.jcss.net/~rpg/eqi/news/99-3-15.htm', 'Japanese',
     ''),
    ('1999-04-20', 'Post by John Smedley about a corpse bug', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('1999-05-21', 'Developer comments on enchanter spell changes, part 1', 'jcss.net', 'http://web.archive.org/web/20010501063057/http://www3.jcss.net/~rpg/eqi/news/99-5-16.htm', 'Japanese',
     ''),
    ('1999-05-27', 'Developer comments on enchanter spell changes, part 2', "Mailing list archive in Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/mailing-lists/_EQ_Magic/html/159.html', '',
     'A Japanese copy is on jcss.net.'),
    ('1999-06-08', 'Status update on wizard bolt spells (6/8/99 6:30 pm)', 'big.or.jp', 'http://web.archive.org/web/20020812174059fw_/http://www4.big.or.jp/~kenzi/eq/old-06.html', 'Japanese',
     ''),
    ('1999-06-11', 'Update time moved from midnight to 7:00 AM PDT', 'EverQuest Taiwan', 'https://web.archive.org/web/20011206145013/http://www.everquest.com.tw/patch_199906.html', 'Chinese',
     ''),
    ('1999-07-07', 'Test server rules changed to test PvP teams', 'jcss.net', 'http://web.archive.org/web/20010312012034/http://www3.jcss.net/~rpg/eqi/news/99-7-1.htm', 'Japanese',
     ''),
    ('1999-07-16', 'Test server patch (July 16th, 5:00pm)', 'eqvault.ign.com', 'http://web.archive.org/web/20020206130950/eqvault.ign.com/archive/19990711.shtml', '',
     'Most of its text is repeated in the July 27, 1999 message. A Japanese copy is on jcss.net.'),
    ('1999-08-09', 'Update announced for 7 AM the next day (August 9th, 6:30pm)', 'tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '',
     'A Japanese copy is on jcss.net.'),
    ('1999-08-10', 'Box of Abu-Kar update (August 10th, 5:00pm)', 'tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '',
     'A Japanese translation is also in eq-archives.'),
    ('1999-08-26', 'Test server converted to a PvP-teams server', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '',
     ''),
    ('1999-09-14', 'Patch: trade skills and more', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '',
     ''),
    ('1999-10-20', 'Patch (10/20, 8:00 am)', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '',
     ''),
    ('1999-11-15', 'Announcement about a router problem stopping players connecting', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '',
     ''),
    ('2000-02-17', "Spell changes left out of the day's patch message", 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000217b.html', '',
     ''),
    ('2000-02-17', 'Addendum about the entrance to Paineel', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '',
     ''),
    ('2000-03-21', 'Update message (March 21st, 11:00am)', 'EverQuest Taiwan patch download', 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip', '',
     'In the eqnews.txt in the patch zip, as given in eq-archives.'),
    ('2000-03-22', 'News: the first Fiery Avenger (March 22nd, 7:00pm)', 'EverQuest Taiwan patch download', 'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip', '',
     'In the eqnews.txt in the patch zip, as given in eq-archives.'),
    ('2000-05-12', 'Newbie guards', 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000512.html', '',
     ''),
    ('2001-01-14', 'Letter to players ("Hello all")', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('2001-03-28', 'Combine button containers (March 28th, 1:30pm)', 'Sony EverQuest message boards', 'https://web.archive.org/web/20011228012911/http://boards.station.sony.com/ubb/everquest/Forum1/HTML/000002.html', '',
     ''),
    ('2001-06-29', 'Emergency patch', 'eq.castersrealm.com', 'http://web.archive.org/web/20010725175604/http://eq.castersrealm.com/viewarticle.asp?Article=3626', '',
     ''),
    ('2001-09-18', 'Melee changes on the test server (September 18th, 6:00pm)', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('2002-05-09', 'Cleanup patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     'The date may not be exact: eq-archives gives it as the date of the Usenet post the text was found in.'),
    ('2002-06-05', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('2002-09-06', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('2002-12-04', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
    ('2002-12-12', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     ''),
]

# 0022's list: (date, description, source). Rows still matching one are replaced by the list above.
KNOWN_MISSING_BY_0022 = [
    ('1999-08-10', 'Patch', 'tampabay.rr.com'),
    ('1999-09-14', 'Patch', 'eqic.net'),
    ('1999-10-20', 'Patch', 'eqic.net'),
    ('1999-11-15', 'Patch', 'eqic.net'),
    ('2000-03-21', 'Patch (headed "March 22nd, 7:00pm")', 'EverQuest Taiwan patch download'),
    ('2000-05-12', 'Patch: newbie guards', 'Baldio'),
    ('2001-01-14', 'Letter to players ("Hello all")', "Dolalin's eq-archives"),
    ('2001-06-29', 'Emergency patch', 'eq.castersrealm.com'),
    ('2002-05-09', 'Cleanup patch', "Dolalin's eq-archives"),
    ('2002-09-06', 'Patch', "Dolalin's eq-archives"),
    ('2002-12-04', 'Patch', "Dolalin's eq-archives"),
    ('2002-12-12', 'Patch', "Dolalin's eq-archives"),
]


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def correct(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    messages = {m.slug: m for m in PatchMessage.objects.all()}

    def matching(slug, fp):
        message = messages.get(slug)
        return message if message is not None and fingerprint(message.body_plaintext) == fp else None

    def untouched(message):
        return not message.source_name or (message.source_name, message.source_url) == SET_BY_0022.get(message.slug)

    with transaction.atomic():
        for slug, (fp, name, url, language) in SOURCES.items():
            message = matching(slug, fp)
            if message is not None and untouched(message) and not message.translated_from:
                message.source_name, message.source_url, message.translated_from = name, url, language
                message.save(update_fields=['source_name', 'source_url', 'translated_from'])
        for slug in CLEAR:
            message = messages.get(slug)
            if message is not None and message.source_name and untouched(message):
                message.source_name = message.source_url = ''
                message.save(update_fields=['source_name', 'source_url'])
        for slug, fp, day, name, url, note in DATE_CLAIMS:
            message = matching(slug, fp)
            if message is None:
                continue
            claim, created = PatchDateClaim.objects.get_or_create(
                patch_message=message, claimed_date=datetime.date.fromisoformat(day), source_name=name,
                defaults={'source_url': url, 'note': note})
            if not created and claim.note == NOTES_BY_0022.get((slug, day, name)):
                claim.note = note
                claim.save(update_fields=['note'])
        for basis, slugs in (('live', LIVE), ('posted', POSTED)):
            for slug, fp in slugs:
                message = matching(slug, fp)
                if message is not None and message.date_basis == 'unknown':
                    message.date_basis = basis
                    message.save(update_fields=['date_basis'])
        for day, description, name in KNOWN_MISSING_BY_0022:
            KnownMissingMessage.objects.filter(
                date=datetime.date.fromisoformat(day), description=description, source_name=name).delete()
        for day, description, name, url, language, note in KNOWN_MISSING:
            date = datetime.date.fromisoformat(day) if day else None
            if not KnownMissingMessage.objects.filter(date=date, description=description).exists():
                KnownMissingMessage.objects.create(date=date, description=description, source_name=name,
                                                   source_url=url, translated_from=language, note=note)


def remove_undated(apps, schema_editor):
    """Going back: 0023 makes the date required again, which fails while undated entries exist."""
    apps.get_model('patch', 'KnownMissingMessage').objects.filter(date__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0023_missing_messages_may_be_undated'),
    ]

    operations = [
        migrations.RunPython(correct, remove_undated),
    ]
