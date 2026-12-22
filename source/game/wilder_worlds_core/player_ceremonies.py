from hashlib import sha256
from html import escape
import re

from .ceremony_mentors import former, present
from .clan_relations import groups
from .hearing_jurisdiction import current_group, official
from .medicine_ceremony import remember
from .object_graph import Graph
from .services import rank

CONTEXT = {}
KEY = "ww_player_ceremony"
HISTORY = "ww_player_ceremony_records"
RANKS = {
    "warrior": ("warrior", "deputy", "leader", "elder"),
    "medicine cat": ("medicine cat",),
    "mediator": ("mediator",),
    "queen": ("queen",),
}
SUPPORTED = frozenset((*RANKS, "elder", "deputy"))


def teacher(cat, owner, game):
    if rank(cat) not in RANKS or not cat.former_mentor:
        return None
    latest = cat.former_mentor[-1]
    return (
        owner.all_cats.get(latest)
        if latest in former(cat, owner, game, RANKS[rank(cat)])
        else None
    )


def select(cat, owner, game, source):
    group = current_group(cat, game.clan)
    if group is None or rank(cat) not in SUPPORTED:
        return None
    mentor = teacher(cat, owner, game)
    candidates = [
        official(owner, game.clan, group, role) for role in ("leader", "deputy")
    ]
    speaker = next(
        (value for value in candidates if present(value, cat, owner, game)), None
    )
    from .specialist_ceremonies import player_options

    retraining = player_options(cat, mentor, speaker)
    if retraining is not None:
        return (
            group,
            mentor,
            speaker,
            "specialist_retraining_" + rank(cat),
            [(text, sha256(text.encode()).hexdigest()) for text in retraining],
        )
    base = rank(cat) + "_ceremony"
    pool = (
        base
        if mentor is not None or base + "_no_mentor" not in source
        else base + "_no_mentor"
    )
    if cat.status.is_forgiven() and pool + " forgiven" in source:
        pool += " forgiven"
    if pool not in source:
        raise ValueError("This player ceremony has no reviewed native source pool.")
    choices = []
    for text in source[pool]:
        if not isinstance(text, str):
            raise ValueError("The player ceremony source contains a non-text entry.")
        digest = sha256(text.encode()).hexdigest()
        if mentor is None and "m_n" in text:
            continue
        if speaker is None and (rank(cat) != "medicine cat" or "l_n" in text):
            continue
        previous = next(
            (
                str(row["rank"])
                for row in reversed(cat.status.group_history[:-1])
                if str(row["rank"]) != "elder"
            ),
            None,
        )
        if digest in CONTEXT.get("elder_warrior_past", ()) and previous not in (
            "warrior",
            "leader",
            "deputy",
        ):
            continue
        if speaker is not None and rank(speaker) == "deputy" and "leader" in text:
            if digest not in CONTEXT.get("official_titles", ()):
                continue
            text = text.replace("leader", "deputy")
        choices.append((text, digest))
    if not choices:
        article = "an" if rank(cat)[:1] in "aeiou" else "a"
        text = f"You take up your duties as {article} {rank(cat)} in c_n, known as y_c."
        choices = [(text, sha256(text.encode()).hexdigest())]
        pool = "current_role"
    return group, mentor, speaker, pool, choices


