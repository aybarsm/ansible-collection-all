from __future__ import annotations
### BEGIN: Imports
import typing as t
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

def from_getent(
    data: t.Mapping, 
    users: t.Sequence[str] = [], 
    only: t.Sequence[str] = [],
) -> dict:
    ret = {
        'user': {},
        'listed': [],
    }
    
    for user, ent in data.items():
        if len(users) > 0 and not user in users:
            continue
        
        item = {
            'user': user,
        }

        for idx, prop in enumerate(['pwd', 'uid', 'gid', 'gecos', 'home', 'shell']):
            if len(only) > 0 and not prop in only:
                continue
            
            item[prop] = ent[idx]
        
        ret['user'][user] = item
        ret['listed'].append(item)
    
    return ret

class FilterModule(object):
    def filters(self):
        return {
            'from_getent': from_getent,
        }