"""Preserve passive nutrition metadata without reviving native feeding scores."""
from pathlib import Path
from copy import deepcopy
import json
KNOWN=frozenset(('max_score','current_score','percentage'))
ARCHIVE='ww-nutrition-fields.json'

def mapping(path,*,missing):
    try:value=json.loads(Path(path).read_text(encoding='utf-8'))
    except FileNotFoundError:return deepcopy(missing)
    except (OSError,UnicodeError,ValueError) as error:
        raise RuntimeError('Saved nutrition data needs review before saving this Clan.') from error
    if not isinstance(value,dict):raise RuntimeError('Saved nutrition data needs review before saving this Clan.')
    return value

def unknown_rows(rows):
    result={}
    for identifier,row in rows.items():
        if not isinstance(identifier,str) or not isinstance(row,dict):raise RuntimeError('Saved nutrition rows need review before saving this Clan.')
        fields={key:deepcopy(value) for key,value in row.items() if key not in KNOWN}
        if fields:result[identifier]=fields
    return result

def read_fields(folder):
    folder=Path(folder);archive=mapping(folder/ARCHIVE,missing={})
    if archive or (folder/ARCHIVE).exists():
        if type(archive.get('schema')) is not int or archive['schema']!=1 or not isinstance(archive.get('fields'),dict):
            raise RuntimeError('Saved nutrition metadata needs review before saving this Clan.')
        fields=unknown_rows(archive['fields'])
    else:fields={}
    for identifier,row in unknown_rows(mapping(folder/'nutrition_info.json',missing={})).items():
        fields.setdefault(identifier,{}).update(row)
    return fields,archive

def prepare(folder,native):
    fields,archive=read_fields(folder)
    if not isinstance(native,dict) or any(not isinstance(row,dict) for row in native.values()):
        raise RuntimeError('Native nutrition rows need review before saving this Clan.')
    merged={identifier:dict(deepcopy(fields.get(identifier,{})),**deepcopy(row)) for identifier,row in native.items()}
    if fields or archive:
        archive=deepcopy(archive);archive.update(schema=1,fields=deepcopy(fields))
    else:archive=None
    return merged,archive

def preflight(folder):read_fields(folder)

def unknown_fields(folder):return read_fields(folder)[0]
