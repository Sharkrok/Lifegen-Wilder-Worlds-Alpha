from .import_profiles import COPY_EDITIONS

FILENAME = "ww-save-selection.json"


def selection_data(selected):
    return {"schema": 1, "selected_expansions": sorted(selected)}


def require_match(folder, profile, decode):
    path = folder / FILENAME
    if not path.is_file():
        if path.exists() or profile["policy"] in COPY_EDITIONS:
            raise ValueError(
                "This save has no verified expansion selection. Choose a save created in this edition."
            )
        return
    data = decode(path.read_bytes())
    expected = selection_data(profile["selected_expansions"])
    if (
        not isinstance(data, dict)
        or type(data.get("schema")) is not int
        or data != expected
    ):
        raise ValueError(
            "This save was created with a different or unrecognized expansion selection."
        )
