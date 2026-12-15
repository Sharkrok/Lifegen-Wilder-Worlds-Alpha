from .genetics import founder, inherit, phenotype, offspring_distribution


def register_rules(core):
    from .visibility_setting import options as starting_options

    core.provide(
        "colors-of-the-clans", "colors-of-the-clans.starting-options", starting_options
    )
    from .coat import forecast
    from .migration import plan, apply
    from .import_records import issues, copy_records

    for name, callback in [
        ("genetic-founder", founder),
        ("genetic-inheritance", inherit),
        ("genetic-phenotype", phenotype),
        ("genetic-probabilities", offspring_distribution),
    ]:
        core.provide("colors-of-the-clans", "colors-of-the-clans." + name, callback)
    core.provide("colors-of-the-clans", "colors-of-the-clans.coat-forecast", forecast)
    core.provide(
        "colors-of-the-clans", "colors-of-the-clans.plan-family-migration", plan
    )
    core.provide(
        "colors-of-the-clans", "colors-of-the-clans.apply-family-migration", apply
    )
    core.provide("colors-of-the-clans", "colors-of-the-clans.import-records", issues)
    core.provide(
        "colors-of-the-clans", "colors-of-the-clans.copy-records", copy_records
    )
