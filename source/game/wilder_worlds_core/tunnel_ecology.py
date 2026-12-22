from .clan_relations import groups
from .hearing_jurisdiction import current_group
from .wildlife_patrols import environment
from .services import optional_callback, rank
from .hearing_jurisdiction import shunned


def context(patrol, owner, game):

    leader = getattr(patrol, "patrol_leader", None)
    cats = getattr(patrol, "patrol_cats", ())
    if (
        leader is None
        or leader not in cats
        or any(
            cat is None
            or cat.dead
            or getattr(cat, "faded", False)
            or owner.all_cats.get(str(cat.ID)) is not cat
            for cat in cats
        )
    ):
        return None
    group = current_group(leader, game.clan)
    if group is None or any(current_group(cat, game.clan) != group for cat in cats):
        return None
    territory = groups(game.clan)[group]
    biome = getattr(territory, "override_biome", None) or getattr(
        territory, "biome", ""
    )
    camp = getattr(territory, "camp_bg", "")
    return environment(patrol, game, biome, camp)


def supports(animal, view):

    if view is None:
        return False
    if animal == "burrowing owl":
        return view["theme"] in ("prairie", "desert", "farm")
    if animal == "rabbit":
        return bool({"rabbit", "cottontail", "young jackrabbit"} & set(view["prey"]))
    return animal in view["prey"] or animal in view["predators"]


def allowed(event, patrol, owner, game, choices):
    if event.patrol_id in TRAINING:
        return training_allowed(event, patrol, owner, game, choices)
    spec = REVIEWED.get(event.patrol_id)
    if spec is None:
        return True
    return (
        choices.contract(choices._authored_event(event)) == spec["contract"]
        and context(patrol, owner, game) is not None
    )


def permits(patrol, outcome, owner, game, choices):

    event = patrol.patrol_event
    if event.patrol_id in TRAINING:
        from .winter_patrols import herb_signature

        return (
            training_allowed(event, patrol, owner, game, choices)
            and herb_signature(outcome) in TRAINING[event.patrol_id]["outcomes"]
        )
    spec = REVIEWED.get(event.patrol_id)
    if spec is None:
        return True
    if choices.contract(choices._authored_event(event)) != spec["contract"]:
        return False
    from .winter_patrols import herb_signature

    signature = herb_signature(outcome)
    if signature not in spec["animals"]:
        return False
    view = context(patrol, owner, game)
    animal = spec["animals"][signature]
    return view is not None and (animal is None or supports(animal, view))


def training_allowed(event, patrol, owner, game, choices):

    spec = TRAINING.get(event.patrol_id)
    if spec is None:
        return True
    if choices.contract(choices._authored_event(event)) != spec["contract"]:
        return False
    cats = getattr(patrol, "patrol_cats", ())
    pupils = getattr(patrol, "patrol_apprentices", ())
    leader = getattr(patrol, "patrol_leader", None)
    if (
        leader is None
        or leader not in cats
        or len(cats) > 6
        or any(c is None for c in (*cats, *pupils))
        or len({id(c) for c in cats}) != len(cats)
        or len({id(c) for c in pupils}) != len(pupils)
        or any(c not in cats or rank(c) != "apprentice" for c in pupils)
        or {id(c) for c in pupils} != {id(c) for c in cats if rank(c) == "apprentice"}
    ):
        return False
    group = current_group(leader, game.clan)
    if group is None or any(
        owner.all_cats.get(str(c.ID)) is not c
        or c.dead
        or c.faded
        or c.moons < 6
        or current_group(c, game.clan) != group
        or not c.in_camp
        or c.illnesses
        or c.not_working()
        or c.status.is_lost(group)
        or c.status.is_exiled(group)
        or shunned(c, group)
        for c in cats
    ):
        return False
    if spec["peer"]:
        if len(cats) != 2 or len(pupils) != 2:
            return False
    elif (
        not spec["pupils"][0] <= len(pupils) <= spec["pupils"][1]
        or not 1 <= len(cats) - len(pupils) <= spec["adults"]
        or rank(leader) not in ("warrior", "deputy", "leader")
        or any(
            rank(c) not in ("warrior", "deputy", "leader") or c.moons < 12
            for c in cats
            if c not in pupils
        )
    ):
        return False
    permission = optional_callback(game, "native.patrol.training-context")
    if permission is not None:
        return permission(patrol) is True

    if "the-warriors-path" in getattr(
        getattr(game, "_wilder_worlds_runtime", None), "selected", ()
    ):
        return False
    away = optional_callback(game, "native.camp.away_on_journey")
    return away is None or not any(away(c) for c in cats)


