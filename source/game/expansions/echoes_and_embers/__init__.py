from . import mentorship

def register_mentorship(core, *, owner, game, dark_group, record, get_saved, set_saved):
    from .possession import install as install_possession
    install_possession(owner, game)
    from .vengeance_aid_presence import install_cat
    install_cat(owner, game)
    core.provide(mentorship.OWNER, 'echoes-and-embers.mentor-options', lambda cat: mentorship.candidates(cat, owner, game, dark_group))
    core.provide(mentorship.OWNER, 'echoes-and-embers.mentor-plan', lambda cat, mentor: mentorship.capture(cat, mentor, owner, game, dark_group))
    core.provide(mentorship.OWNER, 'echoes-and-embers.mentor-commit', lambda request: mentorship.commit(request, owner, game, record=record, get_saved=get_saved, set_saved=set_saved))
    from .vengeance_gathering import reveal
    core.provide(mentorship.OWNER, 'echoes-and-embers.gathering-reveal', lambda identifier: reveal(identifier, owner, game))
    from .vengeance_secrecy import CAPABILITY as SECRECY, dispatch
    core.provide(mentorship.OWNER, SECRECY, lambda action, report: dispatch(owner, game, action, report))
    from .occupation_refuge import context as refuge_context, disclose as refuge_disclose, inform_family as refuge_family_disclose
    core.provide(mentorship.OWNER, 'echoes-and-embers.refuge-context', lambda actor, destination: refuge_context(actor, destination, owner, game))
    core.provide(mentorship.OWNER, 'echoes-and-embers.refuge-disclose', lambda actor, leader, proof, identifier, escort_id=None: refuge_disclose(actor, leader, proof, identifier, owner, game, escort_id=escort_id))
    core.provide(mentorship.OWNER, 'echoes-and-embers.refuge-family-disclose', lambda actor, listeners, proof: refuge_family_disclose(actor, listeners, proof, owner, game))
    from .war_news import CAPABILITY, collect
    core.provide(mentorship.OWNER, CAPABILITY, lambda facts, announced: collect(owner, game, facts, announced))
    from . import companions, shared_training, waking
    from wilder_worlds_core.services import register_optional_callbacks
    register_optional_callbacks(game, {'native.dark_forest.waking': lambda: waking, 'native.dark_forest.companion': lambda first, second, source, rng: companions.response(first, second, game, source, rng), 'native.dark_forest.shared-training': lambda first, second: shared_training.shared(first, second, game)})
    from .leadership_enemies import plotting, ordinary_successor, ordinary_deputy
    from wilder_worlds_core.services import register_optional_callbacks
    register_optional_callbacks(game, {'native.leadership.plotting_enemies': lambda cat: plotting(owner, game, cat), 'native.leadership.ordinary_successor': lambda cat, group: ordinary_successor(owner, game, cat, group=group), 'native.leadership.ordinary_deputy': lambda cat, group: ordinary_deputy(owner, game, cat, group=group)})