def run(
    owner,
    game,
    source,
    traits,
    *,
    rng,
    pronoun,
    factory,
    annotate,
    publish,
    clan_text,
    phase="full_name",
):
    cat = game.clan.your_cat
    if phase not in ("full_name", "retirement"):
        raise ValueError("Unknown player ceremony phase.")
    if (
        phase == "full_name"
        and cat.w_done
        or phase == "retirement"
        and rank(cat) != "elder"
        or seen(cat, game, phase, cat)
    ):
        return None
    selection = select(cat, owner, game, source)
    if selection is None:
        return None
    group, mentor, speaker, pool, choices = selection
    graph = Graph()
    graph.object(cat)
    graph.object(cat.history)
    graph.visit(game.cur_events_list)
    graph.visit(getattr(getattr(game.clan, "_ww_journal", None), "extra", {}))
    before = rng.getstate()
    try:
        text, digest = rng.choice(choices)
        roles = {"y_c": cat}
        if mentor is not None and "m_n" in text:
            roles["m_n"] = mentor
        if speaker is not None and (
            "l_n" in text or "leader" in text or "deputy" in text
        ):
            roles["l_n"] = speaker
        honor_record = getattr(cat.history, "app_ceremony", None)
        honor = (
            honor_record["honor"]
            if isinstance(honor_record, dict)
            and isinstance(honor_record.get("honor"), str)
            and honor_record.get("moon") == game.clan.age
            and honor_record.get("graduation_age") == cat.moons
            else rng.choice(traits[cat.personality.trait])
            if cat.personality.trait in traits
            else "hard work"
        )
        awarded = "honor1" in text and rank(cat) in RANKS
        pronouns = {
            alias: (person, rng.choice(person.pronouns))
            for alias, person in roles.items()
        }
        text = re.sub(r"\{(.*?)\}", lambda match: pronoun(match, pronouns, False), text)
        name = str(groups(game.clan)[group].name).removesuffix("Clan")
        names = {alias: escape(str(person.name)) for alias, person in roles.items()}
        names.update(c_n=escape(clan_text(name)), honor1=honor)
        text = re.sub(
            r"\b(?:y_c|m_n|l_n|c_n|honor1)\b", lambda match: names[match[0]], text
        )
        event = factory(
            text,
            ["alert", "ceremony"],
            list(dict.fromkeys(person.ID for person in roles.values())),
        )
        event._ww_event_unknown_fields = {
            **getattr(event, "_ww_event_unknown_fields", {}),
            KEY: dict(
                schema=1,
                source=pool,
                source_sha256=digest,
                group=group,
                mentor=roles["m_n"].ID if "m_n" in roles else None,
                speaker=roles["l_n"].ID if "l_n" in roles else None,
            ),
        }
        event = annotate(event, cat, game, owner)
        publish(game, cat, event)
        remember_published(owner, game, cat, event, roles, pool, digest, phase)
        if awarded:
            cat.history.add_app_ceremony(honor)
        if rank(cat) == "medicine cat":
            namer = (
                mentor
                if "m_n" in roles and digest in CONTEXT.get("mentor_naming", ())
                else None
            )
            remember(cat, namer, ceremony_text=text, moon=game.clan.age)
        cat.w_done = True
        return event
    except BaseException:
        graph.restore()
        rng.setstate(before)
        raise


def records(cat):
    value = (cat.history.beginning or {}).get(HISTORY, dict(schema=1, records=[]))
    if (
        not isinstance(value, dict)
        or value.get("schema") != 1
        or not isinstance(value.get("records"), list)
    ):
        raise ValueError(
            "Your ceremony records need review; the original history was preserved."
        )
    from .social_news import seal

    if any(
        not isinstance(row, dict)
        or not isinstance(row.get("origin"), dict)
        or row.get("id") != seal(row["origin"])
        for row in value["records"]
    ):
        raise ValueError(
            "A ceremony receipt needs review; the original history was preserved."
        )
    return value


def seen(cat, game, phase, subject):
    from .remembrance import tick

    return any(
        row["origin"].get("phase") == phase
        and row["origin"].get("subject") == subject.ID
        and row["origin"].get("world") == str(game.clan.name)
        and (phase == "retirement" or row["origin"].get("tick") == tick(game))
        for row in records(cat)["records"]
    )


def available(person, subject, owner, game):
    from .recovery_moments import present as in_camp
    from .medical_care import patient_tab

    return (
        person is not None
        and (person is subject or present(person, subject, owner, game))
        and in_camp(person, owner, game)
        and patient_tab(person) != "in_den"
    )


def remember_published(owner, game, subject, event, roles, pool, digest, phase):

    from . import remembrance
    from .social_news import seal
    from .services import history_beginning

    viewer = game.clan.your_cat
    if (
        not any(item is event for item in game.cur_events_list)
        or viewer is not roles.get("y_c")
        or subject.ID not in event.cats_involved
    ):
        raise ValueError("The player ceremony lost its published subject or viewpoint.")
    people = tuple(
        {
            person.ID: person
            for person in (subject, *roles.values())
            if person.ID in event.cats_involved
            and available(person, subject, owner, game)
        }.values()
    )
    origin = dict(
        world=str(game.clan.name),
        group=current_group(subject, game.clan),
        subject=subject.ID,
        viewer=viewer.ID,
        role=rank(subject),
        phase=phase,
        tick=remembrance.tick(game),
        source=pool,
        source_sha256=digest,
        roles={alias: person.ID for alias, person in roles.items()},
        attendees=[person.ID for person in people],
    )
    receipt = dict(id=seal(origin), origin=origin)
    value = records(viewer)
    if any(row["id"] == receipt["id"] for row in value["records"]):
        return
    history_beginning(viewer)[HISTORY] = dict(
        schema=1, records=[*value["records"], receipt]
    )
    if viewer not in people or subject not in people:
        return
    cue = remembrance.context("ceremony", "promotion:" + rank(subject))
    source = "player-ceremony|" + receipt["id"]
    line = remembrance.witnessed_moment(viewer, owner, game, cue, source, people)
    if line:
        remembrance._append_short_reflection(event, viewer, source, line)
        reaction = remembrance.book(viewer)["reactions"][source]
        event.cats_involved = list(
            dict.fromkeys([*event.cats_involved, reaction["cause"]])
        )


