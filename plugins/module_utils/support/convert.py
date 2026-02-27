### BEGIN: Imports
import typing as t
import datetime
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Convert:
    @staticmethod
    def to_text(data: t.Any, **kwargs) -> str:
        from ansible.module_utils.common.text.converters import to_text
        return to_text(data, **kwargs)
    
    @staticmethod
    def to_bytes(data: t.Any, **kwargs) -> bytes:
        from ansible.module_utils.common.text.converters import to_bytes
        return to_bytes(data, **kwargs)

    @staticmethod
    def from_getent(
        data: t.Mapping, 
        users: t.Sequence[str] = [], 
        only: t.Sequence[str] = [],
    ) -> dict:
        ret = {}
        
        for user, ent in data.items():
            if len(users) > 0 and not user in users:
                continue
            
            ret[user] = {
                'user': user,
            }

            for idx, prop in enumerate(['pwd', 'uid', 'gid', 'gecos', 'home', 'shell']):
                if len(only) > 0 and not prop in only:
                    continue
                
                ret[user][prop] = ent[idx]
        
        return ret

    @staticmethod
    def to_lofs(
        data: t.Mapping[str, t.Sequence[t.Any]], 
        defaults: t.Mapping = {},
        combines: t.Sequence | t.Mapping = [],
        combine_args: t.Mapping = {},
    ) -> list[dict]:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
        data = dict(data)
        defaults = dict(defaults)
        combine_args = dict(combine_args)
        
        data_keys = list(data.keys())
        ret = []

        for idx_item in range(0, len(data[data_keys[0]])):
            new_item = defaults.copy()

            if len(combines) > 0 and Data.pydash().has(combines, str(idx_item)):
                new_item = Data.combine(new_item, Data.pydash().get(combines, str(idx_item)), **combine_args)

            for data_key in data_keys:
                Data.pydash().set_(new_item, data_key, data[data_key][idx_item])

            ret.append(new_item)

        return ret
    
    @staticmethod
    def from_ts(
        ts: t.Optional[datetime.datetime] = None, 
        mod: t.Optional[t.Literal['raw', 'string', 'long', 'safe', 'long_safe', 'timestamp', 'asn1']] = None,
    ) -> datetime.datetime | int | str:
        ts = ts if ts else datetime.datetime.now(datetime.timezone.utc)
        
        if not mod:
            return ts
        
        as_ = str(mod).lower()
        match as_:
            case 'string':
                return str(ts.strftime("%Y-%m-%dT%H:%M:%SZ"))
            case 'long':
                return str(ts.strftime("%Y-%m-%dT%H:%M:%S") + f".{ts.microsecond * 1000:09d}Z")
            case 'safe':
                return str(ts.strftime("%Y%m%dT%H%M%SZ"))
            case 'long_safe':
                return str(ts.strftime("%Y%m%dT%H%M%S") + f".{ts.microsecond * 1000:09d}Z")
            case 'timestamp':
                return int(ts.timestamp())
            case 'asn1':
                return str(ts.strftime('%Y%m%d%H%M%SZ'))
            case _:
                return ts

    @staticmethod
    def to_enumeratable(*data: t.Any) -> list:
        ret = []

        for item in data:
            if isinstance(item, t.Mapping):
                ret.append(list(dict(item).values()))
            elif not isinstance(item, (str, bytes)) and isinstance(item, t.Sequence):
                ret.append(list(item))
            else:
                ret.append([item])
            
        return ret[0] if len(data) == 1 else ret