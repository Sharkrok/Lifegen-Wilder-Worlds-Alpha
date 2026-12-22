from .joining_trials import _draw


def choose(pair, kits, rng):
    if not any(not kit.dead for kit in kits):
        return "no_living_kits"
    if pair["revealed"]:
        return "already_known"
    return "revealed" if _draw(rng) < 0.20 else "kept_secret"


def hears_birth_news(game, mother, birth_group):
    viewer = getattr(game.clan, "your_cat", None)
    if viewer is mother:
        return True
    group = getattr(getattr(viewer, "status", None), "group_ID", "1")
    return group is not None and str(group) == str(birth_group)


def apply(
    pair, mother, father, kits, owner, game, rng, *, birth_group, birth_outside=False
):
    from .cross_clan_disclosure import apply as disclose
    from .joining_native import _event

    decision = choose(pair, kits, rng)
    if decision == "revealed":
        pair = disclose(pair, mother, father, owner, game)
    if decision == "kept_secret":
        if not birth_outside and not hears_birth_news(game, mother, birth_group):
            # The birth record stays with the family until news reaches the player.
            return pair, decision
        living = [kit for kit in kits if not kit.dead]
        litter = "kit stays" if len(living) == 1 else "kits stay"
        if birth_outside:
            _event(
                game,
                [mother, *living],
                "cross_clan_hidden_father_birth",
                f"{mother.name}’s {litter} outside the Clans.",
                dict(
                    father_unknown_to_clan=True,
                    kit_ids=[kit.ID for kit in kits if not kit.dead],
                ),
            )
            return pair, decision
        group = birth_group
        label = (
            str(game.clan.name)
            if group == "1"
            else next(
                (
                    str(clan.name)
                    for clan in game.clan.all_other_clans
                    if str(clan.group_ID) == group
                ),
                None,
            )
        )
        if label is None:
            raise ValueError("The litter birth Clan is unavailable")
        if not label.endswith("Clan"):
            label += "Clan"
        _event(
            game,
            [mother, *living],
            "cross_clan_hidden_father_birth",
            f"{mother.name}’s {litter} in {label}."
            + ("" if getattr(mother, "dead", False) else " The father’s name stays a secret."),
            dict(
                father_unknown_to_clan=True,
                kit_ids=[kit.ID for kit in kits if not kit.dead],
            ),
        )
    return pair, decision
