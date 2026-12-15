"""Guarded single-cat import into the existing native User Notes file."""
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from html import escape
import hashlib
from . import notes_transfer as transfer

RANGES='ww_companion_plain_text_ranges'


def ranges(document,text):
    entries=document.get(RANGES,[]);last=0
    if not isinstance(entries,list):raise ValueError('Imported note formatting needs review.')
    for row in entries:
        if (not isinstance(row,list) or len(row)!=3 or type(row[0]) is not int or type(row[1]) is not int
                or not last<=row[0]<row[1]<=len(text) or not isinstance(row[2],str)
                or hashlib.sha256(text[row[0]:row[1]].encode('utf-8')).hexdigest()!=row[2]):
            raise ValueError('Imported note formatting changed. Review the existing notes first.')
        last=row[1]
    return entries


def display(game,cat,text):
    if not isinstance(text,str):return text
    try:
        _,document,saved=read(path(game,cat),str(cat.ID))
        if saved!=text:return text
        segments=ranges(document,text)
    except (OSError,ValueError):return escape(text).replace('\n','<br>')
    result=[];start=0
    for left,right,_ in segments:
        result.extend((text[start:left],escape(text[left:right]).replace('\n','<br>')));start=right
    return ''.join(result)+text[start:]


def native_document(game,cat,new_notes):
    """Retain literal spans still present after editing through native controls."""
    try:_,old,text=read(path(game,cat),str(cat.ID))
    except (OSError,ValueError):return new_notes
    if text is None:return new_notes
    fresh=new_notes[str(cat.ID)];kept=[];start=0
    segments=ranges(old,text)
    outside=[]
    for left,right,_ in segments:outside.append(text[start:left]);start=right
    outside.append(text[start:])
    # A note composed entirely of imported plain text remains plain text when
    # edited using the ordinary native controls, including edits within spans.
    if segments and not ''.join(outside).strip():
        if fresh:new_notes=dict(new_notes,**{RANGES:[[0,len(fresh),hashlib.sha256(fresh.encode('utf-8')).hexdigest()]]})
        return new_notes
    prefix=0
    while prefix<min(len(text),len(fresh)) and text[prefix]==fresh[prefix]:prefix+=1
    old_end,new_end=len(text),len(fresh)
    while old_end>prefix and new_end>prefix and text[old_end-1]==fresh[new_end-1]:old_end-=1;new_end-=1
    delta=len(fresh)-len(text)
    def boundary(position,right=False):
        if position<=prefix:return position
        if position>=old_end:return position+delta
        return new_end if right else prefix
    start=0
    for left,right,digest in segments:
        literal=text[left:right];offset=fresh.find(literal,start)
        if offset>=0:left,right=offset,offset+len(literal)
        else:left,right=boundary(left),boundary(right,True)
        if left<right:
            if kept and left<=kept[-1][1]:kept[-1][1]=max(right,kept[-1][1])
            else:kept.append([left,right,None])
            start=right
    for row in kept:row[2]=hashlib.sha256(fresh[row[0]:row[1]].encode('utf-8')).hexdigest()
    if kept:new_notes=dict(new_notes,**{RANGES:kept})
    return new_notes


def path(game, cat):
    from scripts.housekeeping.datadir import get_save_dir
    if not transfer.clan_name(game.clan.name) or not transfer.identifier(str(cat.ID)): raise ValueError('Invalid native note identity.')
    root = Path(get_save_dir()).resolve(); destination = (root/game.clan.name/'notes'/(str(cat.ID)+'_notes.json')).resolve()
    if not destination.is_relative_to(root): raise ValueError('Invalid native notes path.')
    return destination


def read(destination, cat_id):
    try: raw = destination.read_bytes()
    except FileNotFoundError: return None, {}, None
    data = transfer.decode(raw)
    if not isinstance(data,dict) or cat_id not in data or not isinstance(data[cat_id], str):
        raise ValueError('The existing native notes file needs review. It was left unchanged.')
    ranges(data,data[cat_id])
    return raw, data, data[cat_id]


@dataclass
class Review:
    clan: object
    cat: object
    moon: int
    source: Path
    source_bytes: bytes
    destination: Path
    before_bytes: bytes | None
    before: str | None
    after: str | None
    document: dict
    row: dict
    status: str


def prepare(game, cat, source, append=False):
    from scripts.cat.cats import Cat
    if Cat.all_cats.get(str(cat.ID)) is not cat or cat.faded: raise ValueError('The selected cat is unavailable.')
    source = Path(source).resolve()
    try:
        raw = source.read_bytes(); data = transfer.validate(transfer.decode(raw))
        destination = path(game,cat)
        if source==destination:raise ValueError('Select a transfer separate from the native notes file.')
        before_bytes, document, before = read(destination,str(cat.ID))
        row, after, status = transfer.proposal(data,game.clan.name,str(cat.ID),before,append)
    except OSError as exc: raise ValueError('The selected notes file could not be read.') from exc
    proposed = deepcopy(document)
    if after is not None:
        proposed[str(cat.ID)] = after
        if status in ('Import','Append'):
            start=len(before)+2 if before else 0
            span=[start,len(after),hashlib.sha256(after[start:].encode('utf-8')).hexdigest()]
            proposed[RANGES]=deepcopy(document.get(RANGES,[]))+[span]
    return Review(game.clan,cat,game.clan.age,source,raw,destination,before_bytes,before,after,proposed,row,status)


def apply(game, review):
    from scripts.cat.cats import Cat
    from scripts.game_structure.game.save_load import safe_save
    if (game.clan is not review.clan or game.clan.age != review.moon
            or Cat.all_cats.get(str(review.cat.ID)) is not review.cat or review.cat.faded):
        raise ValueError('The Clan or cat changed. Review the notes again.')
    if review.after is None or review.status == 'Already present': raise ValueError('There are no reviewed notes to import.')
    try:
        if review.source.read_bytes() != review.source_bytes or read(review.destination,str(review.cat.ID))[0] != review.before_bytes:
            raise ValueError('Source or native notes changed. Review the import again.')
        # Re-derive the proposal from immutable source/current bytes so callers
        # cannot alter the reviewed text or bypass preservation after review.
        current = prepare(game,review.cat,review.source,review.status=='Append')
        if current != review: raise ValueError('The reviewed notes proposal changed.')
        review.destination.parent.mkdir(parents=True,exist_ok=True)
        safe_save(str(review.destination),review.document,check_integrity=True)
        if read(review.destination,str(review.cat.ID))[1] != review.document:
            raise ValueError('The imported notes could not be verified. Reopen User Notes to inspect them.')
    except OSError as exc: raise ValueError('Notes could not be saved. Reopen User Notes before retrying.') from exc
    return review.after
