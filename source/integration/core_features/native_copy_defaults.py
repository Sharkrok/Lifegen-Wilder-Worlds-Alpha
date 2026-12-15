

import json


def _same_json(left, right):
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def nutrition_records(clan):
    pile = clan.freshkill_pile
    return {
        identifier: {
            'max_score': row.max_score,
            'current_score': row.current_score,
            'percentage': row.percentage,
        }
        for identifier, row in (pile.nutrition_info.items() if pile is not None else ())
    }


def retain_saved_pronouns(source, converted):

    saved = {row['ID']: row['pronouns'] for row in source if 'pronouns' in row}
    return [
        row | {'pronouns': saved[row['ID']]} if row['ID'] in saved else row
        for row in converted
    ]


class NativeCopyDefaults:
    def __init__(self, clan):
        import i18n
        from scripts.cat.pronouns import get_new_pronouns

        self.locale = i18n.config.get('locale')
        self.pronouns_for = get_new_pronouns

        self.initial_nutrition = nutrition_records(clan)

    def with_default_pronouns(self, record):
        pronouns = record.get('pronouns')
        gender = record.get('gender_align')
        if isinstance(pronouns, dict) and self.locale not in pronouns and isinstance(gender, str):
            return record | {'pronouns': pronouns | {self.locale: self.pronouns_for(gender)}}
        return record

    def default_pronouns_added(self, record, observed):
        expected = self.with_default_pronouns(record)
        return expected is not record and _same_json(expected['pronouns'], observed)

    def compare(self, adapter, first, last, relative, save_id):
        if relative == save_id + '/nutrition_info.json' and first == {} and self.initial_nutrition:
            if _same_json(self.initial_nutrition, last):
                return [], [dict(path=relative, rule='native_empty_nutrition_defaults')]

        accepted = []
        if relative == save_id + '/clan_cats.json' and isinstance(first, list) and isinstance(last, list):

            by_id = {row['ID']: row for row in last
                     if isinstance(row, dict) and isinstance(row.get('ID'), str)}
            compared = []
            for row in first:
                identifier = row.get('ID') if isinstance(row, dict) else None
                current = by_id.get(identifier) if isinstance(identifier, str) else None
                if current is not None and self.default_pronouns_added(row, current.get('pronouns')):
                    row = self.with_default_pronouns(row)
                    accepted.append(dict(path=f'{relative}/{identifier}/pronouns/{self.locale}',
                                         rule='native_missing_locale_pronouns'))
                compared.append(row)
            first = compared
        changes, normalizations = adapter.compare(first, last, relative, save_id)
        return changes, normalizations + accepted
