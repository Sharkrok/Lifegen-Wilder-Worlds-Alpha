# An apprentice can cross a perfectly clear border. Only reports about
# the scent line itself tell us whether the Clans agree on its location.
OPEN = ("disputed", "unclear")
MARKS = (*OPEN, "agreed", "renewed", "flood")

_OPENINGS = {
    "bch_bord_solohostile1": "02a23bcc4296a429db6e8ce19e544be1d82d4ff66d90ce11c18ac126fdcc28ae",
    "bch_bord_soloneutral1": "99fa5e078d2cf8ed2dbf00e9315fe4ad8d76050b38ed4524a2dd3b006886a9c6",
    "dst_bord_soloneutral1": "95f52f780e29c682be63275c7976ba71ed25cb58ca5bbad749cdbb967e7ab4e5",
    "fst_bord_solohostile1": "50d1aec985bc2d1367f7a031a4fabe5d0a118e90e723af0ecff173ddff7700d3",
    "fst_bord_soloneutral1": "50d1aec985bc2d1367f7a031a4fabe5d0a118e90e723af0ecff173ddff7700d3",
    "gen_bord_solo_allies1": "e22918d96656fd6fcbe38f1634dd8b15d660d594b81b7137844fd21d00eb72d4",
    "mtn_bord_solohostile1": "d89aa9c49db04012ecb8e1b51a6da61eaeb9a24d3eccc2dd61f27cfe9fad22f9",
    "mtn_bord_soloneutral1": "d89aa9c49db04012ecb8e1b51a6da61eaeb9a24d3eccc2dd61f27cfe9fad22f9",
    "pln_bord_solohostile1": "0e910ea527b8c172c773006769f188a50980533b2d74db46e9fbdbaf1e93a26d",
    "pln_bord_soloneutral1": "0e910ea527b8c172c773006769f188a50980533b2d74db46e9fbdbaf1e93a26d",
    "wtlnd_bord_solohostile1": "4725711dc061206a06a17d16513e5082c746fbf4e84bc42812d6d9ceda507af1",
    "wtlnd_bord_soloneutral1": "4725711dc061206a06a17d16513e5082c746fbf4e84bc42812d6d9ceda507af1",
}

_HOSTILE = {key for key in _OPENINGS if key.endswith("_solohostile1")}
_NEUTRAL = {key for key in _OPENINGS if key.endswith("_soloneutral1")}