TRAINING = {
    "gen_training_twoapps_forbiddentunnels1": {
        "contract": "a56d766f9a2f421c19db24dbc54569e565e91ba06d2ae8e7f3f4e2545725aaf0",
        "outcomes": [
            "21dbe84cab5ea6a37b0f3d6cc1d13a032f07eaab27db27b5e1c1c525a835b637",
            "0314acaac22e33c0546e25a270fde1e6a6a9ef676e5d14aa4bada882f4d3c2b8",
            "019bc81a439b4767ec3ef9acb09f7c20e1b2d93c4b476e1b9456d37c9291b109",
            "c7afc2008cc5cb17269c10c04b2229af3bef6d621410cee1cf5ec69c9d90eb39",
        ],
        "peer": True,
        "pupils": [2, 2],
        "adults": 0,
    },
    "pln_train_tunnels2": {
        "contract": "01b3a3ee753d943c0ea72a4589c92249a026f5fc912154ea7fe16067caf27b4c",
        "outcomes": [
            "fc93a88639eb6f59d8761a9d2edf8016d495d4e6d7ddd35b903f4a0e8b4f6013",
            "3624e5300f07222bae9e2ef387561b0691acc8955820d60b5ebaf22cc05bb41e",
            "2c2d90608e6a986e7d76f3380fb8b28da9059ed27daa9fffb255d3314bc0afb9",
            "47a27efc1e80bb746fcdcedb998302939242af3de88fc61a70636a0be6cd25b1",
            "cb6d0eb2062fb7abd38c35be3050c986a2c1d59fe1aa69f0c90faa0089a6067f",
            "ab91424fe42233f639085ac3dd5083c6edaf818907e9ca6a6ecc60a6436bb643",
        ],
        "peer": False,
        "pupils": [1, 1],
        "adults": 1,
    },
    "pln_train_tunnels4": {
        "contract": "2ae0093f416ad7a444b8608295eba4e7d28776a2816620019bbf8697d014a4fe",
        "outcomes": [
            "6cfa4e54f1a391e854be18c88f0808f0ecff993420c503377451076e7fd62a3e",
            "73c7f9db3f329ddefcf92f5592f87107af33a5b6c79caa266e99457f055c481b",
            "127e234ec59127f547ee9fcfc04f5df66b1fe3a43ec6384606596c7adf3dbb23",
            "882a6e2207901c42792a54d65027898181aa6d765636944bf58d05d4bad961f8",
            "ad9e3299c6f480e126d39487ee237f9c59bc5a8d213532d3952afbf5bb7d0b4e",
            "f786929d09fadc622d426314f99fd55dc73357afdeb4627c5fdc9006c77756df",
        ],
        "peer": False,
        "pupils": [2, 5],
        "adults": 4,
    },
    "pln_train_tunnel1": {
        "contract": "ef1d9d8538976248be2326f5c11629f67c12642294e6add4787959bae597cbd8",
        "outcomes": [
            "7855f3a5ee3f8eb6461915d42d78733f0dcdf0ecd7c75f40bd168f713bd6b9d2",
            "4b98eb7f31bf7d686bd67e4763fd17a03a9b5b3647c0c9c5b39fd7295105efae",
            "c7a1ffc5d0888ed8b2223a7d5d2bd1c50930c13256eda88f19437f045ee861b8",
            "9c7a01663dafc84f0d08f38088f041d7f31b66ec5a3f8f5fb56bfaeca3d7b560",
            "6dda0f452a78fcc51b262f95d45c303d8ecf18d36daa8475f0782f8672fa3ec7",
            "4f29c19e386a6233d31fc05390de20fa06f57cbc3ed4363c21438875aec6dc84",
            "7455aa9e05176b4a64c59537b5174ff69e3783ef717f9c11788a9aeb2c4cc9fa",
            "61ea5d912e56839134116657d5f5ffeb59329b47587bd0cf466dd8a6b1b71358",
            "0df49f58aa99d754df828e5fbd34c434caed9fd4a77d12eceb026c29c1f4a393",
            "69e847b0d6e94fc0f74fad670a8e8db701bf063ac8a0e25f2d816b180560d1ae",
            "d17a4881f3c38402fdd4c03e57fd704feb71efbb68073d411eb75f58136293c8",
            "d6cf499f0aee645ee7a0cc8d848d3b242ab2d90c2dcc6d56153acc984d96971f",
        ],
        "peer": False,
        "pupils": [2, 5],
        "adults": 4,
    },
}


