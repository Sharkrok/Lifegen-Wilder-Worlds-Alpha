"""Explicit optional UI providers; Core never discovers feature code on presence."""
from importlib import import_module
from pathlib import Path
import json,os,re,hashlib
from types import MappingProxyType

_ID=re.compile(r'^[a-z][a-z0-9-]*$')
_MODULE=re.compile(r'^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*$')
_cache=None
_cached_name=None

class FeatureRoutes:
    def __init__(self,name,hooks,*,core_api):
        self._name=name;self.hooks={};self.installed=set();self.loaded=[]
        if not isinstance(hooks,dict):raise RuntimeError('Feature routes need named hooks.')
        for hook,records in hooks.items():
            if not isinstance(hook,str) or not isinstance(records,list):raise RuntimeError('Invalid feature route declaration.')
            normalized=[];owners=set()
            for row in records:
                if not isinstance(row,dict) or set(row)!={'owner','module','callback','core_api'}:raise RuntimeError('Invalid feature provider declaration.')
                if not isinstance(row['owner'],str) or not _ID.fullmatch(row['owner']) or row['owner'] in owners:raise RuntimeError('Duplicate or invalid feature owner.')
                if not isinstance(row['module'],str) or not isinstance(row['callback'],str) or not _MODULE.fullmatch(row['module']) or not row['callback'].isidentifier() or row['callback'].startswith('_'):raise RuntimeError('Invalid feature provider target.')
                if type(row['core_api']) is not int or row['core_api']!=core_api:raise RuntimeError('The selected feature provider needs a different Core API version.')
                owners.add(row['owner']);normalized.append((row['owner'],row['module'],row['callback']))
            self.hooks[hook]=tuple(normalized)
        self.hooks=MappingProxyType(self.hooks)
    @property
    def name(self):return self._name
    def signature(self):
        value=json.dumps({'name':self.name,'hooks':dict(self.hooks)},sort_keys=True,separators=(',',':'))
        return {'name':self.name,'routes_sha256':hashlib.sha256(value.encode('utf-8')).hexdigest()}
    def available(self,hook):return bool(self.hooks.get(hook))
    def resolve(self,row):
        owner,module,callback=row;function=getattr(import_module(module),callback)
        if not callable(function):raise RuntimeError('The selected feature provider is not callable.')
        if row not in self.loaded:self.loaded.append(row)
        return function
    def install(self,hook,target):
        for row in self.hooks.get(hook,()):
            key=(hook,row[0],id(target))
            if key in self.installed:continue
            self.resolve(row)(target);self.installed.add(key)
    def dispatch(self,hook,*args,**kwargs):
        records=self.hooks.get(hook,())
        if not records:return None
        if len(records)!=1:raise RuntimeError('This feature route needs one unambiguous provider.')
        return self.resolve(records[0])(*args,**kwargs)


def active():
    global _cache,_cached_name
    name=os.environ.get('WILDER_WORLDS_FEATURE_PROFILE','core-only')
    if not _ID.fullmatch(name):raise RuntimeError('The selected feature profile is invalid.')
    if _cache is not None:
        if name!=_cached_name:raise RuntimeError('Feature selection cannot change in a running session.')
        return _cache
    from .runtime import CORE_API
    hooks={}
    if name!='core-only':
        root=Path(os.environ['WILDER_WORLDS_CONTRIBUTOR_ROOT'])
        config=json.loads((root/'review-feature-profiles.json').read_text(encoding='utf-8'))
        if not isinstance(config,dict) or type(config.get('schema')) is not int or config['schema']!=1:raise RuntimeError('The feature-profile format is unsupported.')
        try:hooks=config['profiles'][name]
        except KeyError as error:raise RuntimeError('The selected feature profile is unavailable.') from error
    _cache=FeatureRoutes(name,hooks,core_api=CORE_API);_cached_name=name
    return _cache


def profile_name():return active().name

def available(hook):return active().available(hook)

def install(hook,target):return active().install(hook,target)

def dispatch(hook,*args,**kwargs):return active().dispatch(hook,*args,**kwargs)


def signature():return active().signature()
