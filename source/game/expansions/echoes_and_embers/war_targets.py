from wilder_worlds_core.clan_relations import FOUNDING_GROUP, groups
from wilder_worlds_core.hearing_jurisdiction import member, official
from . import mentorship


def campaign_group(state):

    return (state.get("campaign") or {}).get("target_group", FOUNDING_GROUP)


class Target:
    def __init__(self, game, group=FOUNDING_GROUP):
        self.game, self.group = game, group
        self.clan = groups(game.clan).get(group)
        mentorship.require(
            self.clan is not None, "The Dark Forest target Clan is unavailable"
        )
        self.name = str(self.clan.name).removesuffix("Clan")

    def member(self, cat):
        return member(cat, self.group)

    def officers(self, owner):
        return tuple(
            official(owner, self.game.clan, self.group, role)
            for role in ("leader", "deputy")
        )

    def at_war(self):
        from wilder_worlds_core.clan_wars import active

        return active(self.game.clan, self.group) is not None

    def recorder(self, record):
        def scoped(cats, moon, clan, kind, text, details=None, **kwargs):
            return record(
                cats,
                moon,
                self.name,
                kind,
                text,
                dict(details or {}, target_group=self.group),
                **kwargs,
            )

        return scoped

    def replace_officers(self, leader, deputy, owner, rank):

        game = self.game
        mentorship.require(
            leader is not deputy and self.member(leader) and self.member(deputy),
            "The attacking Clan officers changed",
        )
        mentorship.require(
            not any(self.officers(owner)), "The defeated Clan offices remain occupied"
        )
        if self.group == FOUNDING_GROUP:
            game.clan.leader = game.clan.deputy = None
            following = game.clan.followingsc
            try:
                game.clan.followingsc = False
                game.clan.new_leader(leader)
            finally:
                game.clan.followingsc = following
            game.clan.new_deputy(deputy)
        else:
            from wilder_worlds_core.leader_lives import counter
            from wilder_worlds_core.leader_memories import initial_lives

            leader.generate_lead_ceremony()
            leader.rank_change(rank.LEADER, resort=True)
            counter(leader, game).remaining = initial_lives(leader, game)
            deputy.rank_change(rank.DEPUTY, resort=True)
        mentorship.require(
            leader.status.rank == rank.LEADER
            and deputy.status.rank == rank.DEPUTY
            and self.officers(owner) == (leader, deputy),
            "The Dark Forest takeover did not appoint the target Clan officers",
        )
