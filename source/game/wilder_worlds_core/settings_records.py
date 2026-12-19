"""Keep unregistered native settings passive and separate from active options."""
from copy import deepcopy


def mapping(data):
    if not isinstance(data,dict) or any(not isinstance(key,str) for key in data):
        raise ValueError('Saved settings must contain named fields.')
    return data


def preserve(data,registered):
    mapping(data)
    return {key:deepcopy(value) for key,value in data.items() if key not in registered}


def merged(active,retained):
    result=deepcopy(mapping(retained))
    result.update(deepcopy(mapping(active)))
    return result
