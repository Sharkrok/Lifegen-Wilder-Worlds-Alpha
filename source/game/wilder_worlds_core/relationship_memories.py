from . import remembrance


def moment(game, people, event, kind, source, rng):
    actor = game.clan.your_cat
    if actor not in people or actor.dead:
        return
    owner = type(actor)
    cue = remembrance.context("shared_event", kind)
    state = remembrance.book(actor)
    moments = state["moments"].get(cue, {}) if state is not None else {}
    if isinstance(moments, dict):
        for saved in moments.values():
            companions = saved.get("companions", {}) if isinstance(saved, dict) else {}
            if not isinstance(companions, dict):
                continue
            for identifier in companions:
                cause = owner.all_cats.get(identifier)
                if cause is not None and cause.dead:
                    remembrance.remember_loss(cause, actor, game)
    line = remembrance.respond(actor, owner, game, cue, source, rng=rng)
    if line:
        remembrance._append_short_reflection(event, actor, source, line)
        reaction = remembrance.book(actor)["reactions"][source]
        event.cats_involved = list(
            dict.fromkeys([*event.cats_involved, reaction["cause"]])
        )
    remembrance.remember_moment(actor, game, cue, source, people)
