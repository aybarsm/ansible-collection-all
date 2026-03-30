### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, dp, dps, blank, dump, to_list, sentinel, blank, filled, 
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeMatch
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Data:
    @staticmethod
    def pydash():
        return pydash
    
    @staticmethod
    def get(data, key, default: t.Any = None) -> t.Any:
        return pydash.get(data, dp(key), default)
    
    @staticmethod
    def set(data, key, value):
        pydash.set_(data, dp(key), value)
        return data
    
    @staticmethod
    def unset(data, *args):
        if blank(args):
            return data
        
        for key_ in dps(*args):
            pydash.unset(data, key_)

        return data
    
    @staticmethod
    def has(data, *args, match: t.Union[ModeMatch, str] = ModeMatch.ANY) -> bool:
        if blank(args):
            raise ValueError('No keys provided to check existence')
        
        match = ModeMatch.make(match)
        for key_ in dps(*args):
            res = pydash.has(data, key_)

            if res != None:
                return res
        
        return match.final()

    @staticmethod
    def blank(data, *args, match: t.Union[ModeMatch, str] = ModeMatch.ANY) -> bool:
        if blank(args):
            raise ValueError('No keys provided to check blank')
        
        match = ModeMatch.make(match)
        for key_ in dps(*args):
            res = blank(Data.get(data, key_, sentinel().UNSET))

            if res != None:
                return res
        
        return match.final()
    
    @staticmethod
    def filled(data, *args, match: t.Union[ModeMatch, str] = ModeMatch.ALL) -> bool:
        if blank(args):
            raise ValueError('No keys provided to check filled')
        
        return not Data.blank(data, *args, match)
    
    @staticmethod
    def filled_or(data, default: t.Any, key: t.Optional[t.Union[str, int]] = None) -> bool:
        if not blank(key) and not Data.blank(data, key):
            return Data.get(data, key)
        
        return default
    
    @staticmethod
    def flatten(data: t.Any, levels: t.Optional[int] = None, skip_nulls: bool = False) -> list[t.Any]:
        ret = pydash.flatten_deep(data) if not levels else pydash.flatten_depth(data, levels)
        
        if skip_nulls:
            ret = [_ for _ in ret if _ not in (None, 'None', 'null', 'Null')]
        
        return ret

    @staticmethod
    def combine(
        *args,
        recursive: bool = False,
        list_merge: t.Literal['append', 'append_rp', 'keep', 'prepend', 'prepend_rp', 'replace'] = 'replace',
        reverse: bool = False,
    ) -> dict:
        from ansible.plugins.filter.core import combine
        
        if reverse:
            args = list(reversed(args))
        
        return combine(*args, recursive=recursive, list_merge=list_merge)
    
    @staticmethod
    def combine_by(
        by: t.Union[str, t.Sequence[str], t.Callable],
        *args,
        **kwargs
    ) -> t.Union[dict, list[dict]]:
        if blank(args) or blank(by):
            return {}
        
        if isinstance(by, t.Callable):
            args = Data.pydash().map_(args, by)
            return Data.combine(*args, **kwargs)
        
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        by = Data.uniq(Convert.to_list(by))
        
        ret = {}
        for item in args:
            item_hash = Convert.to_mapping_hash(item, by)

            if item_hash not in ret:
                ret[item_hash] = []
            
            ret[item_hash].append(item)
        
        return [items_[0] if len(items_) == 1 else Data.combine(*items_, **kwargs) for items_ in ret.values()]
    
    @staticmethod
    def uniq(data: t.Iterable):
        return Data.pydash().uniq(data)

    @staticmethod
    def uniq_by(data: t.Iterable, by: t.Any, /,) -> list[t.Any]:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if Validate.enumeratable_of(data, t.Mapping) and (isinstance(by, str) or Validate.enumeratable_of(by, str)):
            by = Data.uniq(to_list(by))
            ret = {}
            for item in data:
                item_hash = Convert.to_mapping_hash(item, by)

                if item_hash not in ret:
                    ret[item_hash] = item
            
            return list(ret.values())

        return Data.pydash().uniq_by(data, by)

    @staticmethod
    def keys(data: t.Any) -> list:
        return Data.pydash().keys(data)
    
    @staticmethod
    def values(data: t.Any) -> list:
        return Data.pydash().values(data)

    @staticmethod
    def map_values_deep(data: t.Iterable, iteratee = None):
        Data.pydash().map_values_deep(data, iteratee)
        return data

    @staticmethod
    def each_values_deep(data: t.Iterable, iteratee = None):
        Data.map_values_deep(Data.pydash().clone_deep(data), iteratee)
        return data
    
    @staticmethod
    def omit(data: t.Iterable, *properties):
        return pydash.omit(data, *properties)

    @staticmethod
    def pick(data: t.Iterable, *properties):
        return pydash.pick(data, *properties)
    
    @staticmethod
    def __push_unshift(data: t.Iterable, *items, action: t.Literal['push', 'unshift'], key = None):
        if blank(items):
            return data

        target = data

        if filled(key):
            target = list(Data.get(data, key, []))
        
        if action == 'push':
            pydash.push(target, *items) #type: ignore[assignment]
        elif action == 'unshift':
            pydash.unshift(target, *items) #type: ignore[assignment]
        
        if filled(key):
            data = Data.set(data, key, target)
        
        return data

    @staticmethod
    def push(data: t.Iterable, *items, key = None):
        return Data.__push_unshift(data, *items, action='push', key=key)
    
    @staticmethod
    def unshift(data: t.Iterable, *items, key = None):
        return Data.__push_unshift(data, *items, action='unshift', key=key)