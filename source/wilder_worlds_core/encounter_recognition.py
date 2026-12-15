from copy import deepcopy
from functools import wraps

from .hearing_jurisdiction import current_group


KNOWN = {
    "gen_misc_any_welcoming_strangermeeting1": "n_c:0, already known to c_n, limped into camp and requested a few nights "
    "of shelter while {PRONOUN/n_c:0/poss} wounds healed. c_n obliged.",
    "gen_misc_any_nothostile_strangermeeting1": "n_c:0, already known to c_n, requested a few days of shelter in c_n's "
    "sturdy camp while the incoming storm blew over. c_n obliged.",
    "gen_misc_any_hardtofind_kittypet2": "m_c finds n_c:0's familiar scent near the border, mixed with the smell "
    "of Twolegs. n_c:0 is already gone.",
    "gen_misc_any_hardtofind_rogue1": "m_c recognizes n_c:0's scent where prey has been hunted in c_n territory.",
    "multi_misc_any_hardtofind_rogue2": "m_c recognizes n_c:0's fresh scent on tracks crossing c_n's border.",
    "gen_misc_any_hardtofind_rogue3": "m_c finds prey blood and recognizes n_c:0's scent nearby.",
}
SCENTS = {
    "gen_misc_any_hardtofind_kittypet2": "m_c finds an unfamiliar cat's scent near the border, mixed with the smell "
    "of Twolegs. The cat is already gone, and m_c cannot identify them.",
    "gen_misc_any_hardtofind_rogue1": "m_c finds signs of hunting in c_n territory and an unfamiliar scent "
    "without a Clan scent. m_c memorizes it but cannot identify the cat.",
    "multi_misc_any_hardtofind_rogue2": "m_c finds tracks crossing c_n's border. The scent belongs to a cat without "
    "a Clan scent, but m_c cannot identify them.",
    "gen_misc_any_hardtofind_rogue3": "m_c finds prey blood and the unfamiliar scent of a cat without a Clan scent. "
    "m_c cannot identify the cat who left it.",
}
FAMILIAR_SCENTS = {
    "gen_misc_any_hardtofind_kittypet2": "m_c finds a familiar cat's scent near the border, mixed with the smell of Twolegs. "
    "The cat is already gone; m_c recognizes the scent but does not know their name.",
    "gen_misc_any_hardtofind_rogue1": "m_c finds signs of hunting in c_n territory and a familiar scent without a Clan scent. "
    "m_c recognizes it but does not know the cat’s name.",
    "multi_misc_any_hardtofind_rogue2": "m_c recognizes a familiar scent on tracks crossing c_n's border, "
    "but does not know the cat’s name.",
    "gen_misc_any_hardtofind_rogue3": "m_c finds prey blood and a familiar scent without a Clan scent. "
    "m_c recognizes it but does not know the cat’s name.",
}


def known(cat, group):
    from scripts.cat.enums import CatStanding

    standing = cat.status.get_standing_with_group(group) or ()
    return cat.status.is_lost(group) or any(
        value in standing for value in (CatStanding.KNOWN, CatStanding.MEMBER)
    )


def install(owner, game, cats):
    if owner.__dict__.get("_ww_encounter_recognition", False):
        return
    native_cast, native_execute = owner.handle_new_cats, owner.execute_event

    @wraps(native_cast)
    def cast(self, other_clan=None, *, encounter_group=None):
        self._ww_scent_source = None
        if self.event_id not in KNOWN or len(self.new_cat_attributes) != 1:
            return native_cast(self, other_clan, encounter_group=encounter_group)
        group = encounter_group or current_group(self.main_cat, game.clan)
        if group is None:
            return native_cast(self, other_clan, encounter_group=encounter_group)
        familiar = {cat.ID for cat in cats.all_cats.values() if known(cat, group)}
        standings = {
            identifier: deepcopy(
                cats.all_cats[identifier].status.get_standing_with_group(group)
            )
            for identifier in familiar
        }
        attributes = self.new_cat_attributes
        scent = self.event_id in SCENTS
        if scent:
            self.new_cat_attributes = [list(attributes[0]) + ["unknown"]]
        try:
            result = native_cast(self, other_clan, encounter_group=group)
        finally:
            self.new_cat_attributes = attributes
        if not self.new_cats or not self.new_cats[0]:
            return result
        guest = self.new_cats[0][0]
        if guest.ID in standings:
            record = next(
                (row for row in guest.status.standing_history if row["group"] == group),
                None,
            )
            if record is not None:
                record["standing"] = standings[guest.ID]
        identified = guest.ID in familiar
        recognized = False
        if scent:
            from .border_marks import familiar as recognizes_scent
            from .cat_recognition import knows_name
            from .outsider_scent_sources import capture

            recognized = recognizes_scent(self.main_cat, guest, game)
            identified = knows_name(self.main_cat, guest, group, game)
            self._ww_scent_source = capture(
                self,
                guest,
                group,
                cats,
                game,
                identified=identified,
                recognized=recognized,
            )
        if identified:
            self.text = KNOWN[self.event_id]
        elif scent:
            if guest.ID not in familiar:
                guest.status.make_standing_unknown(group)
            self.text = (FAMILIAR_SCENTS if recognized else SCENTS)[self.event_id]
            if "n_c:0" not in self.exclude_involved:
                self.exclude_involved = list(self.exclude_involved) + ["n_c:0"]
        return result

    @wraps(native_execute)
    def execute(self, *args, **kwargs):
        if self.event_id not in KNOWN:
            return native_execute(self, *args, **kwargs)
        excluded = self.exclude_involved
        try:
            return native_execute(self, *args, **kwargs)
        finally:
            self.exclude_involved = excluded

    owner.handle_new_cats, owner.execute_event = cast, execute
    owner._ww_encounter_recognition = True