_ENDINGS = {
    "0f1a5908474ae2e5added8d77597ca84fbd6d05ff35a6e86b05bfeb513072934": (
        _NEUTRAL, True, "agreed",
        "Both patrols found an old scratch under the new marks. We agreed on the "
        "boundary with {clan} and marked our side.",
    ),
    "e09e5b4d3f08f4c079795d64bd0c399aea879990a548dc5a312f59c9aa13b04e": (
        _HOSTILE, True, "agreed",
        "{clan}'s deputy and our patrol checked the old marks together and agreed on the "
        "boundary.",
    ),
    "7f758d0ea624ec2ae3bee18225e2a0c6828b741df3db5e6ac2719dd55d0574c9": (
        _HOSTILE, True, "agreed",
        "{clan}'s leader and our patrol checked the old marks together and agreed on the "
        "boundary.",
    ),
    "61a35ea32fd71f09c388eb81df239bc883995c4ee7e2959597f9efa07da94576": (
        _NEUTRAL, False, "disputed",
        "The patrol from {clan} remembered the border differently than ours did. "
        "Both patrols agreed to bring the question back to camp.",
    ),
    "e6982ba0fb2909a5888d61029aacb288acc6815861f87eda1360b4ad27988e2f": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, False, "disputed",
        "Neither side would give ground, even after the patrol from {clan} pointed out an "
        "older mark.",
    ),
    "46f880bac25890e8e277876a97155759a6b300e9481d606101775a095c1bc498": (
        _HOSTILE, False, "disputed",
        "Our patrol and {clan}'s deputy backed away from a disputed mark before a fight "
        "broke out.",
    ),
    "5bdf9887f2bc6d2b724895bdded3608dbbce0c22dd683afce045502c02185476": (
        _HOSTILE, False, "disputed",
        "Our patrol and {clan}'s leader parted without settling where the border lies.",
    ),
    "559d22dff9b4b55ed52bac00726ed0c92177997f0be01e33af675d3481743284": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "disputed",
        "A fight broke out over a disputed mark. {clan}'s deputy clawed our patrol member.",
    ),
    "c45fd7856101eada0733557b284dd4d7884c50157f7fae8edad42049dfd695cf": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "disputed",
        "A fight broke out over a disputed mark. {clan}'s leader clawed our patrol member.",
    ),
    "7e288ad73469762fe087a27483957012a512f98ba8bc285f9189cdcaa5913775": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, False, "unclear",
        "Our patrol couldn't tell where the border with {clan} ran and left part of it "
        "unmarked.",
    ),
    "325471f25198aa4c82560a493128f402f07d527d35294a3b033edc0b6ed526a6": (
        {"wtlnd_bord_soloneutral1"}, False, "unclear",
        "Our patrol couldn't tell where the border with {clan} ran and left part of it "
        "unmarked.",
    ),
    "4148fc6673f65161034f4206f7a378dec370c8b60f0fd56083bd2479b675ad65": (
        {"gen_bord_solo_allies1"}, False, "unclear",
        "Our patrol couldn't tell where the border with {clan} ran and left part of it "
        "unmarked.",
    ),
    "a5e2dd878e74a291e693491f720cf769556e4aba354dfaa206d52cd4f88836f1": (
        _HOSTILE, False, "unclear",
        "Two sets of scent marks run too close together along the border with {clan}. No "
        "one was there to settle which line to follow.",
    ),
    "d755e10a42745ec6c8c2ad0950dcfc1495e53f66c0b4139260613aea40564399": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, True, "crossing",
        "Our patrol walked an apprentice from {clan} back to their mentor after finding "
        "them on our side with prey.",
    ),
    "e77edc5a41501af7c98019e2abf19f2035e8fe611e9701712f92e0f1802412a8": (
        _NEUTRAL, True, "crossing",
        "Our patrol caught an apprentice from {clan} hunting on our side. The apprentice "
        "ran back to their mentor.",
    ),
    "da89b8fdedac15895361849fde2c02da75e6f20630238e34b7ffd0198375fd59": (
        {"wtlnd_bord_soloneutral1"}, True, "crossing",
        "Our patrol spotted an apprentice from {clan} carrying prey on our side of the "
        "border and sent them home.",
    ),
    "2cab921ebd93c8771029cc8a676d59a41c5405ea20d452be9d05bfda7feccfcc": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, False, "recovered",
        "An apprentice from {clan} left prey on our side of the border. Our patrol brought "
        "it back to camp.",
    ),
    "5aecae04bfa9ab242306ec71c02cb25b64690f63926e12c4444bd2d6ecc876a9": (
        _HOSTILE, False, "recovered",
        "An apprentice from {clan} left prey on our side of the border. Our patrol brought "
        "it back to camp.",
    ),
    "adbbc3c6499a86c225fdf636187b1ac7c8804ea13c9da7b5a2df4c2e1bdc7047": (
        {"gen_bord_solo_allies1"}, True, "recovered",
        "Our patrol caught a cat from {clan} hunting on our side and brought the abandoned "
        "prey back to camp.",
    ),
    "6800bcaf40fb1fb63ecd4a370d85eccd87b199a40326a282a3340a43e81d5c5e": (
        {"gen_bord_solo_allies1"}, True, "crossing",
        "Our patrol escorted an apprentice hunting on our side back to their mentor in "
        "{clan}. Their mentor promised to show them the boundary again.",
    ),
    "c1de294399618d127d6d9865c68a4906a034b0dbc3711cedc88abe791f8d9a90": (
        {"gen_bord_solo_allies1"}, True, "crossing",
        "Our patrol found an apprentice hunting on our side. Their mentor in {clan} "
        "apologized.",
    ),
    "5f542b612c57ed1b02a3438ef31712e83e2dd601d5308df6da9ca15d42523747": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, True, "crossing",
        "An apprentice from {clan} said they'd missed the scent line. Our patrol found them "
        "with prey and walked them back to their mentor.",
    ),
    "c07068200c49c1366e261a05ffe2c2d5cf2181cd6b61d1f1667cebe4fa67fbf2": (
        _HOSTILE, True, "crossing",
        "An apprentice from {clan} said they'd missed the scent line. Our patrol found them "
        "with prey and walked them back to their mentor.",
    ),
    "c97c1e430f7513442a560e3d71c1da2d6753c43e342c5889f315d6fa2453d167": (
        _HOSTILE, True, "crossing",
        "An apprentice from {clan} said they'd missed the scent line. Our patrol found them "
        "with prey and walked them back to their mentor.",
    ),
    "5d20ba1fd8b0b73b482c69224f903a7a6d2e6d7e2044ae00dcdcf1149758fc79": (
        {"wtlnd_bord_solohostile1"}, True, "crossing",
        "An apprentice from {clan} said they'd missed the scent line. Our patrol found them "
        "with prey and walked them back to their mentor.",
    ),
    "b3b292aed4ebd7bdacafdc286a8685a788dd6f82d161a47dc73abf76a5357304": (
        _HOSTILE, False, "crossing",
        "Our patrol chased an apprentice carrying prey back to the border with {clan}. "
        "Their mentor was waiting on the other side.",
    ),
    "dd65cdac2bc525deb4c32766bfdddad1e11db52411d7f646823c03cc4de31b60": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, False, "overstep",
        "Our patrol marked land on {clan}'s side of the border and came home wounded after "
        "a fight.",
    ),
    "6657378fd9e34cfc72405cf2cad577272d9825b4a643eb7662687de106f10cca": (
        _NEUTRAL - {"wtlnd_bord_soloneutral1"}, False, "overstep",
        "Our patrol marked land on {clan}'s side of the border and came home wounded after "
        "a fight.",
    ),
    "24988d24fc6afe9e40afba39bb9c55fb520946097babffd1db4cf6ee8d75e2dc": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "overstep",
        "Our patrol marked land on {clan}'s side of the border and came home wounded after "
        "a fight.",
    ),
    "0f91ce5d3395f538b5b848a1f6938c6eef22d45d561ceff09ef295c2e518a104": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "overstep",
        "Our patrol marked land on {clan}'s side of the border and came home wounded after "
        "a fight.",
    ),
    "874b4a21b917f4f5b34be57598f89742d0b49efa9672abca90ef193ee46d6eb6": (
        {"gen_bord_solo_allies1"}, False, "overstep",
        "Our patrol marked land on {clan}'s side by mistake, apologized and withdrew.",
    ),
    "64c62e3c2f6686e641f068192e17f752e3e0b2878c7e4416d7d98a5f44e3f243": (
        {"gen_bord_solo_allies1"}, False, "overstep",
        "Our patrol left a mark on {clan}'s side. After an argument, both cats agreed to "
        "back away.",
    ),
    "dedd03c94cd93d13877a7dc5f582be5acc8154f23b7d2461e6b57628a8cf6c1e": (
        {"gen_bord_solo_allies1"}, False, "clash",
        "A cat from {clan} clawed our patrol member and drove them away when they stopped "
        "to trade news.",
    ),
    "0ca1112e922bf72f9377ccf2f6070482bd661119b719bcc706c795964f8f1cd2": (
        _HOSTILE, False, "clash",
        "A warrior from {clan} rushed across the scent line and attacked our patrol.",
    ),
    "5e706aa35e633bc92ac3e0fc28486532f4dfce6ea82deae636f15641383ba32a": (
        {"wtlnd_bord_solohostile1"}, False, "clash",
        "A warrior from {clan} rushed across the scent line and attacked our patrol.",
    ),
    "330417506903b01d5c0ce8ad98dd97f6829db4a4e868d96f783626ec163e98e8": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "clash",
        "{clan}'s leader attacked our patrol at the border.",
    ),
    "5b03e7ce241c8986853ac78b1d3a7bf06442469594bff8e2642446169bec8f32": (
        {"gen_bord_solo_allies1"}, False, "clash",
        "{clan}'s leader attacked our patrol at the border.",
    ),
    "0365d46b08fdb8c00e27d9a35dbc695ecab8ea96ad2663acadec9631e82fdedf": (
        {"wtlnd_bord_soloneutral1"}, False, "clash",
        "A cat from {clan} rushed out of the reeds and cut off the way home.",
    ),
    "a42b234b15a867fdc1822473ae333545cd465cd2f1f88d9e611846c7d8a4ad0e": (
        {"wtlnd_bord_soloneutral1"}, False, "clash",
        "Our patrol was ambushed at the edge of the reeds along the border with {clan}.",
    ),
    "0a5986b2597e458098da0bbaf193e010968ccf3b367dd95c8586c4220d5ec2d1": (
        _HOSTILE, False, "clash",
        "Our patrol member lost their temper and a fight broke out with a warrior from "
        "{clan}.",
    ),
    "90821a3585030cffb110cc8546d4f847d4553c484712c3114425925df7fd45ad": (
        _HOSTILE, False, "clash",
        "Our patrol member lost their temper and a fight broke out with a warrior from "
        "{clan}.",
    ),
    "ba2448b64e1613f65ad4ae852a5f55bdb02ed49c4fa30448e090f57432f20084": (
        _HOSTILE - {"wtlnd_bord_solohostile1"}, False, "clash",
        "A quarrel with a cat from {clan} turned into a fight. Our patrol member was "
        "wounded.",
    ),
    "936734eb19738ed3e2e26d4610b8ea698018aded0d9cb6e8aadb1c2daf926bee": (
        {"wtlnd_bord_soloneutral1"}, True, "flood",
        "Flooding washed away the marks along the border with {clan}. Our patrol renewed "
        "them.",
    ),
    "04d22c3d480ba21b20f51946d0b8474e31e721ea707366b78372cab04b8cf027": (
        {"wtlnd_bord_solohostile1"}, True, "flood",
        "Flooding washed away the marks along the border with {clan}. Our patrol renewed "
        "them.",
    ),
    "b1e765a971a9f1bf263b5e8759eb62d7f2073b78110a3d1c9fc9b5f899843ab7": (
        {"bch_bord_solohostile1", "bch_bord_soloneutral1"}, True, "renewed",
        "Sea spray washed away the marks along the coast. Our patrol marked the border with "
        "{clan} again.",
    ),
    "b2be6f681e5ae21a9a65252813aa6f14002b43c5e02c29b14631488bc39a7492": (
        {"dst_bord_soloneutral1"}, True, "renewed",
        "A dust storm wiped out the marks along the border with {clan}. Our patrol renewed "
        "them.",
    ),
    "991a8d45738a5f13937ff74e295b5e01304ed1f25559dd10732846730c260965": (
        {"fst_bord_solohostile1", "fst_bord_soloneutral1"}, True, "renewed",
        "Our patrol renewed the marks where the spray from the rapids washes them away.",
    ),
    "ea17972ea101cd64e98ba1faa87325a1b087c636bd350ab272e6a657e4bf619e": (
        {"mtn_bord_soloneutral1"}, True, "renewed",
        "The ground slipped under the trail. Our patrol renewed the marks along the border "
        "with {clan}.",
    ),
    "4b94f5b56e5976b017579760f8b26486fcfb19cc38d62522559c1b3dc7dc8b17": (
        {"mtn_bord_solohostile1"}, True, "renewed",
        "The ground slipped under the trail. Our patrol renewed the marks along the border "
        "with {clan}.",
    ),
    "2dc18dc75d6bb1ca5cf8095afb4619798e611416ebb84af99e1c95cca938a6ea": (
        {"pln_bord_soloneutral1"}, True, "renewed",
        "A buffalo herd churned up the grass along the border with {clan}. Our patrol "
        "marked it again.",
    ),
    "e70ceb66a7d58d28242490636a1c2a369d63bc5c160b6663c909457d791a4fad": (
        {"pln_bord_solohostile1"}, True, "renewed",
        "A buffalo herd churned up the grass along the border with {clan}. Our patrol "
        "marked it again.",
    ),
    "0a63661dc0ea2393334bb430c974ac285a8b7d49d52c227ffd6bec09bcb98225": (
        {"gen_bord_solo_allies1"}, True, "renewed",
        "Our patrol renewed the marks on the bare stone along the border with {clan}.",
    ),
}