def milestone(
    owner,
    game,
    subject,
    source,
    pool,
    provided,
    *,
    phase,
    rng,
    pronoun,
    factory,
    clan_text,
    healers=(),
):

    viewer = game.clan.your_cat
    if seen(viewer, game, phase, subject):
        return None
    graph = Graph()
    graph.object(viewer)
    graph.object(viewer.history)
    graph.visit(game.cur_events_list)
    stream = rng.getstate()
    try:
        choices = [
            text
            for text in source.get(pool, ())
            if isinstance(text, str)
            and all(
                provided.get(alias) is not None or alias == "r_m" and bool(healers)
                for alias in ("l_n", "d_n", "r_m", "m_n", "app1")
                if re.search(r"\b" + alias + r"\b", text)
            )
        ]
        if choices:
            text = rng.choice(choices)
        else:
            pool = "current_role"
            text = (
                "You are now app1’s mentor in c_n."
                if phase == "mentor_appointment"
                else "You take your place as "
                + ("an " if rank(subject)[:1] in "aeiou" else "a ")
                + rank(subject)
                + " in c_n."
            )
        digest = sha256(text.encode()).hexdigest()
        provided = dict(provided)
        if re.search(r"\br_m\b", text) and provided.get("r_m") is None:
            provided["r_m"] = rng.choice(healers)
        roles = {"y_c": viewer}
        roles.update(
            {
                alias: person
                for alias, person in provided.items()
                if person is not None
                and alias != "y_c"
                and re.search(r"\b" + alias + r"\b", text)
            }
        )
        pronouns = {
            alias: (person, rng.choice(person.pronouns))
            for alias, person in roles.items()
        }
        rendered = re.sub(
            r"\{(.*?)\}", lambda match: pronoun(match, pronouns, False), text
        )
        names = {alias: escape(str(person.name)) for alias, person in roles.items()}
        group = current_group(subject, game.clan)
        names["c_n"] = escape(
            clan_text(str(groups(game.clan)[group].name).removesuffix("Clan"))
        )
        rendered = re.sub(
            r"\b(?:y_c|l_n|d_n|r_m|m_n|app1|c_n)\b",
            lambda match: names[match[0]],
            rendered,
        )
        ids = list(
            dict.fromkeys([subject.ID, *(person.ID for person in roles.values())])
        )
        event = factory(rendered, ["alert", "ceremony"], ids)
        event._ww_event_unknown_fields = {
            **getattr(event, "_ww_event_unknown_fields", {}),
            KEY: dict(
                schema=1,
                source=pool,
                source_sha256=digest,
                group=group,
                mentor=roles["m_n"].ID if "m_n" in roles else None,
                speaker=roles["l_n"].ID if "l_n" in roles else None,
            ),
        }
        game.cur_events_list.insert(0, event)
        remember_published(owner, game, subject, event, roles, pool, digest, phase)
        return event
    except BaseException:
        graph.restore()
        rng.setstate(stream)
        raise


def apprentice(owner, game, source, *, rng, pronoun, factory, clan_text):
    from .litter_apprentices import player_ceremony_context

    cat = game.clan.your_cat
    if (
        cat.dead
        or cat.status.is_outsider
        or current_group(cat, game.clan) is None
        or not rank(cat).endswith("apprentice")
        or seen(cat, game, "apprenticeship", cat)
    ):
        return None
    _, size, leader, deputy, healers = player_ceremony_context(cat, game.clan, owner)
    leader = leader if available(leader, cat, owner, game) else None
    deputy = deputy if available(deputy, cat, owner, game) else None
    healers = [
        person
        for person in healers
        if rank(person) == "medicine cat" and available(person, cat, owner, game)
    ]
    assigned = owner.all_cats.get(cat.mentor)
    mentor = assigned if available(assigned, cat, owner, game) else None
    if cat.status.is_shunned(current_group(cat, game.clan)):
        pool = "apprentice ceremony shunned"
    else:
        suffix = (
            " no one"
            if size == 1
            else " no leader no deputy no med"
            if leader is None and deputy is None and not healers
            else " no leader no deputy"
            if leader is None and deputy is None
            else " no leader"
            if leader is None
            else ""
        )
        pool = (
            rank(cat)
            + " ceremony"
            + suffix
            + (" no mentor" if mentor is None and suffix != " no one" else "")
        )
    if (
        assigned is not None
        and mentor is None
        and not cat.status.is_shunned(current_group(cat, game.clan))
    ):
        pool = "assigned_teacher_unavailable"
        source = {
            pool: [
                "You have become an apprentice of c_n. Your assigned mentor, m_n, is unable to join you for the ceremony today."
            ]
        }
        mentor = assigned
    return milestone(
        owner,
        game,
        cat,
        source,
        pool,
        dict(l_n=leader, d_n=deputy, m_n=mentor),
        phase="apprenticeship",
        rng=rng,
        pronoun=pronoun,
        factory=factory,
        clan_text=clan_text,
        healers=healers,
    )


