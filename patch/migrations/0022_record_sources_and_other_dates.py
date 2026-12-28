"""
Where each patch message's text was found, the dates other archives give, and the one pair of versions.

The evidence was gathered on 2026-12-28 by comparing each message's text with Allakhazam's half-year patch
history pages and with Dolalin's eq-archives collection, the source text behind the Project 1999 wiki's patch
notes. Where eq-archives notes where it took a message from, that original is named instead. Messages whose
text wasn't found anywhere are left unknown.

Each row is matched by its address and a fingerprint of its text, so a message whose text has changed since
then is left alone rather than given a source it may not have.
"""
import datetime
import hashlib
import re

from django.db import migrations, transaction

DOLALIN_PATCHES = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/patch-notes.txt'
DOLALIN_BETA = 'https://github.com/dbsanfte/eq-archives/blob/master/eq-patches/beta-patch-notes.txt'

# Address: (text fingerprint, source, the page or file)
SOURCES = {
    '1998-07-07-1': ('ea48f456fc09', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-07-2': ('56d4addf2d0a', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-13-1': ('e6058d57b6ee', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-15-1': ('3b814ef54773', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-16-1': ('bf71535f8027', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-17-1': ('453a4df4a2f7', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-17-2': ('7d0a5fbdad9e', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-20-1': ('275f437dfcba', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-22-1': ('eb5978493243', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-07-30-1': ('13f3948a4476', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-03-1': ('cc171efb6b3a', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-03-2': ('ad64bce721a3', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-04-1': ('bf548a37308c', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-04-2': ('f17a36917a2d', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-05-1': ('567787362441', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-06-1': ('5a1a01b38942', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-11-1': ('e975e809d021', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-22-1': ('81b116099024', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-08-31-1': ('f2c023f3d129', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-01-1': ('31379c99ccc0', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-04-1': ('04824b3410bd', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-08-1': ('aa3cb10789a5', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-15-1': ('ee7fc0e92ffa', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-28-1': ('b1f984442f9b', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-09-30-1': ('b40db79b0fd8', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-01-1': ('68e7d1e705ac', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-06-1': ('1444eed9b49b', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-10-17-1': ('2ad6b67ee942', "Dolalin's eq-archives", DOLALIN_BETA),
    '1998-12-31-1': ('1b068a262a69', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-05-1': ('82c1611c65f4', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-05-2': ('9cfdef5a60d4', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-08-1': ('a7871677794b', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-09-1': ('b4042aa488a1', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-11-1': ('99c7e398ea1e', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-11-2': ('ed6f7cc57526', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-12-1': ('c6f8d07496d4', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-1': ('681a5b243e30', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-2': ('134027c4ba18', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-14-3': ('59a6915cac9d', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-18-1': ('13b0e9e5ab81', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-18-2': ('c9d65d73ea4e', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-20-1': ('1561f27431c7', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-28-1': ('cd859c11c182', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-01-28-2': ('98a5f67f2ccd', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-02-01-2': ('df8b6b028ce7', "Dolalin's eq-archives", DOLALIN_BETA),
    '1999-04-06-2': ('227a33bb656e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-04-29-2': ('a87bc8207ced', "Dolalin's eq-archives", DOLALIN_PATCHES),
    '1999-05-03-1': ('6f4964d92597', "Dolalin's eq-archives", DOLALIN_PATCHES),
    '1999-05-19-1': ('3d2b1ebc04a6', 'eqtrade.com', 'https://web.archive.org/web/20001022094248/http://www.eqtrade.com/cgi/news.pl?id=7'),
    '1999-05-25-1': ('892b895d0ffb', 'Yahoo Groups: everquest', 'https://groups.yahoo.com/api/v1/groups/everquest/messages/335'),
    '1999-06-08-1': ('97e30a29f105', 'Baldio', 'http://www.tski.co.jp/baldio/patch/19990607.html'),
    '1999-06-27-1': ('a258378ea164', 'eqtrade.com', 'http://web.archive.org/web/20001206030200/http://www.eqtrade.com/cgi/news.pl?id=6'),
    '1999-07-13-1': ('d21973e355f8', 'Usenet: alt.games.everquest', 'https://groups.google.com/d/msg/alt.games.everquest/oX2aZ7Mf7NA/Royw0kCvyEwJ'),
    '1999-07-27-1': ('0f043743e9e6', 'tampabay.rr.com', 'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm'),
    '1999-08-31-1': ('95bf8b56333a', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm'),
    '1999-09-13-1': ('3d4a2c9ad89f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-09-22-1': ('6d36dbad22aa', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-09-24-1': ('a4a5cf13f517', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-09-28-1': ('b933b8da9c63', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-10-13-1': ('4538e11cac50', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-10-28-1': ('fb7c7f1e1c12', 'Usenet: alt.games.everquest', 'https://groups.google.com/d/msg/alt.games.everquest/V7mxSVQkiFM/xSpY3JS52poJ'),
    '1999-11-01-1': ('ce33e4d936a3', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-11-03-1': ('a6e2accc6b21', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm'),
    '1999-12-01-1': ('cec67836f86f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-12-08-1': ('d2b4b5aefdc4', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-12-14-1': ('711994ff128d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '1999-12-21-1': ('884d2368bbf6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-1999.html'),
    '2000-01-20-1': ('9329762f5aac', "Dolalin's eq-archives", DOLALIN_PATCHES),
    '2000-01-28-1': ('1db2686b86d2', "Dolalin's eq-archives", DOLALIN_PATCHES),
    '2000-02-03-1': ('252d96687660', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-02-17-1': ('044ec32b92f6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-02-23-1': ('64657f6162b0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-03-29-1': ('ab7869684ef7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-10-1': ('bf526e28a4f3', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-17-1': ('678107d17438', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-19-1': ('5f9d85f78761', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-21-1': ('ab9e8be40b8c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-24-1': ('2fa28a2af8ef', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-27-1': ('5fbe5ca811f5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-04-28-1': ('9780da815db0', "Dolalin's eq-archives", DOLALIN_PATCHES),
    '2000-05-16-1': ('f4158a6e96af', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-05-25-1': ('db8e9eb196c6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-06-06-1': ('dc63e004d442', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-06-15-1': ('ebdf324d463a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-06-22-1': ('e224124b76ee', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-06-29-1': ('c2cd6992724e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-1.html'),
    '2000-07-12-1': ('f323d5aec724', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-07-19-1': ('03388c0b0803', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-07-26-1': ('0c9572ffbbb5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-01-1': ('4a19076e07ea', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-09-1': ('8837532a8333', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-09-2': ('f656fbc34013', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-16-1': ('935f0c9cb0f5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-23-1': ('3135f5b89211', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-08-30-1': ('4886b37fb293', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-09-12-1': ('716fe0e4c30d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-09-19-1': ('f87e68d00848', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-09-28-1': ('131ec557c1e8', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-10-03-1': ('1480d91bae2d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-10-13-1': ('43db39350ab9', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-11-15-1': ('4c3f69af7be6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-11-16-1': ('6a7ddd66427c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-11-21-1': ('34fbc72dad0f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-11-29-1': ('fe9a586ddf58', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-01-1': ('c66f8004d4df', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-06-1': ('304677cdd27e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-07-1': ('c37785ceb89f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-08-1': ('b4718ef2adba', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-12-1': ('f804c3cdc9ec', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-16-1': ('0dea25d7ded1', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2000-12-19-1': ('46a49e7bab02', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2000-2.html'),
    '2001-01-09-1': ('3dd36a9a6df5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-01-17-1': ('2da09a6b4798', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-01-24-1': ('252780e82d92', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-01-31-1': ('f20afbb7490e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-02-21-1': ('e6f18a5d4370', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-03-06-1': ('3df1ee41d648', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-03-09-1': ('1a3640a16b42', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-03-14-1': ('72ce6592bd1e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-03-27-1': ('bcb19edd17b0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-04-04-1': ('5b25bb4ceed4', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-04-04-2': ('e9349586a098', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-04-17-1': ('2e42258b56e5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-04-18-1': ('0b4d6141bbc9', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-08-1': ('27a6893fca69', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-08-2': ('85cef722d56c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-14-1': ('c30c265d82a5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-22-1': ('c936ea803cdb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-30-1': ('79bd5261fd0c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-05-31-1': ('2c21a3388f40', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-06-04-1': ('b2585cd0af72', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-06-27-1': ('756f4118be73', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-1.html'),
    '2001-07-10-1': ('bbb8e01e381e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-07-24-1': ('91a69a3839e6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-08-15-1': ('642d499ec69d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-08-22-1': ('e669033d71a2', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-08-29-1': ('669ab503c0c5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-09-11-1': ('7f60e5c2e550', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-09-11-2': ('83e2f3a53f41', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-09-13-1': ('2905d614ef50', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-09-25-1': ('f111b1eedb0d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-09-30-1': ('7cb746cd573d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-10-05-1': ('c1231ff0c9c2', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-10-08-1': ('09ed554ac38e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-10-31-1': ('a340c58b1bf8', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-11-07-1': ('80ca053aae55', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-11-08-1': ('5dcea58827cf', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-11-28-1': ('7419effd8601', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-03-1': ('e5151df0f14b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-04-1': ('facff4a046b0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-06-1': ('ad8007e7cc79', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-07-1': ('3a54c84b7e00', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-10-1': ('6b1a1942539b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-11-1': ('dffd64c16622', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-12-1': ('63628e2ac22b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-13-1': ('e6210ad263f1', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-14-1': ('00241ffe8ccb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-18-1': ('8417ddb52e39', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-20-1': ('34af76903961', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2001-12-28-1': ('9d508e5297f2', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2001-2.html'),
    '2002-01-08-1': ('af810c00a7eb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-01-17-1': ('32ff100c0383', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-01-23-1': ('17f22277377c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-02-01-1': ('1746cbfe62c5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-02-13-1': ('da9b4582284f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-02-17-1': ('6102e077193d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-02-25-1': ('cc101b0a3dd4', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-03-07-1': ('c88684b01b9f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-03-19-1': ('06ce2b105db1', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-03-21-1': ('150c4002ee82', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-04-05-1': ('659c41577912', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-04-09-1': ('4e77ac5db0d7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-04-23-1': ('8793708a1897', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-05-08-1': ('a516014bcece', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-05-10-1': ('1d573e8be340', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-06-06-1': ('56f46c292619', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-06-12-1': ('852f0048572b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-1.html'),
    '2002-06-12-2': ('ecf861c71716', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2002-07-24-1': ('8e054c8439d1', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-07-27-1': ('85dec5c2eff8', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-08-14-1': ('42227fbccc48', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-09-04-1': ('21a4cc188b75', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-09-26-1': ('ebc05f5b19ca', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-09-27-1': ('d803457fa3f7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-10-16-1': ('f6f80625d44d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-10-17-1': ('4ac50fb2afde', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-10-21-1': ('9f26b4af2d38', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-10-23-1': ('fa2acb4903da', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-10-25-1': ('8bbea841c5eb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-11-05-1': ('1b943851cabd', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-11-14-1': ('ad48ceaa53ed', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2002-12-19-1': ('5405dc7bcad6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2002-2.html'),
    '2003-01-09-1': ('bf0b51537e5a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-01-15-1': ('4006a69bb656', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-01-28-1': ('716c948b1418', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-01-29-1': ('c796b3769a56', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-02-04-1': ('820f1ff31783', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-02-06-1': ('b4cc62a3d0ae', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-02-24-1': ('7509e9b10909', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-02-26-1': ('81067e997218', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-03-13-1': ('a3b68179c42e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-04-08-1': ('8f7d6dc05b59', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-04-11-1': ('a4cd404d13d2', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-04-14-1': ('048abaac9eb5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-04-23-1': ('922b2f316f62', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-04-30-1': ('9f9864542f1c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-05-14-1': ('8a6171fb9568', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-05-22-1': ('83f88012d5eb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-05-27-1': ('8a05b5116950', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-06-02-1': ('b4111b566fdb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-06-11-1': ('6a5635227eb0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-06-17-1': ('4b8b742671c3', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-06-24-1': ('6e3151e461bd', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-1.html'),
    '2003-07-01-1': ('6b104bc8cc83', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-07-10-1': ('814df2fb59f7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-06-1': ('2edf19de3cba', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-06-2': ('2d85be0131d3', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-07-1': ('3e1a9c816996', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-07-2': ('7bb94115cdbc', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-19-1': ('b7a3f5b209bb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-26-1': ('a159ca4087f0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-08-28-1': ('cbc08cf1d26b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-09-09-1': ('939d1ebe8552', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-10-09-1': ('a6e0ac70c7ac', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-11-05-1': ('02075e0fbbeb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-12-18-1': ('ec17348b9c8b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-12-19-1': ('b44b318f55ae', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2003-12-23-1': ('dbdd3b274723', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2003-2.html'),
    '2004-01-22-1': ('08c0b839ad0e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-01-30-1': ('6845155bf724', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-02-03-1': ('3bf6ef48b19a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-02-10-1': ('d3894765e033', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-02-11-1': ('702522fce2e8', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-02-12-1': ('ee4ab832ecba', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-02-18-1': ('82ae2a30a33b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-03-10-1': ('9a51b5832eba', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-03-16-1': ('726a21e6d235', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-03-23-1': ('b96d216002e6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-03-25-1': ('435d59f0ba21', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-04-13-1': ('1bca010310cd', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-04-14-1': ('51d5fb298201', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-04-21-1': ('90c9e7efbe6f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-04-28-1': ('cf4af582965f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-05-05-1': ('ada0f54f744f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-05-12-1': ('40b1954ca270', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-05-27-1': ('51660bdc820a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-06-02-1': ('717e1257d3df', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-06-16-1': ('70c705aa9c84', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-06-30-1': ('04fe3af3428b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-1.html'),
    '2004-07-14-1': ('3950580cdb27', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-07-15-1': ('241cba01ff8a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-08-11-1': ('813c7bb8b328', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-09-14-1': ('b48f4ca4edea', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-09-23-1': ('67fce243ea9c', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-10-13-1': ('731b62e89f57', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-10-25-1': ('c71ef825bff5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-12-15-1': ('61044377de51', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2004-12-17-1': ('8cf3a28bc32e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2004-2.html'),
    '2005-01-26-1': ('4beb1302a6bd', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-02-15-1': ('cf1fbfe2ffad', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-03-03-1': ('e992345da988', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-03-16-1': ('5160adbb3135', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-03-17-1': ('991347552104', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-04-12-1': ('aa312cc9cdba', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-04-20-1': ('b321e65c22fb', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-05-11-1': ('829111272127', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-05-18-1': ('40dc8b0d3f7a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-06-29-1': ('262f189fc59e', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-1.html'),
    '2005-07-13-1': ('bf94a1ec06bd', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-08-11-1': ('bbe3511cd3c5', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-09-07-1': ('fc5811ed6901', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-09-13-1': ('1c18f01cf315', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-09-15-1': ('6f694c83dbd7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-09-16-1': ('42c3e010c0e4', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-09-21-1': ('72e8cd6ade10', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-10-12-1': ('465460f044ef', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-10-27-1': ('a38df1126277', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-11-01-1': ('38d70dc386c7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-11-16-1': ('93424881ef71', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2005-12-21-1': ('e7f041f7225f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2006-01-18-1': ('496a33d1e666', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-01-18-2': ('34be873a00a0', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-02-21-1': ('9a9de6d8e2fa', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-02-22-1': ('b165550e9152', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-02-23-1': ('61ff5e721854', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-02-24-1': ('182f27866175', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-03-15-1': ('08d6448eb378', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-03-15-2': ('5ba44e4b3071', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-03-17-1': ('d321fa0005d6', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-04-19-1': ('4862d1d2c63a', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-04-21-1': ('1a2e310071cc', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-06-13-1': ('8f7df18b74cc', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-06-16-1': ('59942d1507fc', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-1.html'),
    '2006-07-18-1': ('771f92dac99d', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-09-19-1': ('0d537bf13f07', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-09-19-2': ('1b9615af1191', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-09-27-1': ('3344493be811', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-10-04-1': ('58c450822d68', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-10-05-1': ('9691f2598d6b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-10-25-1': ('c2186e78378f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-10-30-1': ('f124e4c24eda', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-12-05-1': ('229b2a1ffcfe', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2006-12-13-1': ('8441a9c3dc6f', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2005-2.html'),
    '2006-12-14-1': ('161d822e8aa9', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2006-2.html'),
    '2007-01-17-1': ('875f5d56d6a7', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2007-1.html'),
    '2007-01-18-1': ('90ce3c9a0312', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2007-1.html'),
    '2007-02-13-1': ('05a2e983ef1b', 'Allakhazam', 'https://everquest.allakhazam.com/history/patches-2007-1.html'),
}

# Address, text fingerprint, the date given elsewhere, by whom, where, and why it differs
DATE_CLAIMS = [
    ('1999-05-19-1', '3d2b1ebc04a6', '1999-05-18', "Dolalin's eq-archives", DOLALIN_PATCHES, 'Posted the evening before: the message says the servers update tonight at midnight Pacific.'),
    ('1999-05-25-1', '892b895d0ffb', '1999-05-24', "Dolalin's eq-archives", DOLALIN_PATCHES, 'Posted the evening before: the message says the servers update tonight at midnight Pacific.'),
    ('1999-06-08-1', '97e30a29f105', '1999-06-07', "Dolalin's eq-archives", DOLALIN_PATCHES, 'Posted the evening before: the message says the servers update tonight at midnight Pacific.'),
    ('1999-07-27-1', '0f043743e9e6', '1999-07-26', "Dolalin's eq-archives", DOLALIN_PATCHES, 'Posted the day before: the message says the servers come down at 7:00 AM Pacific tomorrow morning.'),
    ('2000-08-16-1', '935f0c9cb0f5', '2000-08-17', 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000817a.html', 'Japan time: 7:00 AM Pacific on August 16 was already August 17 in Japan.'),
    ('1999-04-29-2', 'a87bc8207ced', '1999-04-27', 'patcheq', '', "patcheq's header for this message gives April 27, but it includes the summary of the last two days that Allakhazam and Dolalin's eq-archives date April 29."),
]

# Messages announced for "tonight" or "tomorrow morning" and dated the following day: the day they went live
LIVE = [('1999-05-19-1', '3d2b1ebc04a6'), ('1999-05-25-1', '892b895d0ffb'), ('1999-06-08-1', '97e30a29f105'), ('1999-07-27-1', '0f043743e9e6')]

# (a version, the message it is a version of)
VARIANTS = [(('1999-09-28-1', 'b933b8da9c63'), ('1999-09-24-1', 'a4a5cf13f517'))]

# Messages found later in another archive that aren't on the site yet
KNOWN_MISSING = [
    ('1999-08-10', 'Patch', 'tampabay.rr.com',
     'http://web.archive.org/web/20010422010411/home.tampabay.rr.com/estembler/tristram/tristram_eqnews.htm', '',
     "In Dolalin's eq-archives, which also links a Japanese copy."),
    ('1999-09-14', 'Patch', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', "In Dolalin's eq-archives."),
    ('1999-10-20', 'Patch', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', "In Dolalin's eq-archives."),
    ('1999-11-15', 'Patch', 'eqic.net', 'http://web.archive.org/web/20010210085939/www.eqic.net/patches.htm', '', "In Dolalin's eq-archives."),
    ('2000-03-21', 'Patch (headed "March 22nd, 7:00pm")', 'EverQuest Taiwan patch download',
     'https://web.archive.org/web/www.everquest.com.tw/download/patch/EQ_Patch_20000321.zip', '',
     "The eqnews.txt in the patch zip, as given in Dolalin's eq-archives."),
    ('2000-05-12', 'Patch: newbie guards', 'Baldio', 'http://www.tski.co.jp/baldio/patch/20000512.html', '',
     "In Dolalin's eq-archives."),
    ('2001-01-14', 'Letter to players ("Hello all")', "Dolalin's eq-archives", DOLALIN_PATCHES, '', ''),
    ('2001-06-29', 'Emergency patch', 'eq.castersrealm.com',
     'http://web.archive.org/web/20010725175604/http://eq.castersrealm.com/viewarticle.asp?Article=3626', '',
     "In Dolalin's eq-archives."),
    ('2002-05-09', 'Cleanup patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '',
     'The date is uncertain: it is the date of the Usenet post the text was found in.'),
    ('2002-09-06', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '', ''),
    ('2002-12-04', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '', ''),
    ('2002-12-12', 'Patch', "Dolalin's eq-archives", DOLALIN_PATCHES, '', ''),
]

URL_SOURCES = [
    ('forums.daybreakgames.com', 'Daybreak Games forums'),
    ('allakhazam.com', 'Allakhazam'),
]


def fingerprint(text):
    """The first 12 hex digits of the SHA-1 of the text's letters and digits, lowercased."""
    return hashlib.sha1(re.sub(r'[^a-z0-9]+', '', (text or '').lower()).encode()).hexdigest()[:12]


def fill(apps, schema_editor):
    PatchMessage = apps.get_model('patch', 'PatchMessage')
    PatchDateClaim = apps.get_model('patch', 'PatchDateClaim')
    KnownMissingMessage = apps.get_model('patch', 'KnownMissingMessage')
    messages = {m.slug: m for m in PatchMessage.objects.all()}

    def matching(slug, fp):
        message = messages.get(slug)
        return message if message is not None and fingerprint(message.body_plaintext) == fp else None

    with transaction.atomic():
        for message in messages.values():
            notes = (message.source_notes or '').strip()
            if message.source_name or not re.match(r'https?://\S+$', notes):
                continue
            for host, name in URL_SOURCES:
                if host in notes.split('/')[2]:
                    message.source_name, message.source_url = name, notes
                    message.save(update_fields=['source_name', 'source_url'])
                    break
        for slug, (fp, name, url) in SOURCES.items():
            message = matching(slug, fp)
            if message is not None and not message.source_name:
                message.source_name, message.source_url = name, url
                message.save(update_fields=['source_name', 'source_url'])
        for slug, fp, day, name, url, note in DATE_CLAIMS:
            message = matching(slug, fp)
            if message is not None:
                PatchDateClaim.objects.get_or_create(
                    patch_message=message, claimed_date=datetime.date.fromisoformat(day), source_name=name,
                    defaults={'source_url': url, 'note': note})
        for slug, fp in LIVE:
            message = matching(slug, fp)
            if message is not None and message.date_basis == 'unknown':
                message.date_basis = 'live'
                message.save(update_fields=['date_basis'])
        for (slug, fp), (main_slug, main_fp) in VARIANTS:
            version, main = matching(slug, fp), matching(main_slug, main_fp)
            if version is not None and main is not None and version.variant_of_id is None:
                version.variant_of = main
                version.save(update_fields=['variant_of'])
        if not KnownMissingMessage.objects.exists():
            KnownMissingMessage.objects.bulk_create(
                KnownMissingMessage(date=datetime.date.fromisoformat(day), description=description,
                                    source_name=name, source_url=url, translated_from=language, note=note)
                for day, description, name, url, language, note in KNOWN_MISSING)


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0021_provenance_and_date_basis'),
    ]

    operations = [
        migrations.RunPython(fill, migrations.RunPython.noop),
    ]