REVIEWED = {
    "pln_bord_glnllf_apprenticegrouptunnel1": {
        "contract": "36b7982c63f23966374e199b5a6b88ae3a824390b0811ccb4ced371101815e29",
        "animals": {
            "d3564c22d9fc958b94ccfa437ad2fcca4482d6f8da6cf207779475c606d7e4da": None,
            "ae1f1c045bcb456d8a893c9956acd25cd6a55a8fbe20fcbb6170c57d22b04b7f": None,
            "f00b85c907581eaf3cf0ec869d21041364fb74ba4b079bf04be3baaa8ccc548c": None,
            "4551f93b72c067775a5650a128cc8dc4293760b298c759158390010f4107e7aa": None,
            "cfff58eaf9d3709fb2bbdef5693803f3dad59e784ad002b3cc3e22030c064234": None,
            "44c9b623125e69d598637eb24bff334c140b7f0a687c1edd23ad00f79be89c81": None,
            "3897631dc8cca9ada32c1063b7b3c3696f1ee13a14dc1598ebf3eecfbcf1b003": None,
            "f59b32c98adb3154b3abae3ba95e185dd22a7ae44bf7fdb8d8224b3bb321fea3": "prairie "
            "dog",
            "85293a06d175954b546f38c96a596d8bdaeb1e6e6defe14951d5058877eb2942": "prairie "
            "dog",
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": None,
            "cfcf885bc36559a9bfcb7b4eb626cdcf3e3b68cb94fe972e6196dc14f5a6276c": None,
            "0111a32d09218cc9f346e340809fe0ef4c4e7913b5b69b5d9871a5f57204cd04": None,
            "3821c166e448f4edd939ab0b5ea178d880e54436be75495e1665aa688f77605e": "wolverine",
            "3e4b39396ff66396b2e802e562075c30bb1f61901352fe0246db8bcdd836ab25": "badger",
            "b66a646d4e613f74cc6336bf57c7a118b44766cddfbdf9f5e53e9df767853744": "badger",
            "e50ca7216a14d90faf98802498ba06a60b3c2d272989ac8f077aab49675e096f": "badger",
        },
    },
    "pln_bord_glnllf_apprenticesolotunnel1": {
        "contract": "72d1248f3151eafa4d906e37cfd3c216115597831870eaad96d736afdb299859",
        "animals": {
            "68756d97381cc1f4e7ece77efc10e204dac198a45b4033e2375de963d63ffbed": None,
            "e6268dcb576244f07ab355831f961757667947652b4421393ff242a349436419": None,
            "6a2c0a97f362eb3b9431bd3fd18509a206aa58a211a45df8a771a5092f5fca0d": None,
            "01f3cd56b341e80b485db73c1a6e1d19c29f345e45f7ef7f708af91d7f2d61e4": None,
            "59c1334812fa65f3ee9327ffe6152bd2c60643bd23736d61dc9df1371f3433a4": None,
            "6698488649c2af495e4a368f5e7f6d38ea263d5eec9666462afd06a34d932966": None,
            "8f7b03a1f5946c5bfad9614f55797a62191d65c0d0a49fb6139e8a298848b4c3": None,
            "b5001d94141430278f5645e6694c63555e8f660ae2d007855c18eee5028b59bf": "prairie "
            "dog",
            "064e2f6a46f9c7031218953d83aabcc7a7c1306ffe54ba4c6f2b74972a9453c0": "prairie "
            "dog",
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": None,
            "2dc082fe032aa9cad740206122c8503448062d9586df84eed0c76ed06d502aa7": None,
            "c648a4689cb2d75173b04caf0f57b662c19181bd34db28d2a7987320e65a4619": "badger",
            "a4193ab6079f5cc7efe438ab1af954aaf428d3dbfdb02d51500afba7cfcac964": "badger",
            "847330d34a84a3db9c7cf30188a665809689d91189f0ce7a1cdcb3e080e3636c": None,
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": "wolverine",
            "28bbb22e4b8e9d8b4b1ced76b4cb926f262adbbc379a9df11bb2c7a228362ba2": "wolverine",
            "12ef835e1c485ec1c18bc37139044afa96347e9fbc2ba10785af1056e72bae45": "badger",
        },
    },
    "pln_bord_glnllf_warriorsolotunnel1": {
        "contract": "5be8dcbb050bb83a5fd204c7fe75291aa68afb06eae30135040f2b97101e8f60",
        "animals": {
            "1f50e565e4bedad42b9bd0450ad108941414fcd2738e67bbacfbe6d5882af7ca": "badger",
            "9a0901cd13090655137a018f316f6ec70e3a136122502f2f9bf81ed8d4aaab26": None,
            "4eec6986f842460312c4633739e61cb183ed383b85a547041048dfe35c039c89": None,
            "b12fcfc1473a9701376c065528476c7e44ea3a8e51f7a7e0774bdc5ff8d1347e": None,
            "12a6e336f32ff525c8ff95bbe11d42d225e47ed792bfe6806fb9e6366666c6a1": None,
            "46c4a32a10806fb5cc67f21fbc37b5fd826a2cbffa55d57d9546bac9e0f0340a": "wolverine",
            "5129764300995b131ad92cbe11d18a47564118afc6fd149b4bf18199aae12420": "fox",
            "a4d19bdacd1f32d7f84aab1597ccec4e39c6a57e274538a4451900aa4c0f17d7": None,
            "3b5cf7de7ea35000ff08ee27c3d1b240ce3d48ae33805f8691df2f57491f4cea": "badger",
            "847330d34a84a3db9c7cf30188a665809689d91189f0ce7a1cdcb3e080e3636c": None,
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": "wolverine",
            "99a28266aaa9ccbc6b4b6a422d42268ca81f10e970f761a8aafde018683db7c5": "wolverine",
            "17bc419ca07a72b8ea53d9647b3632573b068a048d3e0fd3112981448298bd9a": "badger",
        },
    },
    "pln_bord_glnllf_warriorappenticepairtunnel1": {
        "contract": "cebed3e6742e19f83648a7d2ff471719e0c34b2997538d5a358f5ca76b2746a5",
        "animals": {
            "78221ff317ea842838dcb2a25bfe5dc8a2588b075f03cabda2528bfe25d1d7de": None,
            "8cdf29f55982d70921398d2f8d77b745a7c4c6d945673ece0b87be100b66f1b5": None,
            "583e4ddf5a56477db3bc5b8b73892676fb5cea736dd7d0abc30a77683f8f3bf7": None,
            "663811425724cefac4e53e1fd9ffc254bebe90be7a02211d4eb2ac30dd8974ed": None,
            "15f85d2dff31bb825593d0137e7554aa5d0466123871ad6771fa96f8508e5e17": None,
            "185a245dad7368def2e04f8d57e8e4f102425bb4137e0ada70d612bfdb904b42": None,
            "357e50a565a9d650474d1cdbc555bd5283bf8a226e7ae9b9f3f7cab46fd6f0fc": None,
            "ad4ee39634079f3fdca0795297576ac583d357c7492d5cb162d642536ab99843": "badger",
            "72a056a61aec7677b7d45b855cae5988883924d14ead0842d004157023d696e6": "wolverine",
            "4705f65f8ff8523718263bdae2bb64e3d6b7b6c0b2940f4abc3912a8142fddc6": "fox",
            "0e0cc99cc90e69ad969dc10829379afa1c819ff301bbaf7de66d2b23109630fd": "badger",
            "d0b7327be8cd7bff6c8ddffc423c29070849fcb434f889d3f9384a46f8958e18": "badger",
            "4ea99759ef4bf0176aef69ba236e95828ad1275aba1da15bb795cc7e8d83e00c": "badger",
            "9e8ff3b8aae3d0b3f9163e05e988b417a63ce0b655dafce2a6ff757979ea8ecc": "wolverine",
            "9cb9d67265d3698a312a5dce5285a81d545d8c0ce08d6629bcab199ed1182e30": None,
            "7c8ac37a9fc9723c21cef8e491d442d82cbc6faf97be4a8e9f24097b020cb3aa": "badger",
            "58fe215cc4c737fcb6d401cd425710c43415c20c5fffec1af83a934df7f814ee": "badger",
        },
    },
    "pln_bord_glnllf_warriorpairtunnel1": {
        "contract": "edea7b2e204018a329a9a65dde71b5bd79afd219c356c82eff6521b0b6ed116c",
        "animals": {
            "7fab7c26c2aff500206830dcca70491d7a098f173a7f1c3a9ccc74fe15d3195d": None,
            "1a34466b5e2fc6396e92e6d63b89631a467150f5f4f9399b0b3e15ffde75d2c9": None,
            "26ffba6d09057a103bcb8c8cbf41c86019971a3a852500f6ea2356d9fc37eedd": None,
            "376766ec78f9b33a5a1749d8e518dfe91e35863f0279d19d89241339b70ebb24": "badger",
            "da882480d5dcb9f7a4d556866f7f332b19e18f34dcbb66f99aeb6f085dde65b0": "badger",
            "c240dfe23b1fd3914b819a260c67bb8f8b83b24ff298993ecf755c6ee60c5a44": "badger",
            "a589f2f89ededc9c85a7d357c850255dcc61b4c5335a6ce156acb2f3680858ba": "badger",
            "3c757bd597c2ffdd437fc3c3b502d0cf950091b90ee332ed19f49011b53f03b0": "wolverine",
            "00c50057873aa61a1838633d647715f7cc06fe43368c3579b6b3a35b89db1cb4": "wolverine",
            "4705f65f8ff8523718263bdae2bb64e3d6b7b6c0b2940f4abc3912a8142fddc6": "fox",
            "02f681fc32decd24a219af482d56667d0685b0289e660ae184dc1afa45f86cd6": "badger",
            "7d5dc3380c8190b141b2f7fb6b51049ee644e85d2c4fc510f4909f94cf703e69": "badger",
            "e5301ea0a77e2c865624ce3f7303a3b9fce53ab35da4e0255b35db539ef5a6ec": None,
            "6fa5415d8182c160380a2c64e7e5e7d613fd991980e3117c1416fb2d333faaa1": "wolverine",
            "842698661733b04a827325e3353a92e2d6327b6c305e8f249f21bdaca2ded58a": "badger",
        },
    },
    "pln_bord_glnllf_apprenticetunnel1": {
        "contract": "6b15d94e2a4aabe5fc599afb4cd005df4ef8bc38316cdd35b3c069610cbe6873",
        "animals": {
            "2758266c582a0cfadbabf8909dad7cc610132fbf2d96530903c9fc0e154a833d": None,
            "7f0f06527b53db0b0a126c987001fea979864f2a58cf9c69d31edfec6ba45142": None,
            "bb1cbc302d15a2c26c1f60feb462613163ff22174fd0244603743c0814ae33a1": None,
            "4b359bd6da0045a088159acb48d57ad2a3ecef55714ba853259df720497bcc55": None,
            "2bd56b8c014a569e211e6b1e323aa6a103bd99d20a4d223812f2b911461a08fc": None,
            "5bf9246aad93a9562a0c8637694ff4a4c2dab467d167e0a39cb4ae4c72a872e3": None,
            "386eaf29e21635b68434f16a2fdb91d4bce69c5d8062f0e0f0bb6145325efa20": None,
            "4621bfa518a5a9a707df35ec65740bf8b62c440a9a908e391a39b46c4c88b593": None,
            "f0cba4d2c2ebef4361ba278bcc7e111c594f0131fb324d993b5293fe38638655": "burrowing "
            "owl",
            "6c46922422cd96dd8d3da71c5a743cbe4e579ec1877ffe038991f97e3f882a81": None,
            "57471d85847b01883194380da5afb0d583b2142f52ccc393a7572e3f63b3d970": None,
            "b09d410d4c80c26a01b95fcc0020f08be672a0618627ec331d68d0abfafc4149": None,
            "0ab7293acb2f602dc46a86969a8e017aad99008e600b674ec46fb356f57ffc2b": None,
        },
    },
    "pln_bord_glnllf_warriortunnel1": {
        "contract": "41ca7e6c3068147ce7f9349594cb0c5a68ade70e62cb6a1872e7289102a3e03d",
        "animals": {
            "58acdb91d6e04f40cd8c38d632f75cc5904799099cbf8ddd05014d861184201e": None,
            "aaf04859708db2d511c93d8a440455c1e971f0d99aec2d8c944e5c6314eb99c3": None,
            "941113d59047e2a38d674472f4e6d05d6fdd0c866a735f02554d6b1cdadbab38": None,
            "13b4273db085f5ca800277130c0fdc2563547fb593b292ff20d3d2313de6fb16": None,
            "087dc341e61979c78f3634dea7af7e144abe847ec3796b30c78799f5646a2a16": None,
            "a2d683e4346521bb3e2902a9e757563f9f4da807a346e9aaa7cf676100b14722": None,
            "b12fcfc1473a9701376c065528476c7e44ea3a8e51f7a7e0774bdc5ff8d1347e": None,
            "12a6e336f32ff525c8ff95bbe11d42d225e47ed792bfe6806fb9e6366666c6a1": None,
            "8c722776e05db26c9527679942e16cc8d053408e7a1fa1c8a814260cacb96287": "wolverine",
            "7700050217d17516ed67752dd92f199a8d7785cf52eb77befa51763e6daba6d2": "wolverine",
            "16f01bb88c20575caab4bd9268dddfeed5dc9c294892c39202c393621aa4465b": "burrowing "
            "owl",
            "164c0f8f6f51bcdc7ae4ed5f2b0757312066ef8702f6c5e47e8a269f55915a57": "burrowing "
            "owl",
            "3e9b5c3edf6ab587c24724ef916e2a0141f36ef3964f2d7f01203db563333b3a": "fox",
            "3b8f5bd4e17793b2c99c965d86432593fbd9a8e520cbed856f397ffe9f23c769": None,
            "9ad25cc2caef7279bcfcd41cde5c1daec38fa59b012e9ba6943130be9bd87087": "hyena",
            "7a2b15d1308b490a0b9da138c0d1e378dab1b3aa22e7ab9f74ef2f78d5891a52": "wolverine",
            "28df62be143e43f24201ff223b128a07c9fffaa86ce2c52276ad6dce815f7e60": "badger",
        },
    },
    "pln_bord_leafbare_tunnel1": {
        "contract": "99d2728ea991b888dc05145cfaa5713c421370f80e393726b135e83ba90a2336",
        "animals": {
            "b1f2220b69d6ef2c283d298918bab59753cf81674a5b17939ba9a85603218c0d": None,
            "f2fc6bc0d30c211f31bccf68e0be7fd04d06c64750fd286a6a1f9371bcdbdfbc": None,
            "864f1c88e56d9a75d8fb37ce090dbb1f6d451fc424996409b0f42b006bab386c": None,
            "632da99383ed5448a8b96703dac581ba27a6c942381783e09822adb6f6fd6fde": None,
            "d137918e2736920308124ea8af5ae522d1b12829e024173637efb2faef7d66c7": None,
            "72dd44ee04f2cc8f6e2eb24a3e51d9dcf23c1731f71f52c3e2f36afc2f261cd6": "rabbit",
            "af55c9b7953f75fa03383b182a77caf92fc02e55302aee70133f972267b24e6f": None,
            "f84a38f50d3f68a89b9a332e6234a26890578c0cfd1856c10dd70f2ad2d9aba9": None,
            "24e5280b945aa3c9bc8e64e04492f6885f4eb5bca2591f92325d00afd90f72cd": None,
            "2c910892b73cce840809afff596be19d80e09a5b6c88500f0dcf1cc1413f0299": None,
            "7f5d4bb634cb723141cb8ee9adb1ea15bbc903b5bf7be6705f3ae72cdc4cda28": None,
            "08b6d1ac73b99affe184462d94b1e5cfc9e33b6b0eaca7c69dfa1e9170892df1": None,
            "00796a44e016376073d7b36aae3416465cf30417f8c4f5e1aaf4796f02989e8d": None,
        },
    },
    "pln_bord_leafbare_warriorpairtunnel1": {
        "contract": "af731a05fe0d85409069f8ca1c7feea793b2190b54b5c3a94a7436760a434ee4",
        "animals": {
            "23fee497031974b8c1b0dda3a9f18e297e9332799dc03d139cf418c606f9eed5": None,
            "af9d66905c360b938449a38d8c135f0d8e1f9ad76cf2d886e8fc8a7aad8bff98": None,
            "d2b553024e0b962dd04240bfe6920efec8d23e8bdbf22b1d025e3418d84d2a1b": "badger",
            "8d8b63d17fa902712a1dc78f9c6d6c40318eb08b774975a7a01c878036fcb7a6": None,
            "afea080f590bdad6c1235a168130dd9aa3f5e54fba6d38ac2a3126a080d4c1da": "wolverine",
            "8a80be62aa5246cde7bf38f9b81ed9add07a7c61b5acfdf6abbbf8d48fbe8c23": "wolverine",
            "c6a200fee1e1fc6f17e91cfc8d32927e307132371f9da863db4fd09d39bfc285": None,
            "26ca4f40ff37cc79804479240cc51a2a598e477ab362cd3585be3c03f0642410": None,
            "4ea07b3f211ef13040f70c3105f0f46237f9fa78235e6d6873c70c1ba6b1ddb1": "badger",
            "474bb7e527cd82110ebdcc3bcef74b075925540ec2a69bc10e881b62b67f059c": "wolverine",
        },
    },
    "pln_bord_leafbare_warriorappenticepairtunnel1": {
        "contract": "29016398e31568e2fb39cf00cf3a4eee33b6dba849e3aa2cf2cbca58a36f9307",
        "animals": {
            "5657de876345bc6d30e6eeb9027a7229043f9428e7db8ccc37d6fb5b190a3f92": None,
            "f01af987b4f5d8e5ae645768f023d8bbc44f938318e8b5a3d761875016cde36c": None,
            "78221ff317ea842838dcb2a25bfe5dc8a2588b075f03cabda2528bfe25d1d7de": None,
            "00031f46b89bb7ea0c73dfb1e655aa4f7feda7f724ca04051ed14d0e3881cc90": None,
            "de73b01152684b3b8271a5bffa3a8465c6a9ff5fc3a69a9cc61fbe545a2995db": None,
            "663811425724cefac4e53e1fd9ffc254bebe90be7a02211d4eb2ac30dd8974ed": None,
            "15f85d2dff31bb825593d0137e7554aa5d0466123871ad6771fa96f8508e5e17": None,
            "185a245dad7368def2e04f8d57e8e4f102425bb4137e0ada70d612bfdb904b42": None,
            "357e50a565a9d650474d1cdbc555bd5283bf8a226e7ae9b9f3f7cab46fd6f0fc": None,
            "995797cc89ef4ebf5b15cc27b3a0036f8e146c5b5d944fea5a7262c1ac07b68f": None,
            "9ca40c3ca609e6460931724226c5e1a535db8d50ecdd037aa1bc799ff1ec889c": None,
            "ab8e1d9b7f3f3d119492dec668cc2014e5937c296cd1787163f7901870549b9f": None,
            "0e0cc99cc90e69ad969dc10829379afa1c819ff301bbaf7de66d2b23109630fd": "badger",
            "8fbd0e146b0bd0c9376aa5952c504d8959038d314907424e149633acfd3e597b": "badger",
            "2c0da9dd81060440876e0085e36b01cb00df3fc61f03e9f7bcbf44193659f68d": "badger",
            "eb6c88fb2f31c2bf27d76095ff969c663cf61e39985f72bb403cb7719b6d484b": "wolverine",
            "9cb9d67265d3698a312a5dce5285a81d545d8c0ce08d6629bcab199ed1182e30": None,
            "e390c49f9bf3a6c32d5610c6fd6daa3786503874f6424236866dd7d77a4e9b2b": "badger",
            "58fe215cc4c737fcb6d401cd425710c43415c20c5fffec1af83a934df7f814ee": "badger",
        },
    },
    "pln_bord_leafbare_warriorsolotunnel1": {
        "contract": "49ce688f7a49c1f9b4ea57280469ac74701bee252c10f496c725b58b81c940bf",
        "animals": {
            "97dc899b5e3e6dc99d2fe2439a72de94e9757569516315612526a64a44d50f2c": None,
            "d5e160f239988137441fbf8b24616ce4a0be00f295774b5d9d923eb9695ad98d": None,
            "28f16c2aef83cf3f3b95386a1ac044d3c8a3fdba129bac671839110cc0275f1d": None,
            "4eec6986f842460312c4633739e61cb183ed383b85a547041048dfe35c039c89": None,
            "045708ae2c8ed46a6d9d50467a365cc0cf1352877bee2ecb16fc5ef61fd8ff2c": None,
            "12a6e336f32ff525c8ff95bbe11d42d225e47ed792bfe6806fb9e6366666c6a1": None,
            "46c4a32a10806fb5cc67f21fbc37b5fd826a2cbffa55d57d9546bac9e0f0340a": "wolverine",
            "a4d19bdacd1f32d7f84aab1597ccec4e39c6a57e274538a4451900aa4c0f17d7": None,
            "db70484a66e943d65f9c4ae7ca89bee5d814ac4d1852a5c9ee341bfa08851c53": None,
            "847330d34a84a3db9c7cf30188a665809689d91189f0ce7a1cdcb3e080e3636c": None,
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": "wolverine",
            "99a28266aaa9ccbc6b4b6a422d42268ca81f10e970f761a8aafde018683db7c5": "wolverine",
            "17bc419ca07a72b8ea53d9647b3632573b068a048d3e0fd3112981448298bd9a": "badger",
        },
    },
    "pln_bord_leafbare_apprenticesolotunnel1": {
        "contract": "f38ebc8e9c73d754f5b1cdcbcd13cb18e42844173578ee2c8a40e801e4471cf0",
        "animals": {
            "69cfaa9e77c87dd0ead7f0e0bf5bd41ffb575117cb21e185c04a3e16839ba826": None,
            "e6268dcb576244f07ab355831f961757667947652b4421393ff242a349436419": None,
            "598f432859027c597af621aa5d9ac0861dee406f095515667e84c1c40aac4d8c": None,
            "bc45ad9039640ae621fcfbcaa39633546b9ab445729c0695660afc9d3d3802cf": None,
            "7f1ff7c7b8b612abf61d126f6485409753fdf699c5aef0a692eabcfee8ea17d0": None,
            "59c1334812fa65f3ee9327ffe6152bd2c60643bd23736d61dc9df1371f3433a4": None,
            "6698488649c2af495e4a368f5e7f6d38ea263d5eec9666462afd06a34d932966": None,
            "8f7b03a1f5946c5bfad9614f55797a62191d65c0d0a49fb6139e8a298848b4c3": None,
            "b5001d94141430278f5645e6694c63555e8f660ae2d007855c18eee5028b59bf": "prairie "
            "dog",
            "dff24969400de00e913805645044c5a56ab8339c6a40d6709cc5e2045b9ab7a5": "wolverine",
            "e5e54b42d445482a55e17d21726b6874d14edf953e13c6839c743e0602a7dbfd": None,
            "fda9801961f5009c7ce516158e0e6d3d224c674d6fbeda5ba34a5397c0f17a8d": None,
            "064e2f6a46f9c7031218953d83aabcc7a7c1306ffe54ba4c6f2b74972a9453c0": "prairie "
            "dog",
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": None,
            "048f94381d564e295d9f369fc5e43313437789156bd62e904f84d59bf1cbbb48": None,
            "7c17f9b631e868af1ce1fba4ca6312fac5238266a00017000a78fb7e1c2c80ee": None,
            "593c76921cf9f0eebf7a9d1cff999b36488c47abb9549b50398a975ed839d03c": "badger",
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": "wolverine",
        },
    },
    "pln_bord_leafbare_apprenticegrouptunnel1": {
        "contract": "3b5ae2fa1255ed7e97b3a73208e80bc71818e6c022e26b06ed5df0aed8fd0017",
        "animals": {
            "4cc4f4cc020f70f18104224c9b8198e639dd6dfe46803cbfafd42f8a09d3d9e2": None,
            "49389a7b6e4d7f580881fdbfdac9e7a6dce3d7c094b9d87029db7d3ef8c5eefe": None,
            "bb8654d8445a0e8ad1f8e9540e750c0e0d4c56d5cbca933cba426b838933178d": None,
            "4551f93b72c067775a5650a128cc8dc4293760b298c759158390010f4107e7aa": None,
            "cfff58eaf9d3709fb2bbdef5693803f3dad59e784ad002b3cc3e22030c064234": None,
            "ff527f063e4d004c8b7d5b61dc2fefdf57ab35455e98df93c74c3524a00031f9": None,
            "9f3a3e233cd65867b8ddfec8f6f63595a54faf0d25e36898789e73d2b04db6c9": None,
            "284f2a16ecbb6ef21edf7fdc8bddcd74c86878ee584c4d55694306b348ae509f": "prairie "
            "dog",
            "b3f9337e4c34c73892965699a15c836f2305a387e51923e861f6f4d7f7c2b20e": "wolverine",
            "30034566a8ad009d4b1c77f74f08bf4f7a3624f58863838a60dd561fcb1898d8": "prairie "
            "dog",
            "090f56af46325b2155b12dbde92f5dab488e12f85aa11481070c16ed882a39c3": None,
            "0a91a4a47fea47b878dc731242ae7bd5971883a4cd45babbbd63fbe4e9bbfbdf": None,
            "2d1c4b06bbd824103d66209c462db1a58556d91fd535d42e05c1f207360628d7": None,
            "f38baab8f908ec82896ec3fa2c091173d26207039b348d32424ed9a78c5047d4": "wolverine",
            "f59ad62f4a3796d851add6fdd01715fe99664a2876dc87f5a462ed642b6cb7bb": None,
            "b01acf67fb020eef45916042755197b7661c05c9fb52fb4fb444f523d62e8ba2": None,
            "5ae460a8fb6e9ffdf10f55821d7fba389edcf7f6c1f6845e2d2252474cd2ac2e": None,
        },
    },
}
