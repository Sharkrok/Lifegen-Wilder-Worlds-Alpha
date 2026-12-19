from html import escape


EFFECTS = {
    "mortality": "They are less likely to die from it.",
    "duration": "They should heal sooner.",
    "risks": "The risks associated with their condition are lower.",
}


class TreatmentNotice(str):
    def __new__(cls, text, patient, name, treatment, dose):
        notice = super().__new__(cls, text)
        notice.patient = patient
        notice.name = name
        notice.treatment = treatment
        notice.dose = dose
        return notice

    def __getnewargs__(self):
        return str(self), self.patient, self.name, self.treatment, self.dose


def treatment_notice(text, patient, condition, herb, amount, effect, dose):
    return TreatmentNotice(
        text,
        str(patient.ID),
        str(patient.name),
        (condition, herb, amount, str(effect)),
        dose,
    )


def group_treatments(log, list_names):
    groups = {}
    for index, row in enumerate(log):
        if isinstance(row, TreatmentNotice):
            groups.setdefault(row.treatment, []).append((index, row))
    replacements = {}
    removed = set()
    for (condition, _, _, effect), rows in groups.items():
        if (
            effect not in EFFECTS
            or len(rows) < 2
            or len({row.patient for _, row in rows}) != len(rows)
        ):
            continue
        first, example = rows[0]
        names = list_names([escape(row.name) for _, row in rows])
        replacements[first] = (
            f"{names} were each given {escape(example.dose)} for {escape(condition)}. "
            f"{EFFECTS[effect]}"
        )
        removed.update(index for index, _ in rows[1:])
    if removed:
        log[:] = [
            replacements.get(index, row)
            for index, row in enumerate(log)
            if index not in removed
        ]
