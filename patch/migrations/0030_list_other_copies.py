"""
List the other known copies of each message's text after its source, and when eqtrade.com posted the messages
credited to it.

The copies come from comparing every message's text with Allakhazam's patch history pages, Dolalin's
eq-archives files, the Project 1999 wiki's Patch Notes and Beta Patch Notes pages, and eqtrade.com's 1999
news pages, and from the earlier copies the Project 1999 wiki cites (Japanese fan sites, Baldio, EQVault,
Usenet). A copy the wiki cites but that wasn't compared says so in its note. A copy with only part of the
text, or more of it, says so too.

Only messages whose text is unchanged get copies, and a copy already listed isn't added twice. Undoing this
removes exactly what it added.
"""
import hashlib
import re

from django.db import migrations

COPIES = {
    '1998-07-07-1': ('ea48f456fc09', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-07-2': ('56d4addf2d0a', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-13-1': ('e6058d57b6ee', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-15-1': ('3b814ef54773', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-16-1': ('bf71535f8027', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-17-1': ('453a4df4a2f7', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-17-2': ('7d0a5fbdad9e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-20-1': ('275f437dfcba', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-22-1': ('eb5978493243', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-07-30-1': ('13f3948a4476', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-03-1': ('cc171efb6b3a', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-03-2': ('ad64bce721a3', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-04-1': ('bf548a37308c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-04-2': ('f17a36917a2d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-05-1': ('567787362441', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-06-1': ('5a1a01b38942', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-11-1': ('e975e809d021', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-22-1': ('81b116099024', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-08-31-1': ('f2c023f3d129', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-01-1': ('31379c99ccc0', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-04-1': ('04824b3410bd', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-08-1': ('aa3cb10789a5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-15-1': ('ee7fc0e92ffa', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-28-1': ('b1f984442f9b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-09-30-1': ('b40db79b0fd8', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-10-01-1': ('68e7d1e705ac', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-10-06-1': ('1444eed9b49b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-10-17-1': ('2ad6b67ee942', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1998-12-31-1': ('1b068a262a69', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-05-1': ('82c1611c65f4', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-05-2': ('9cfdef5a60d4', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-08-1': ('a7871677794b', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-09-1': ('b4042aa488a1', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-11-1': ('99c7e398ea1e', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-11-2': ('ed6f7cc57526', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-12-1': ('c6f8d07496d4', [
        ('jcss.net', 'http://web.archive.org/web/20010312012606/http://www3.jcss.net/~rpg/eqi/news/99-1-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-14-1': ('681a5b243e30', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-14-2': ('134027c4ba18', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-14-3': ('59a6915cac9d', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-18-1': ('13b0e9e5ab81', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-18-2': ('c9d65d73ea4e', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-20-1': ('1561f27431c7', [
        ('jcss.net', 'http://web.archive.org/web/20010312012708/http://www3.jcss.net/~rpg/eqi/news/99-1-16', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-28-1': ('cd859c11c182', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-01-28-2': ('98a5f67f2ccd', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-02-01-2': ('df8b6b028ce7', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Beta_Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt', '', '', ''),
    ]),
    '1999-03-16-1': ('ae86ed2b3e4d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-06-1': ('0dedbd297195', [
        ('jcss.net', 'http://web.archive.org/web/20010312012253/http://www3.jcss.net/~rpg/eqi/news/99-4-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-06-2': ('227a33bb656e', [
        ('eqtrade.com', 'http://web.archive.org/web/20001205225700/http://www.eqtrade.com/cgi/news.pl?id=19', '', 'April 6, 1999 at 18:48 CST', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-04-12-1': ('a18d9d82e4b7', [
        ('big.or.jp', 'https://web.archive.org/web/20020615112048fw_/http://www4.big.or.jp/~kenzi/eq/old-04.html', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-14-1': ('a3afffebdd07', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-15-1': ('9691b7f5349f', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-28-1': ('e7b3e7113ff5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-04-28-2': ('a87bc8207ced', [
        ('Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html', '', '', 'Has only the part from "Here\'s a summary" on.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', 'Has only the part from "Here\'s a summary" on.'),
    ]),
    '1999-04-29-1': ('f81db9a33d77', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-05-03-1': ('6f4964d92597', [
        ('jcss.net', 'http://web.archive.org/web/20010501063057/http://www3.jcss.net/~rpg/eqi/news/99-5-1.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-05-04-1': ('79b6fd2f330e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '1999-05-19-1': ('3d2b1ebc04a6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-05-25-1': ('892b895d0ffb', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206033300/http://www.eqtrade.com/cgi/news.pl?id=7', '', 'May 25, 1999 at 09:32 CST', ''),
        ('angelfire.com', 'http://web.archive.org/web/20201006101158/http://www.angelfire.com/va/AKnights/maynews.html', '', '', 'Another version of the text, cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-06-08-1': ('97e30a29f105', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206030200/http://www.eqtrade.com/cgi/news.pl?id=6', '', 'June 8, 1999 at 07:11 CST', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-06-27-1': ('a258378ea164', [
        ('jcss.net', 'http://web.archive.org/web/20001006103908/http://www3.jcss.net/~rpg/eqi/news/99-6-16.htm', 'Japanese', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-07-13-1': ('d21973e355f8', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206030200/http://www.eqtrade.com/cgi/news.pl?id=6', '', 'July 13, 1999 at 02:44 CST', ''),
        ('eqvault.ign.com', 'http://web.archive.org/web/20020206130950/http://eqvault.ign.com/archive/19990711.shtml', '', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-07-27-1': ('0f043743e9e6', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206022800/http://www.eqtrade.com/cgi/news.pl?id=5', '', 'July 27, 1999 at 04:21 CST', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-08-31-1': ('95bf8b56333a', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206015200/http://www.eqtrade.com/cgi/news.pl?id=4', '', 'August 31, 1999 at 17:07 CST', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-09-13-1': ('3d4a2c9ad89f', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-09-22-1': ('6d36dbad22aa', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-09-24-1': ('a4a5cf13f517', [
        ('Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-09-28-1': ('b933b8da9c63', [
        ('eqtrade.com', 'http://web.archive.org/web/20001206000800/http://www.eqtrade.com/cgi/news.pl?id=2', '', 'September 29, 1999 at 06:41 CST', ''),
        ('Usenet: alt.games.everquest', 'https://groups.google.com/d/msg/alt.games.everquest/cDPw7CoNcNE/v9d3Q_a5T9cJ', '', '', 'Cited by the Project 1999 wiki.'),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-10-13-1': ('4538e11cac50', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-10-28-1': ('fb7c7f1e1c12', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-11-01-1': ('ce33e4d936a3', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-11-03-1': ('a6e2accc6b21', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-12-01-1': ('cec67836f86f', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-12-08-1': ('d2b4b5aefdc4', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-12-14-1': ('711994ff128d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '1999-12-21-1': ('884d2368bbf6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-01-20-1': ('9329762f5aac', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-01-28-1': ('1db2686b86d2', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-02-03-1': ('252d96687660', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-02-17-1': ('044ec32b92f6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-02-23-1': ('64657f6162b0', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-03-29-1': ('ab7869684ef7', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-10-1': ('bf526e28a4f3', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-17-1': ('678107d17438', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-19-1': ('5f9d85f78761', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-21-1': ('ab9e8be40b8c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-24-1': ('2fa28a2af8ef', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-27-1': ('5fbe5ca811f5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-04-28-1': ('9780da815db0', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-05-16-1': ('f4158a6e96af', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-05-25-1': ('db8e9eb196c6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-06-06-1': ('dc63e004d442', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-06-15-1': ('ebdf324d463a', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-06-22-1': ('e224124b76ee', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-06-29-1': ('c2cd6992724e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-07-12-1': ('f323d5aec724', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-07-19-1': ('03388c0b0803', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-07-20-1': ('6eeb8653f92b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
    ]),
    '2000-07-26-1': ('0c9572ffbbb5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-01-1': ('4a19076e07ea', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-09-1': ('8837532a8333', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-09-2': ('f656fbc34013', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-16-1': ('935f0c9cb0f5', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20000817a.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-23-1': ('3135f5b89211', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-08-30-1': ('4886b37fb293', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-09-12-1': ('716fe0e4c30d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-09-19-1': ('f87e68d00848', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-09-28-1': ('131ec557c1e8', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-10-03-1': ('1480d91bae2d', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20001003.html', '', '', "Has more than the site's text: a Guide Program notice and the server split to Drinal."),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-10-13-1': ('43db39350ab9', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-11-15-1': ('4c3f69af7be6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-11-16-1': ('6a7ddd66427c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-11-21-1': ('34fbc72dad0f', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20001121.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-11-29-1': ('fe9a586ddf58', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20001129.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-01-1': ('c66f8004d4df', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-06-1': ('304677cdd27e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-07-1': ('c37785ceb89f', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20001207.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-08-1': ('b4718ef2adba', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-12-1': ('f804c3cdc9ec', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-16-1': ('0dea25d7ded1', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2000-12-19-1': ('46a49e7bab02', [
        ('Baldio', 'http://www.tski.co.jp/baldio/patch/20001219.html', '', '', ''),
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-01-09-1': ('3dd36a9a6df5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-01-17-1': ('2da09a6b4798', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-01-24-1': ('252780e82d92', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-01-31-1': ('f20afbb7490e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-02-21-1': ('e6f18a5d4370', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-03-06-1': ('3df1ee41d648', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-03-09-1': ('1a3640a16b42', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-03-14-1': ('72ce6592bd1e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-03-27-1': ('bcb19edd17b0', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-04-04-1': ('5b25bb4ceed4', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-04-04-2': ('e9349586a098', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-04-17-1': ('2e42258b56e5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-04-18-1': ('0b4d6141bbc9', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-08-1': ('27a6893fca69', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-08-2': ('85cef722d56c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-14-1': ('c30c265d82a5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-22-1': ('c936ea803cdb', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-30-1': ('79bd5261fd0c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-05-31-1': ('2c21a3388f40', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-06-04-1': ('b2585cd0af72', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-06-27-1': ('756f4118be73', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-07-10-1': ('bbb8e01e381e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-07-24-1': ('91a69a3839e6', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-08-15-1': ('642d499ec69d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-08-22-1': ('e669033d71a2', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-08-29-1': ('669ab503c0c5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-11-1': ('7f60e5c2e550', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-11-2': ('83e2f3a53f41', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-13-1': ('2905d614ef50', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-25-1': ('f111b1eedb0d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-09-30-1': ('7cb746cd573d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-10-05-1': ('c1231ff0c9c2', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-10-08-1': ('09ed554ac38e', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-10-31-1': ('a340c58b1bf8', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-11-07-1': ('80ca053aae55', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-11-08-1': ('5dcea58827cf', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-11-28-1': ('7419effd8601', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-03-1': ('e5151df0f14b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-04-1': ('facff4a046b0', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-06-1': ('ad8007e7cc79', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-07-1': ('3a54c84b7e00', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-10-1': ('6b1a1942539b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-11-1': ('dffd64c16622', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-12-1': ('63628e2ac22b', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-13-1': ('e6210ad263f1', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-14-1': ('00241ffe8ccb', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-18-1': ('8417ddb52e39', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-20-1': ('34af76903961', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2001-12-28-1': ('9d508e5297f2', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-01-08-1': ('af810c00a7eb', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-01-17-1': ('32ff100c0383', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-01-23-1': ('17f22277377c', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-02-01-1': ('1746cbfe62c5', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-02-13-1': ('da9b4582284f', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-02-17-1': ('6102e077193d', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-02-25-1': ('cc101b0a3dd4', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-03-07-1': ('c88684b01b9f', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-03-19-1': ('06ce2b105db1', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-03-21-1': ('150c4002ee82', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-04-05-1': ('659c41577912', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-04-09-1': ('4e77ac5db0d7', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-04-23-1': ('8793708a1897', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-05-08-1': ('a516014bcece', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-05-10-1': ('1d573e8be340', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-06-06-1': ('56f46c292619', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-06-12-1': ('852f0048572b', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-06-12-2': ('ecf861c71716', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-07-24-1': ('8e054c8439d1', [
        ('Project 1999 wiki', 'https://wiki.project1999.com/Patch_Notes', '', '', ''),
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-07-27-1': ('85dec5c2eff8', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-08-14-1': ('42227fbccc48', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-09-04-1': ('21a4cc188b75', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-09-26-1': ('ebc05f5b19ca', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-09-27-1': ('d803457fa3f7', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-10-16-1': ('f6f80625d44d', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-10-17-1': ('4ac50fb2afde', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-10-21-1': ('9f26b4af2d38', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-10-23-1': ('fa2acb4903da', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-10-25-1': ('8bbea841c5eb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-11-05-1': ('1b943851cabd', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-11-14-1': ('ad48ceaa53ed', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2002-12-19-1': ('5405dc7bcad6', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-01-09-1': ('bf0b51537e5a', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-01-15-1': ('4006a69bb656', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-01-28-1': ('716c948b1418', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-01-29-1': ('c796b3769a56', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-02-04-1': ('820f1ff31783', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-02-06-1': ('b4cc62a3d0ae', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-02-24-1': ('7509e9b10909', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-02-26-1': ('81067e997218', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-03-13-1': ('a3b68179c42e', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-04-08-1': ('8f7d6dc05b59', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-04-11-1': ('a4cd404d13d2', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-04-14-1': ('048abaac9eb5', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-04-23-1': ('922b2f316f62', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-04-30-1': ('9f9864542f1c', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-05-14-1': ('8a6171fb9568', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-05-22-1': ('83f88012d5eb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-05-27-1': ('8a05b5116950', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-06-02-1': ('b4111b566fdb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-06-11-1': ('6a5635227eb0', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-06-17-1': ('4b8b742671c3', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-06-24-1': ('6e3151e461bd', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-07-01-1': ('6b104bc8cc83', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-07-10-1': ('814df2fb59f7', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-06-1': ('2edf19de3cba', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-06-2': ('2d85be0131d3', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-07-1': ('3e1a9c816996', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-07-2': ('7bb94115cdbc', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-19-1': ('b7a3f5b209bb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-26-1': ('a159ca4087f0', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-08-28-1': ('cbc08cf1d26b', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-09-09-1': ('939d1ebe8552', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-10-09-1': ('a6e0ac70c7ac', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-11-05-1': ('02075e0fbbeb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-12-18-1': ('ec17348b9c8b', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-12-19-1': ('b44b318f55ae', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2003-12-23-1': ('dbdd3b274723', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-01-22-1': ('08c0b839ad0e', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-01-30-1': ('6845155bf724', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-02-03-1': ('3bf6ef48b19a', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-02-10-1': ('d3894765e033', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-02-11-1': ('702522fce2e8', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-02-12-1': ('ee4ab832ecba', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-02-18-1': ('82ae2a30a33b', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-03-10-1': ('9a51b5832eba', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-03-16-1': ('726a21e6d235', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-03-23-1': ('b96d216002e6', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-03-25-1': ('435d59f0ba21', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-04-13-1': ('1bca010310cd', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-04-14-1': ('51d5fb298201', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-04-21-1': ('90c9e7efbe6f', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-04-28-1': ('cf4af582965f', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-05-05-1': ('ada0f54f744f', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-05-12-1': ('40b1954ca270', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-05-27-1': ('51660bdc820a', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-06-02-1': ('717e1257d3df', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-06-16-1': ('70c705aa9c84', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-06-30-1': ('04fe3af3428b', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-07-14-1': ('3950580cdb27', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-07-15-1': ('241cba01ff8a', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-08-11-1': ('813c7bb8b328', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-09-14-1': ('b48f4ca4edea', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-09-23-1': ('67fce243ea9c', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-10-13-1': ('731b62e89f57', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-10-25-1': ('c71ef825bff5', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-12-15-1': ('61044377de51', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2004-12-17-1': ('8cf3a28bc32e', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-01-26-1': ('4beb1302a6bd', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-02-15-1': ('cf1fbfe2ffad', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-03-03-1': ('e992345da988', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-03-16-1': ('5160adbb3135', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-03-17-1': ('991347552104', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-04-12-1': ('aa312cc9cdba', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-04-20-1': ('b321e65c22fb', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-05-11-1': ('829111272127', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-05-18-1': ('40dc8b0d3f7a', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-06-29-1': ('262f189fc59e', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-07-13-1': ('bf94a1ec06bd', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-08-11-1': ('bbe3511cd3c5', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-09-07-1': ('fc5811ed6901', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-09-13-1': ('1c18f01cf315', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-09-15-1': ('6f694c83dbd7', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-09-16-1': ('42c3e010c0e4', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-09-21-1': ('72e8cd6ade10', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-10-12-1': ('465460f044ef', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-10-27-1': ('a38df1126277', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-11-01-1': ('38d70dc386c7', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-11-16-1': ('93424881ef71', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2005-12-21-1': ('e7f041f7225f', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2006-09-19-1': ('0d537bf13f07', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
    '2006-12-13-1': ('8441a9c3dc6f', [
        ("Dolalin's eq-archives", 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt', '', '', ''),
    ]),
}

CREDITED_POSTED = {
    '1999-04-06-1': ('0dedbd297195', 'http://web.archive.org/web/20001007194710/http://www.eqtrade.com/cgi/news.pl?id=20', 'April 6, 1999 at 18:46 CST'),
    '1999-04-12-1': ('a18d9d82e4b7', 'http://web.archive.org/web/20001205214700/http://www.eqtrade.com/cgi/news.pl?id=17', 'April 13, 1999 at 15:13 CST'),
    '1999-04-14-1': ('a3afffebdd07', 'http://web.archive.org/web/20001205214700/http://www.eqtrade.com/cgi/news.pl?id=17', 'April 14, 1999 at 19:13 CST'),
    '1999-04-15-1': ('9691b7f5349f', 'http://web.archive.org/web/20001205214700/http://www.eqtrade.com/cgi/news.pl?id=16', 'April 15, 1999 at 21:25 CST'),
    '1999-04-28-1': ('e7b3e7113ff5', 'http://web.archive.org/web/20001205192400/http://www.eqtrade.com/cgi/news.pl?id=13', 'April 28, 1999 at 14:10 CST'),
    '1999-04-28-2': ('a87bc8207ced', 'http://web.archive.org/web/20001007140832/http://www.eqtrade.com/cgi/news.pl?id=12', 'April 28, 1999 at 22:37 CST'),
    '1999-04-29-1': ('f81db9a33d77', 'http://web.archive.org/web/20001007140832/http://www.eqtrade.com/cgi/news.pl?id=12', 'April 29, 1999 at 21:53 CST'),
    '1999-05-03-1': ('6f4964d92597', 'http://web.archive.org/web/20001007140832/http://www.eqtrade.com/cgi/news.pl?id=12', 'May 4, 1999 at 14:08 CST'),
    '1999-05-04-1': ('79b6fd2f330e', 'http://web.archive.org/web/20001007140832/http://www.eqtrade.com/cgi/news.pl?id=12', 'May 5, 1999 at 02:59 CST'),
    '1999-05-19-1': ('3d2b1ebc04a6', 'https://web.archive.org/web/20001022094248/http://www.eqtrade.com/cgi/news.pl?id=7', 'May 19, 1999 at 10:24 CST'),
    '1999-06-25-1': ('1889441f69f9', 'http://web.archive.org/web/20001206030200/http://www.eqtrade.com/cgi/news.pl?id=6', 'June 25, 1999 at 06:29 CST'),
    '1999-06-27-1': ('a258378ea164', 'http://web.archive.org/web/20001206030200/http://www.eqtrade.com/cgi/news.pl?id=6', 'June 27, 1999 at 08:36 CST'),
    '1999-07-22-1': ('24d937876f14', 'http://web.archive.org/web/20001206022800/http://www.eqtrade.com/cgi/news.pl?id=5', 'July 22, 1999 at 08:55 CST'),
    '1999-07-31-1': ('6352010fa61a', 'http://web.archive.org/web/20001206022800/http://www.eqtrade.com/cgi/news.pl?id=5', 'July 31, 1999 at 18:14 CST'),
    '1999-09-24-1': ('a4a5cf13f517', 'http://web.archive.org/web/20001206011700/http://www.eqtrade.com/cgi/news.pl?id=3', 'September 24, 1999 at 17:08 CST'),
    '1999-09-26-1': ('9a6d823c71ec', 'http://web.archive.org/web/20001206000800/http://www.eqtrade.com/cgi/news.pl?id=2', 'September 26, 1999 at 13:27 CST'),
    '1999-10-14-1': ('b8700985abb2', 'http://web.archive.org/web/20001205163300/http://www.eqtrade.com/cgi/news.pl?id=1', 'October 15, 1999 at 17:19 CST'),
}

def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def _messages(PatchMessage, wanted):
    """The messages named in wanted ({slug: (fingerprint, ...)}) whose text still has that fingerprint."""
    found = PatchMessage.objects.filter(slug__in=wanted).prefetch_related('sources')
    return [m for m in found if fingerprint(m.body_plaintext) == wanted[m.slug][0]]


def add(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    new = []
    for message in _messages(PatchMessage, COPIES):
        listed = {(s.name, s.url) for s in message.sources.all()}
        position = max((s.position for s in message.sources.all()), default=0)
        for name, url, language, posted, note in COPIES[message.slug][1]:
            if (name, url) in listed:
                continue
            position += 1
            listed.add((name, url))
            new.append(PatchSource(patch_message=message, position=position, name=name, url=url,
                                   translated_from=language, posted=posted, note=note))
    PatchSource.objects.bulk_create(new)
    for message in _messages(PatchMessage, CREDITED_POSTED):
        _, url, posted = CREDITED_POSTED[message.slug]
        PatchSource.objects.filter(patch_message=message, position=0, name='eqtrade.com', url=url,
                                   posted='').update(posted=posted)


def remove(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchSource = apps.get_model('patch', 'PatchSource')
    for message in _messages(PatchMessage, COPIES):
        for name, url, language, posted, note in COPIES[message.slug][1]:
            PatchSource.objects.filter(patch_message=message, position__gt=0, name=name, url=url,
                                       translated_from=language, posted=posted, note=note).delete()
    for message in _messages(PatchMessage, CREDITED_POSTED):
        _, url, posted = CREDITED_POSTED[message.slug]
        PatchSource.objects.filter(patch_message=message, position=0, name='eqtrade.com', url=url,
                                   posted=posted).update(posted='')


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0029_move_sources_into_a_list'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
