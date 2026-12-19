from collections import Counter


def prey_weights(config, biome, season):

    def entry(mapping, name):
        matches = [
            value
            for key, value in mapping.items()
            if str(key).casefold() == str(name).casefold()
        ]
        if len(matches) != 1:
            raise ValueError(
                "The hunting prey balance has no unique entry for " + str(name) + "."
            )
        return matches[0]

    return entry(entry(config, biome), season)


def balance(patrols, weights, frequency_adaptations, *, choose):
    sizes = ["very_small", "small", "medium", "large", "huge"]
    base = sizes.index(choose(sizes, weights=weights)[0])
    draws = [index for index, weight in enumerate(weights) if weight > 0]
    offsets = {}
    for name, frequency in frequency_adaptations.items():
        offsets.setdefault(frequency, int(name.split("_", 1)[0]))

    eligible = []
    matching_prey = False
    for patrol in patrols:
        ordinary_prey = Counter(
            outcome.prey[0]
            for outcome in patrol.success_outcomes
            if outcome.prey
            and not (outcome.stat_trait or outcome.stat_skill or outcome.stat_cluster)
        )
        if not ordinary_prey:
            eligible.append(patrol)
            continue

        most_common = max(ordinary_prey.values())
        preferred = {
            index
            for index, size in enumerate(sizes)
            if ordinary_prey[size] == most_common
        }
        offset = offsets.get(patrol.frequency, 0)

        while offset > 0 and not any(
            min(draw + offset, len(sizes) - 1) in preferred for draw in draws
        ):
            offset -= 1
        target = max(0, min(base + offset, len(sizes) - 1))
        if target in preferred:
            eligible.append(patrol)
            matching_prey = True

    return eligible if matching_prey else patrols
