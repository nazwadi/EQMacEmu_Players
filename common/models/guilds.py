from django.db import models
from django.db.models import SmallIntegerField
from common.models.characters import Characters


class Guilds(models.Model):
    """
    This model maps to the guilds table in the database
    """

    def __str__(self):
        return str(self.id)

    id = models.IntegerField(primary_key=True, null=False, default=None)
    name = models.CharField(max_length=32, null=False, unique=True)
    leader = models.IntegerField(null=False, unique=True, default=0)
    minstatus = SmallIntegerField(null=False, default=0)
    motd = models.TextField(null=False, default=None)
    tribute = models.IntegerField(null=False, default=0)
    motd_setter = models.CharField(max_length=64, null=False)
    channel = models.CharField(max_length=128, null=False)
    url = models.CharField(max_length=512, null=False)

    class Meta:
        db_table = 'guilds'
        managed = False


class GuildMembers(models.Model):
    """
    This model maps to the guild_members table in the database.
    """

    def __str__(self):
        return self.char_id

    char_id = models.OneToOneField(Characters, primary_key=True, on_delete=models.RESTRICT, db_column='char_id')
    # TAKP's guild_members has PRIMARY KEY (char_id) only; many members share one guild_id.
    guild_id = models.ForeignKey(Guilds, on_delete=models.RESTRICT, db_column='guild_id')
    rank = models.SmallIntegerField(null=False, default=0)
    tribute_enable = models.SmallIntegerField(null=False, default=0)
    total_tribute = models.IntegerField(null=False, default=0)
    last_tribute = models.IntegerField(null=False, default=0)
    banker = models.SmallIntegerField(null=False, default=0)
    public_note = models.TextField(null=False, default=None)
    alt = SmallIntegerField(null=False, default=0)

    class Meta:
        db_table = 'guild_members'
        managed = False


class GuildRanks(models.Model):
    """
    This model maps to the guild_ranks table in the database: a guild's title and permissions
    for a rank (0-8). TAKP's key is PRIMARY KEY (guild_id, rank).
    """

    def __str__(self):
        return f"{self.guild_id}:{self.rank}"

    pk = models.CompositePrimaryKey('guild_id', 'rank')
    guild_id = models.PositiveIntegerField(null=False, default=0)
    rank = models.PositiveSmallIntegerField(null=False, default=0)
    title = models.CharField(max_length=128, null=False, default='')
    can_hear = models.PositiveSmallIntegerField(null=False, default=0)
    can_speak = models.PositiveSmallIntegerField(null=False, default=0)
    can_invite = models.PositiveSmallIntegerField(null=False, default=0)
    can_remove = models.PositiveSmallIntegerField(null=False, default=0)
    can_promote = models.PositiveSmallIntegerField(null=False, default=0)
    can_demote = models.PositiveSmallIntegerField(null=False, default=0)
    can_motd = models.PositiveSmallIntegerField(null=False, default=0)
    can_warpeace = models.PositiveSmallIntegerField(null=False, default=0)

    class Meta:
        db_table = 'guild_ranks'
        managed = False