def gain_apprentice(owner, game, source, checks, *, rng, pronoun, factory, clan_text):
    viewer = game.clan.your_cat
    if (
        viewer.dead
        or viewer.status.is_outsider
        or len(viewer.apprentice) != checks[0] + 1
    ):
        return None
    pupil = owner.all_cats.get(viewer.apprentice[-1])
    if (
        pupil is None
        or pupil.dead
        or pupil.mentor != viewer.ID
        or current_group(pupil, game.clan) is None
        or current_group(pupil, game.clan) != current_group(viewer, game.clan)
    ):
        return None
    group = current_group(pupil, game.clan)
    speaker = next(
        (
            person
            for role in ("leader", "deputy")
            if available(
                person := official(owner, game.clan, group, role), pupil, owner, game
            )
        ),
        None,
    )
    event = milestone(
        owner,
        game,
        pupil,
        source,
        "gain_app " + rank(viewer),
        dict(l_n=speaker, app1=pupil),
        phase="mentor_appointment",
        rng=rng,
        pronoun=pronoun,
        factory=factory,
        clan_text=clan_text,
    )
    if event is not None:
        from scripts.game_structure.game.switches import Switch, switch_set_value

        switch_set_value(Switch.request_apprentice, False)
    return event

CONTEXT = {'schema': 1, 'mentor_naming': ['b543ea7ba84ecf57c6df32273c0353e38ebd1f815d0ddf6838bfc49e78572f05', '9184f5e40db7415b13fd819bc14c58f699648f466b87de96d941c2846a3aca4b', '2feefcacee68b48916a3dcd6f3d9f3687d2af4d92a46b2b3ddfd4147cafae013', '79d7605f64fba71425faec557b09c21f1aa31725e3c85f8833adb14d22e4343d', '4d9ddc65543107d5c87a573b7b9442269877ba121106340bea821d68eee5fcf3'], 'official_titles': ['090a092812c84f5076da27082b918aaab495dac5c93f5f61ce767a363bea3153', '2b9bf873aecfedeac35f008c0fc3a095b4df932cc7aaf37b038463317c53bd91', '373647d04b20e22f8e1e6379213e4547244f338544e8f336426e905de9eb00e6', '379ebcb9dd09ede742e630c65f03573a2f08fdc65917445b224bf67d1004b07b', '4a34dadf7a11fd9ab737b217ce18fae9da64e09bb5f25898fbf4b4ed01511438', '539cc93887f2d1a523f5dbbcd6aae58fb3afc6a600b3137d0736e1a75b37b5c5', '7bfae14e890829e48458e0002f5ab9f6e3d142fe6fa440d8906c63c0f81f0574', '8240beb149a1f03698b9c21c22b1c8b9ddfef3c1fc000c18bc15ecfb93b21875', 'ad3fefddcdc75c53a875bd4efd48c3e9731a2574420973a1aba346a99fb3fa80', 'af3751cc2dde3782d4b7c5871de1696893712d2d9b1ae8ced7d86d0dc3c1cd5b', 'ccba5a736add9fa38c553b2a0952c7ca5c82863517d93cbd88161347401adc7f'], 'elder_warrior_past': ['4a34dadf7a11fd9ab737b217ce18fae9da64e09bb5f25898fbf4b4ed01511438', '8240beb149a1f03698b9c21c22b1c8b9ddfef3c1fc000c18bc15ecfb93b21875', '539cc93887f2d1a523f5dbbcd6aae58fb3afc6a600b3137d0736e1a75b37b5c5']}
