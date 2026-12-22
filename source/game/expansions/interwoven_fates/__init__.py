def register_rules(core):
    from .joining_attendance import appointments as trial_appointments
    from .joining_arrival import appointments as arrival_appointments

    core.provide(
        "interwoven-fates",
        "interwoven-fates.trial-appointments",
        lambda cat, game: (
            trial_appointments(cat, game) + arrival_appointments(cat, game)
        ),
    )
    core.provide(
        "interwoven-fates", "interwoven-fates.arrival-reports", arrival_appointments
    )
    from .cross_clan_disclosure import managed_courtship, public_mates, public_separation

    core.provide("interwoven-fates", "interwoven-fates.managed-courtship", managed_courtship)
    core.provide("interwoven-fates", "interwoven-fates.public-mates", public_mates)
    core.provide("interwoven-fates", "interwoven-fates.public-separation", public_separation)
    from .company_confidences import account, mate_known, known_connections, confirmed_partners

    core.provide("interwoven-fates", "interwoven-fates.confirmed-partners", confirmed_partners)

    core.provide("interwoven-fates", "interwoven-fates.company-account", account)
    core.provide("interwoven-fates", "interwoven-fates.mate-known", mate_known)
    core.provide(
        "interwoven-fates", "interwoven-fates.known-connections", known_connections
    )
    from .weekly_meetings import private_pair

    core.provide("interwoven-fates", "interwoven-fates.private-pair", private_pair)
    from .weekly_meetings import (
        options as weekly_options,
        available as weekly_available,
        complete as weekly_complete,
    )

    for name, callback in (
        ("options", weekly_options),
        ("available", weekly_available),
        ("complete", weekly_complete),
    ):
        core.provide(
            "interwoven-fates", "interwoven-fates.weekly-meeting-" + name, callback
        )
    from .meeting_sessions import (
        preview as meeting_preview,
        start as meeting_start,
        step as meeting_step,
        session as meeting_session,
    )

    for name, callback in (
        ("preview", meeting_preview),
        ("start", meeting_start),
        ("step", meeting_step),
        ("session", meeting_session),
    ):
        core.provide(
            "interwoven-fates", "interwoven-fates.weekly-meeting-" + name, callback
        )
    from .allegiance import error as allegiance_error

    core.provide(
        "interwoven-fates", "interwoven-fates.allegiance-error", allegiance_error
    )
    from .mate_declaration import accept as accept_declaration

    core.provide(
        "interwoven-fates", "interwoven-fates.accept-declaration", accept_declaration
    )
    from .cross_clan_pregnancy import public_mating_pairs
    from .courtship import border_partner

    core.provide(
        "interwoven-fates", "interwoven-fates.public-mating-pairs", public_mating_pairs
    )
    core.provide("interwoven-fates", "interwoven-fates.border-partner", border_partner)
    from .gathering_witness import candidates, witness

    core.provide(
        "interwoven-fates", "interwoven-fates.gathering-witness-candidates", candidates
    )
    core.provide("interwoven-fates", "interwoven-fates.gathering-witness", witness)
    from .rescue import reward as rescue_reward

    core.provide("interwoven-fates", "interwoven-fates.rescue-bond", rescue_reward)
    from .qpr import offer, respond, end, state
    from .import_records import issues, copy_records
    from .dialogue import qpr_text
    from .cross_clan_validation import issues as cross_clan_issues

    for name, callback in [
        ("offer", offer),
        ("respond", respond),
        ("end", end),
        ("state", state),
    ]:
        core.provide("interwoven-fates", "interwoven-fates.qpr-" + name, callback)
    core.provide("interwoven-fates", "interwoven-fates.import-records", issues)
    core.provide("interwoven-fates", "interwoven-fates.copy-records", copy_records)
    core.provide("interwoven-fates", "interwoven-fates.qpr-dialogue", qpr_text)
    core.provide(
        "interwoven-fates",
        "interwoven-fates.cross-clan-import-records",
        cross_clan_issues,
    )
