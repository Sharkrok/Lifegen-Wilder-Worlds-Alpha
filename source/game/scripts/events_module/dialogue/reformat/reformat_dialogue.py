import json
import re
import copy


DEBUG_KEY = "about_parent4"

def load_json(path):
    with open(path, 'r') as read_file:
        return json.loads(read_file.read())

def get_matches(abbrev, text):
    match = re.search(rf'(?:([A-Za-z]+)-)?{re.escape(abbrev)}(?:-([A-Za-z]+))?', text)
    full_abbrev = match.group(0)
    rel_addon = match.group(1)
    cluster_addon = match.group(2)

    return full_abbrev, rel_addon, cluster_addon

def debug_print(key, text):
    if DEBUG_KEY == key:
        print(text)

abbrev_convert = load_json("scripts/events_module/dialogue/reformat_resources/abbrev_convert.json")
resources = load_json("scripts/events_module/dialogue/reformat_resources/all_resources.json")

cluster_addons = resources["cluster_addons"]
skill_addons = resources["skill_addons"]
rel_addons = resources["rel_addons"]
rel_addon_convert = resources["rel_addon_convert"]

rel_tag_convert = resources["rel_tags"]
murder_tag_convert = resources["murder_tag_convert"]

file_names = resources["file_names"]
abbrev_list = resources["abbrev_list"]

taken_keys = {}

dialogue_json = load_json('scripts/events_module/dialogue/reformat/old_dialogue.json')

new_dialogue_dict = {}

