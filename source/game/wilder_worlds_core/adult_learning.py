from . import social_news as news
from .hearing_jurisdiction import current_group
from .recovery_moments import present
from .services import rank


KEY = "ww_adult_advice"
ADVICE = {
    "STEALTH": ("stealth", "Wait for the wind to stir the leaves before you move. Stop when the woods go quiet."),
    "HUNTER": ("hunting", "Watch the grass at the entrance to a burrow. A vole may leave before you hear it move."),
    "FIGHTER": ("fighting", "Keep your weight over your back paws when you turn. It gives you somewhere to spring from."),
    "CLIMBER": ("climbing", "Test the branch with one paw before you trust it with your whole weight."),
    "RUNNER": ("running", "Save your longest strides for level ground. Short steps are safer when the path turns."),
    "TRACKER": ("tracking", "Check the edges of a print for crumbled dirt. Compare it with the soil beside it before deciding how fresh it is."),
    "NAVIGATOR": ("navigation", "Pick a landmark you can see looking back as well as forward. It makes the return journey easier."),
    "CAMP": ("den building", "Start the weave with the thickest stems. The soft ends can be tucked in once the wall holds."),
    "GUARDIAN": ("guarding", "Even if you know every bush by scent, listen for changes in the ordinary sounds around camp."),
    "TEACHER": ("teaching", "Ask what your pupil thinks went wrong before you demonstrate it again. Sometimes they're stuck on a different part."),
    "MEDIATOR": ("mediation", "Give each cat a chance to say what happened before you ask what they want to do about it."),
    "KIT": ("kit care", "Make the games take turns. A kit is more likely to wait if they know when their turn is coming."),
    "STORY": ("storytelling", "Describe the moment you remember best first. That tends to be the bit everyone wants to hear."),
    "HEALER": ("herb care", "Check for damp leaves before replacing herbs in storage. Keep the damp ones apart until they can be properly dried."),
    "SPEAKER": ("speaking", "Choose one thing you want the Clan to remember. Say it plainly, then give everyone a moment to take it in."),
    "CLEAN": ("fur care", "Work a burr loose from its edges instead of pulling the whole clump at once."),
}


def skills(cat):
    book = getattr(cat, "skills", None)
    return {skill.path.name: skill for skill in (getattr(book, "primary", None), getattr(book, "secondary", None)) if skill is not None}


def shared_expertise(learner, teacher):
    if (min(learner.moons, teacher.moons) < 12 or teacher is learner
            or "apprentice" in rank(learner) or "apprentice" in rank(teacher)):
        return None
    own, expertise = skills(learner), skills(teacher)
    choices = [path for path, skill in own.items() if path in ADVICE and path in expertise
               and expertise[path].points >= skill.points + 5 and expertise[path].points >= 10
               and skill.points < skill.point_range[1]
               and (path != "HEALER" or rank(teacher) == rank(learner) == "medicine cat")]
    return max(choices, key=lambda path: expertise[path].points - own[path].points, default=None)


def offer(teacher, player, owner, game):
    if not news.eligible(teacher, player, owner, game):
        return None
    group = current_group(player, game.clan)
    if group is None or group != current_group(teacher, game.clan):
        return None
    if any(not present(cat, owner, game) or cat.not_working() for cat in (teacher, player)):
        return None
    opinion = teacher.relationships.get(player.ID)
    if opinion is None or opinion.like < 0 or opinion.trust < 10:
        return None
    now = news.tick(game)
    previous = (player.history.beginning or {}).get(KEY)
    if previous is not None and (not isinstance(previous, dict) or type(previous.get("tick")) is not int or now - previous["tick"] < 4):
        return None
    path = shared_expertise(player, teacher)
    if path is None:
        return None
    return dict(teacher=teacher.ID, learner=player.ID, path=path, tick=now, group=group,
                label=f"Ask about {ADVICE[path][0]}.")


def conversation(teacher, player, owner, game, ticket):
    from .social_news_ui import META, choice

    if not ticket or ticket != offer(teacher, player, owner, game):
        return {META: {}, "intro": ["Let's talk another time."]}
    label, _ = ADVICE[ticket["path"]]
    return {META: {"adult_advice": ticket},
            "intro": [f"You've been thinking about {label}? I can tell you what I've learned, if you'd like."],
            "intro_choices": {"listen": choice("I'd like to hear it.", "listen"),
                              "leave": choice("Maybe another time.", "leave")},
            "listen": ["Let's talk another time."], "leave": ["Of course. Just ask when you're ready."]}


def teach(teacher, player, owner, game, ticket):
    from .life_events import brook_record_life
    from .leadership_journey import savepoint
    from .services import history_beginning
    from .lesson_progress import lesson_reward
    from integration.quarter_moon.rewards import apply
    from random import Random

    if not ticket or getattr(game, "_ww_weekly_turn_processing", False) or ticket != offer(teacher, player, owner, game):
        return "Let's talk another time."
    path = ticket["path"]
    skill = skills(player)[path]
    label, line = ADVICE[path]
    rng = Random(0)
    with savepoint(owner, game, rng, participants=(player, teacher), history_participants=(player, teacher),
                   journal_readonly=("records", "snapshot", "backup")):
        result = lesson_reward("Advice", player, teacher, skill, rng=rng, successful=True, max_experience=1, max_points=1)
        history_beginning(player)[KEY] = dict(ticket)
        text = f"{teacher.name} shared advice about {label} with {player.name}."
        relationship = teacher.relationships[player.ID]
        apply(game, relationship, "respect", 4)
        relationship.log.append(text)
        brook_record_life([teacher, player], game.clan.age, game.clan.name, "Advice from a Clanmate", text,
                          dict(ww_tick=ticket["tick"], path=path, teacher_id=teacher.ID, learner_ids=[player.ID],
                               knowledge_learned=[label], **result),
                          f"adult-advice:{player.ID}:{ticket['tick']}", observers=[teacher.ID, player.ID])
    return line + f" [You gained {result['native_gain']} {label} skill point{'s' if result['native_gain'] != 1 else ''}.]"