def valid_boundary(row):
    signature = row.get("source_contract")
    ending = _ENDINGS.get(signature) if isinstance(signature, str) else None
    return (
        ending is not None
        and row.get("patrol_id") in ending[0]
        and row.get("success") is ending[1]
        and row.get("boundary") == ending[2] in MARKS
        and row.get("public") is True
        and "border" in row.get("patrol_types", ())
        and row.get("path") == "proceed"
        and "border_group" in row
        and type(row.get("week")) is int and 0 <= row["week"] < 4
        and isinstance(row.get("source_journal"), str)
        and row["id"] == "journal|" + row["source_journal"]
    )


def finding(source):
    event = source["patrol_id"]
    neighbor = source.get("neighbor")
    if (
        event not in _OPENINGS
        or source.get("intro_contract") != _OPENINGS[event]
        or source["path"] != "proceed"
        or not neighbor
        or neighbor["group"] == source["group"]
        or "border" not in source.get("patrol_types", ())
        or len(source["participants"]) != 1
    ):
        return None
    ending = _ENDINGS.get(source["source_contract"])
    if not ending or event not in ending[0] or source["success"] is not ending[1]:
        return None

    _, _, kind, story = ending
    other = neighbor["name"].removesuffix("Clan") + "Clan"
    topics = ["territory", "diplomacy"]
    if kind == "flood":
        topics.append("hazard")
    if kind == "recovered":
        topics.append("resources")
    return kind, story.format(clan=other), topics