for dkey, dialogue_block in dialogue_json.items():
    if dkey not in taken_keys:
        taken_keys.update({dkey: 1})
        dialogue_key = dkey
    else:
        taken_keys[dkey] += 1
        dialogue_key = dkey + "_" + str(taken_keys[dkey])
    RANDOM_CATS = []

    RANDOM_CATS_DICT = {}

    CAT_DICT = {}

    SEASON = []
    BIOME = []
    CAMP = []
    FREQUENCY = 2
    TAGS = []
    RELATIONSHIPS = []
    MURDER = {}

    SCENES = {}

    abbrevs_done = []

    for key, block in dialogue_block.items():
        if key in ["y_c", "t_c"]:
            CAT_DICT[key] = dialogue_block[key]

        elif key == "season":
            season_convert = {
                "new-leaf": "newleaf",
                "leaffall": "leaf-fall",
                "leafbare": "leaf-bare",
                "green-leaf": "greenleaf"
            }
            for season in dialogue_block[key]:
                check = season.lower()
                if check in season_convert:
                    SEASON.append(season_convert[check])
                else:
                    SEASON.append(check)

        if key == "biome":
            BIOME = dialogue_block[key]

        if key == "camp":
            CAMP = dialogue_block[key]

        elif key == "season":
            new_season = []
            for season in dialogue_block[key]:
                season = season.lower()
                convert_dict = {
                    "new-leaf": "newleaf",
                    "green-leaf": "greenleaf",
                    "leaffall": "leaf-fall",
                    "leafbare": "leaf-bare"
                }
                if season in convert_dict:
                    new_season.append(convert_dict[season])
                else:
                    new_season.append(season)
            SEASON = new_season

        elif key == "tags":
            murder_tags = []
            new_murder_dict = {
                "victim": {
                    "cat": "",
                    "success": None
                },
                "accomplice": {
                    "cat": "",
                    "success": None
                },
                "discovered": None
            }
            for tag in dialogue_block[key]:
                if tag in murder_tag_convert:
                    murder_tags.append(tag)
                    convert = murder_tag_convert[tag]
                    for item in convert:
                        if isinstance(convert[item], dict):
                            for item2 in convert[item]:
                                new_murder_dict[item][item2] = convert[item][item2]
                        else:
                            new_murder_dict[item] = convert[item]
                else:
                    if tag == "reject":
                        TAGS.append("reject")

            for new_item in new_murder_dict.copy():
                if isinstance(new_murder_dict[new_item], dict):
                    for subitem in new_murder_dict[new_item].copy():
                        if not new_murder_dict[new_item][subitem]:
                            new_murder_dict[new_item].pop(subitem)
                else:
                    if not new_murder_dict[new_item]:
                        new_murder_dict.pop(new_item)

            for item in new_murder_dict.copy():
                if not new_murder_dict[item]:
                    new_murder_dict.pop(item)

            MURDER = new_murder_dict

        elif key == "relationship":
            for tag in dialogue_block[key]:
                located = False
                if ("min_" in tag) or ("max" in tag):
                    if "platonic" in tag:
                        new_tag = tag.replace("platonic", "like")
                    elif "romantic" in tag:
                        new_tag = tag.replace("romantic", "romance")
                    else:
                        new_tag = tag
                elif tag in rel_tag_convert:
                    new_tag = rel_tag_convert[tag]
                else:
                    print("Unknown rel tag:", tag)
                    new_tag = tag
                for rel in RELATIONSHIPS:
                    if (
                        "y_c" in rel["cats_to"] and
                        "t_c" in rel["cats_from"]
                    ):
                        located = True
                        rel["relationship"].append(new_tag)
                if not located:
                    RELATIONSHIPS.append(
                        {
                            "cats_from": ["t_c"],
                            "cats_to": ["y_c"],
                            "relationship": [new_tag]
                        }
                    )


        elif isinstance(block, list):
            SCENES[key] = []
            for line in block:
                for lone_abbrev in abbrev_list:
                    new_cat_info = {}
                    if lone_abbrev in line:
                        abbrevs_done.append(lone_abbrev)
                        full_abbrev, rel_addon, cluster_addon = get_matches(lone_abbrev, line)
                        
                        if lone_abbrev == "r_c" and "r_c1" in abbrevs_done:
                            continue
                        if lone_abbrev == "r_w" and "r_w1" in abbrevs_done:
                            continue

                        if full_abbrev not in RANDOM_CATS:
                            RANDOM_CATS.append(full_abbrev)

                        random_cat_index = RANDOM_CATS.index(full_abbrev)
                        random_cat_abbrev = f"r_c:{random_cat_index}"
                        RANDOM_CATS_DICT[full_abbrev] = random_cat_abbrev


                        new_cat_info = copy.deepcopy(abbrev_convert[lone_abbrev])

                        line = line.replace(full_abbrev, random_cat_abbrev)

                        if "relationship" in new_cat_info:
                            if lone_abbrev in new_cat_info["relationship"]["cats_from"]:
                                new_cat_info["relationship"]["cats_from"].remove(lone_abbrev)
                                new_cat_info["relationship"]["cats_from"].append(random_cat_abbrev)
                            if lone_abbrev in new_cat_info["relationship"]["cats_to"]:
                                new_cat_info["relationship"]["cats_to"].remove(lone_abbrev)
                                new_cat_info["relationship"]["cats_to"].append(random_cat_abbrev)

                        if "murder" in new_cat_info:
                            MURDER["victim"] = random_cat_abbrev
                            new_cat_info.pop("murder")

                        if rel_addon:
                            if "relationship" in new_cat_info:
                                if "relationship" in new_cat_info["relationship"]:
                                    if (
                                        rel_addon_convert[rel_addon]
                                        not in
                                        new_cat_info["relationship"]["relationship"]
                                        ):
                                        new_cat_info["relationship"]["relationship"].append(
                                            rel_addon_convert[rel_addon]
                                            )
                                else:
                                    new_cat_info["relationship"]["relationship"] = [
                                        rel_addon_convert[rel_addon]
                                        ]
                            else:
                                new_cat_info["relationship"] = {
                                    "cats_from": ["t_c"],
                                    "cats_to": [random_cat_abbrev],
                                    "relationship": [rel_addon_convert[rel_addon]]
                                }

                        if cluster_addon:
                            if cluster_addon in cluster_addons:
                                if "cluster" in new_cat_info:
                                    if cluster_addon not in new_cat_info["cluster"]:
                                        new_cat_info["cluster"].append(cluster_addon)
                                else:
                                    new_cat_info["cluster"] = [cluster_addon]
                            elif cluster_addon in skill_addons:
                                if "skill" in new_cat_info:
                                    if cluster_addon not in new_cat_info["skill"]:
                                        new_cat_info["skill"].append(f"{cluster_addon.upper()},1")
                                else:
                                    new_cat_info["skill"] = [f"{cluster_addon.upper()},1"]

                        CAT_DICT[random_cat_abbrev] = new_cat_info

                SCENES[key].append(line)

            for cat, block in CAT_DICT.items():
                if "relationship" in block:
                    RELATIONSHIPS.append(block["relationship"])
                    block.pop("relationship")

        elif isinstance(block, dict) and "_choices" in key:
            SCENES[key] = block
            for choice_key, choice_block in block.items():
                line = choice_block["text"]
                for lone_abbrev in abbrev_list:
                    if lone_abbrev in line:

                        full_abbrev, rel_addon, cluster_addon = get_matches(lone_abbrev, line)

                        if full_abbrev not in RANDOM_CATS:
                            RANDOM_CATS.append(full_abbrev)
                        random_cat_index = RANDOM_CATS.index(full_abbrev)
                        random_cat_abbrev = f"r_c:{random_cat_index}"
                        RANDOM_CATS_DICT[full_abbrev] = random_cat_abbrev

                        line = line.replace(full_abbrev, random_cat_abbrev)
                SCENES[key][choice_key]["text"] = line
        elif isinstance(block, dict) and "_scene_effects" in key:
            
            SCENES[key] = block

    new_block = {}
    if BIOME:
        new_block["biome"] = BIOME
    if CAMP:
        new_block["camp"] = CAMP
    if SEASON:
        new_block["season"] = SEASON
    if FREQUENCY:
        new_block["frequency"] = FREQUENCY

    for key, item in CAT_DICT.items():
        if "cats" not in new_block:
            new_block["cats"] = {}
        if item:

            for constraint in item.copy():
                if constraint == "shunned":
                    if item["shunned"] == "any":
                        item["standing"] = ["member", "shunned"]
                    elif item["shunned"] is True:
                        item["standing"] = ["shunned"]
                    item.pop("shunned")
                if constraint == "forgiven":
                    if item["forgiven"] == "any":
                        item["forgiven"] = ["member", "forgiven"]
                    elif item["forgiven"] is True:
                        item["standing"] = ["forgiven"]
                    item.pop("forgiven")

                if constraint == "status":
                    item["rank"] = item[constraint]
                    item.pop(constraint)
                if constraint == "dead":
                    for tag in item["dead"]:
                        min_moons = None
                        max_moons = None
                        found = False
                        if "deadfor" in tag:
                            found = True
                            min_max = tag.split("_")[0]
                            moons = tag.split("_")[-1]
                            item["dead"].remove(tag)

                            if min_max == "min":
                                min_moons = int(moons)
                            elif min_max == "max":
                                max_moons = int(moons)
                        if found:
                            if not min_moons:
                                min_moons = 0
                            if not max_moons:
                                max_moons = -1
                            item["min_max_dead_moons"] = [min_moons, max_moons]
                    item["residence"] = item[constraint]
                    item.pop(constraint)

        new_block["cats"][key] = item
    if RELATIONSHIPS:
        new_block["relationships"] = RELATIONSHIPS
    
    if MURDER:
        new_block["recent_murder"] = MURDER

    if TAGS:
        new_block["tags"] = TAGS
    for key, item in SCENES.items():
        new_block[key] = item

    new_dialogue_dict.update({dialogue_key: new_block})

    file_path = 'scripts/events_module/dialogue/reformat/new_dialogue.json'


    text = json.dumps(new_dialogue_dict, indent=4)


    with open(file_path, "w") as f:
        f.write(text)
