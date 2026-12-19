"""Lossless bounded pages for large native recovery evidence."""
import json


def pages(current, saved, current_label='Current', saved_label='Saved / proposed', size=2400):
    if type(size) is not int or size < 1:
        raise ValueError('Record page size must be a positive integer.')
    text = (current_label + '\n' + json.dumps(current, ensure_ascii=False, indent=2) + '\n\n'
            if current_label is not None else '')
    text += saved_label + '\n' + json.dumps(saved, ensure_ascii=False, indent=2)
    return tuple(text[i:i+size] for i in range(0,len(text),size)) or ('',)
