"""Bounded JSON storage for neutral native records."""
import json
from .notes_transfer import decode,identifier,clan_name,LIMIT

def encode(data):
    text=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    if len(text.encode('utf-8'))>LIMIT:raise ValueError('The saved record document exceeds the supported size. Existing records were preserved.')
    return text
