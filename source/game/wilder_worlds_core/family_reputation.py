"""What a Clan can plausibly say about a parent's growing family."""
from html import escape
import random

from .hearing_jurisdiction import current_group
from .parentage_visibility import public_blood
from .services import history_beginning
from .young_parenthood import adjust

KEY = "ww_romantic_reputation"


def remember(parent, other, litter, mates):
    # One entry per publicly acknowledged litter. Never infer old mate status
    # from the cats' relationships after they have gone their separate ways.
    book = history_beginning(parent).setdefault(KEY, {})
    anchor = min(kit.ID for kit in litter)
    if anchor in book:
        return None
    book[anchor] = dict(partner=other.ID, kits=len(litter), mates=mates)
    return reputation(parent)


def reputation(parent):
    book = (parent.history.beginning or {}).get(KEY, {})
    partners = {row["partner"] for row in book.values()}
    outside = {row["partner"] for row in book.values() if not row["mates"]}
    return dict(kits=sum(row["kits"] for row in book.values()), litters=len(book),
                partners=len(partners), outside=len(outside),
                score=max(0, len(partners) - 1) + len(outside))


def comment(observer, parent, family, rng):
    """The same history can draw a joke, genuine concern, or disapproval."""
    name = str(observer.name)
    trait = str(observer.personality.trait).lower()
    many = family["partners"] >= 3
    if family["outside"] and family["partners"] > 1 and trait in ("strict", "righteous", "responsible", "loyal"):
        return rng.choice((
            f'{name} waits until the kits are asleep. “Some of those cats were never your mates. I hope you’ve at least promised to help with the kits.”',
            f'“Another litter?” {name} looks away. “It’s easy to say you care about a cat. I’d like to see you getting up to change the moss in all those nests.”',
            f'{name} lowers their voice. “I know you weren’t mates. That doesn’t mean you can leave the other parent to do all the work.”',
        )), {"trust": -2}
    if trait in ("loving", "compassionate", "patient", "thoughtful", "empathetic"):
        return rng.choice((
            f'“That’s a lot of little mouths,” {name} murmurs. “I’ll bring an extra mouse when I come back from hunting.”',
            f'{name} brushes your shoulder. “I like watching the older ones meet the little ones. All those big paws, and they’re so gentle.”',
        )), {"comfort": 1}
    if family["outside"] and family["partners"] > 1:
        return rng.choice((
            (f'“You know,” {name} murmurs, “the kits have a much easier time working out who their mother is than I do working out who your mate is.”'
             if parent.gender == "female" else f'“Another mother looking for you,” {name} says. “Before you ask, I’ve no idea which nest this time.”'),
            f'“I’ve given up guessing who your mate is,” {name} tells you. “Last time I congratulated the wrong cat.”',
            f'{name} tilts their head. “So when you said you and that cat were just friends, did you mean before the kits or after?”',
        )), {}
    if many and parent.gender == "female":
        return rng.choice((
            f'“I was trying to work out which kit takes after which father,” {name} says. “Then they all gave me that same look you’re giving me now.”',
            f'{name} stifles a purr. “Different fathers, and every litter still manages to inherit your yowl.”',
        )), {}
    if many:
        return rng.choice((
            f'“How many mothers have to call your name before you wake up?” {name} asks. “I could hear them from the warriors’ den.”',
            f'{name} gives your ear a flick. “I asked one of your kits where their mother was. Three others pointed in different directions.”',
        )), {}
    return rng.choice((
        f'{name} leans close. “If all your kits go on patrol together, who’s going to stay behind and guard the camp?”',
        f'“I tried counting your kits,” {name} says. “I ran out of toes on one paw and they wouldn’t keep still for the other.”',
        f'“Do you call them all by name?” {name} asks. “Or do you just shout ‘fresh-kill’ and wait?”',
    )), {}


def resemblance(kit, parent):
    left, right = kit.pelt, parent.pelt
    if getattr(left, "colour", None) and left.colour == getattr(right, "colour", None):
        return "the colour of the kit’s fur"
    if getattr(left, "white_patches", None) and left.white_patches == getattr(right, "white_patches", None):
        return "the pattern of white in the kit’s fur"
    if getattr(left, "name", None) in ("Tabby", "Mackerel", "Classic") and left.name == getattr(right, "name", None):
        return "the kit’s stripes"
    return None


def glimpse(actor, mother, litter, possible, cats):
    from scripts.event_class import Single_Event

    # A potential father can compare his own coat, without learning who else
    # the mother spent time with. The mother can recognise any of her partners.
    for kit in litter:
        for identifier in possible:
            cat = cats.get(identifier)
            if cat is None or actor not in (mother, cat):
                continue
            feature = resemblance(kit, cat)
            if not feature:
                continue
            if actor is mother:
                words = (f"As you lick one tiny head dry, {feature} makes you think of {cat.name}. "
                         "Could that be a clue to who fathered your litter?")
            else:
                words = (f"You lean closer to {mother.name}’s nest. There’s something familiar about {feature}. "
                         "Could you be looking at your own kit?")
            event = Single_Event(escape(words), ["relation"], [actor.ID, kit.ID, cat.ID if actor is mother else mother.ID])
            event._ww_event_unknown_fields = {"ww_private_thought": actor.ID}
            return event
    return None


def birth(game, cats, mother, row, newborns, *, rng=random):
    other = cats.get(row.get("second_parent"))
    if other is None or not newborns:
        return
    parents = {mother.ID, other.ID}
    litter = [cat for cat in newborns if {cat.parent1, cat.parent2} == parents]
    if not litter:
        return
    actor = game.clan.your_cat
    nearby = (actor and not actor.dead and actor.in_camp and mother.in_camp
              and current_group(mother, game.clan) == current_group(actor, game.clan)
              and not mother.dead and all(not kit.dead for kit in litter))
    if nearby and row.get("ww_possible_parents"):
        hint = glimpse(actor, mother, litter, row["ww_possible_parents"], cats)
        if hint:
            game.cur_events_list.append(hint)
    public = [kit for kit in litter if parents.issubset(public_blood(kit))]
    if not public:
        return
    mates = row.get("ww_parents_mates", other.ID in mother.mate and mother.ID in other.mate)
    for parent, partner in ((mother, other), (other, mother)):
        family = remember(parent, partner, public, mates)
        if not family or not nearby or actor is not parent:
            continue
        if family["kits"] < 6 and family["partners"] < 3:
            continue
        from scripts.cat.cats import Cat
        from scripts.event_class import Single_Event
        from .recovery_moments import present

        group = current_group(actor, game.clan)
        observers = [cat for cat in cats.values()
                     if cat.ID not in parents and cat.moons >= 12 and not cat.dead and not cat.faded
                     and group and current_group(cat, game.clan) == group
                     and present(cat, Cat, game) and actor.ID in cat.relationships]
        if not observers:
            continue
        speaker = rng.choice(observers)
        words, effects = comment(speaker, parent, family, rng)
        if effects:
            adjust(speaker, actor, effects, words)
        event = Single_Event(escape(words), ["relation"], [speaker.ID, actor.ID])
        event._ww_event_unknown_fields = {"ww_private_thought": actor.ID}
        game.cur_events_list.append(event)
