"""
Describe each source the messages credit or list as a copy, for the sources table on the coverage page.
Each description says only what the source is and in what form it was used. Undoing this removes them.
"""
from django.db import migrations

IA = 'as the Internet Archive saved it'
PROFILES = [
    ('Allakhazam', "Allakhazam's EverQuest patch history pages. They carry no dates of their own, and the Internet "
                   "Archive has no copy of them before 2005.", 'https://everquest.allakhazam.com/history/'),
    ('angelfire.com', f'A fan page on angelfire.com, {IA}.', ''),
    ('Baldio', "Baldio's patch history pages, on a Japanese site, which give each message's English text. The Internet "
               "Archive first saved them in 2003.", 'http://www.tski.co.jp/baldio/patch/'),
    ('big.or.jp', f'A Japanese EverQuest news page on www4.big.or.jp, {IA}. Its copies are in Japanese.', ''),
    ('Daybreak Games forums', "The official EverQuest forums run by Daybreak Game Company, where the game's update "
                              "notes are posted (forums.everquest.com; earlier forums.daybreakgames.com).",
     'https://forums.everquest.com/'),
    ("Dolalin's eq-archives", "A collection of EverQuest patch messages gathered from other archives, on GitHub. Where "
                              "it names where a message came from, that original is credited instead.",
     'https://github.com/dbsanfte/eq-archives'),
    ('eq.castersrealm.com', f'Casters Realm, an EverQuest fan site, {IA}.', ''),
    ('eqic.net', 'The patch archive of the EverQuest Information Compendium, as the Internet Archive saved it on '
                 'February 10, 2001.', ''),
    ('eqtrade.com', 'The news pages of eqtrade.com, an EverQuest fan site, as the Internet Archive saved them. Each '
                    'post gives a day and a time in Central time (CST).', ''),
    ('eqvault.ign.com', "EQ Vault, IGN's EverQuest fan site, as the Internet Archive saved it. Each post records when "
                        "it was posted.", ''),
    ('EverQuest Beta 3 CD, eqnews.txt', "The eqnews.txt file on the EverQuest Beta 3 CD, as given in the LanternEQ "
                                        "team's write-up of that CD.", ''),
    ('EverQuest Beta 3 CD, revision.txt', "The revision.txt file on the EverQuest Beta 3 CD, as given in the LanternEQ "
                                          "team's write-up of that CD.", ''),
    ('EverQuest Phase 4 beta CD, eqnews.txt', "The eqnews.txt file on the Phase 4 beta CD, as given in Dolalin's "
                                              "eq-archives.", ''),
    ('EverQuest release CD, eqnews.txt', "The eqnews.txt file on the EverQuest release CD, as given in Dolalin's "
                                         "eq-archives.", ''),
    ('EverQuest Taiwan', f'The EverQuest Taiwan website, {IA}. Its copies are in Chinese.', ''),
    ('EverQuest Taiwan patch download', "The eqnews.txt file in a patch download from the EverQuest Taiwan website, "
                                        "as given in Dolalin's eq-archives.", ''),
    ('jcss.net', f'A Japanese EverQuest news site on www3.jcss.net, {IA}. Its copies are in Japanese.', ''),
    ('Project 1999 wiki', "The Patch Notes and Beta Patch Notes pages of the Project 1999 wiki. Its notes name where "
                          "many of its messages came from.", 'https://wiki.project1999.com/Patch_Notes'),
    ('Sony EverQuest message boards', 'The official EverQuest message boards run by Sony Online Entertainment, as the '
                                      'Internet Archive saved them.', ''),
    ('Sony EverQuest website', 'The official EverQuest website run by Sony Online Entertainment, as the Internet '
                               'Archive saved it.', ''),
    ('TAKP wiki', 'The Patch Notes page of the TAKP (The Al\'Kabor Project) wiki.', 'https://wiki.takp.info/wiki/Patch_Notes'),
    ('tampabay.rr.com', 'Tristram\'s EQ News, a fan news page on home.tampabay.rr.com, as the Internet Archive saved it '
                        'on April 22, 2001. Each post gives a day and a time.', ''),
    ('Usenet: alt.games.everquest', 'The alt.games.everquest newsgroup, as Google Groups keeps it.', ''),
    ('Yahoo Groups: everquest', 'The everquest group on Yahoo Groups.', ''),
]


def add(apps, schema_editor):
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    for name, description, home_url in PROFILES:
        SourceProfile.objects.get_or_create(name=name, defaults={'description': description, 'home_url': home_url})


def remove(apps, schema_editor):
    SourceProfile = apps.get_model('patch', 'SourceProfile')
    for name, description, home_url in PROFILES:
        SourceProfile.objects.filter(name=name, description=description).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('patch', '0055_source_profiles'),
    ]

    operations = [
        migrations.RunPython(add, remove),
    ]
