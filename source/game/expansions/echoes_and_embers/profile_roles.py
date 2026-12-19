from html import escape

ROLE_COLORS = ("#B00000", "#FF7777")
PROGRESS_COLORS = ("#D43D3D", "#FFAAAA")


def present(cat, dark_group):
    return (
        cat is not None
        and not getattr(cat, "faded", False)
        and not (cat.history.beginning or {}).get("brook_soul_lost")
        and (cat.status.group == dark_group if cat.dead else cat.joined_df)
    )


def trainee(cat, dark_group):
    return present(cat, dark_group) and not cat.dead and not cat.graduated_df


def teacher(cat, registry, dark_group):
    if not trainee(cat, dark_group):
        return None
    mentor = registry.get(cat.df_mentor)
    return (
        mentor
        if (
            present(mentor, dark_group)
            and (mentor.dead or mentor.graduated_df)
            and cat.ID in mentor.df_apprentices
        )
        else None
    )


def apprentices(cat, registry, dark_group):
    if not present(cat, dark_group) or not (cat.dead or cat.graduated_df):
        return []
    result = []
    for identifier in dict.fromkeys(cat.df_apprentices):
        pupil = registry.get(identifier)
        if (
            trainee(pupil, dark_group)
            and pupil.df_mentor == cat.ID
            and registry.get(cat.ID) is cat
        ):
            result.append(pupil)
    return result


def status_line(cat, progress):
    if not cat.dead and cat.graduated_df:
        return "Dark Forest warrior (may train apprentices)"
    return None


def training_lines(cat, registry, dark_group, progress, dark_mode):

    if not trainee(cat, dark_group):
        return ""
    mentor = teacher(cat, registry, dark_group)
    name = escape(str(mentor.name)) if mentor is not None else "None"
    mode = bool(dark_mode)
    return (
        f'<font color="{ROLE_COLORS[mode]}">Dark Forest mentor: {name}</font>\n'
        f'<font color="{PROGRESS_COLORS[mode]}">Dark Forest patrols: {progress(cat)}/3</font>\n'
    )


def profile(text, cat, registry, dark_group, progress):
    if not present(cat, dark_group):
        return text
    status = status_line(cat, progress)
    if status:
        text += "\n" + status + "\n"
    pupils = apprentices(cat, registry, dark_group)
    if pupils:
        text += (
            "Dark Forest apprentice: "
            if len(pupils) == 1
            else "Dark Forest apprentices: "
        )
        text += ", ".join(escape(str(pupil.name)) for pupil in pupils) + "\n"
    return text


SEEN = "ww_witnessed_training"


def witnessed(text, viewer, cat, registry):
    if not viewer or cat.faded:
        return text
    seen = (viewer.history.beginning or {}).get(SEEN, {})
    for pupil_id, record in seen.items():
        teacher_id = record["mentor"]
        if cat.ID == pupil_id:
            other = registry.get(teacher_id)
            detail = f"Trained with {escape(str(other.name))}" if other else "Seen training"
        elif cat.ID == teacher_id:
            other = registry.get(pupil_id)
            detail = f"Taught {escape(str(other.name))}" if other else "Seen teaching"
        else:
            continue
        text += f"\nDark Forest: {detail}\n"
    return text
