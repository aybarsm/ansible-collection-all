### BEGIN: Imports
import typing as t
import pydash
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

def _dp(key) -> str:
    from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
    return Convert.to_data_path(key)

class Data:
    @staticmethod
    def pydash():
        return pydash
    
    @staticmethod
    def get(data, key, default: t.Any = None):
        return pydash.get(data, _dp(key), default)
    
    @staticmethod
    def set(data, key, value):
        pydash.set_(data, _dp(key), value)
        return data
    
    @staticmethod
    def unset(data, *key):
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if Validate.blank(key):
            return data
        
        for key_ in Data.uniq(Data.pydash().map_(key, lambda _ : _dp(_))):
            pydash.unset(data, key_)

        return data
    
    @staticmethod
    def has(data, key) -> bool:
        return pydash.has(data, _dp(key))

    @staticmethod
    def blank(data, key) -> bool:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        return Validate.blank(Data.get(data, _dp(key), Sentinel.UNSET))
    
    @staticmethod
    def filled(data, key) -> bool:
        return not Data.blank(data, key)
    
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
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if len(args) == 0 or Validate.blank(by):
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
    def uniq_by(data: t.Iterable, by: t.Any) -> list[t.Any]:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if Validate.enumeratable_of(data, t.Mapping) and (isinstance(by, str) or Validate.enumeratable_of(by, str)):
            by = Data.uniq(Convert.to_list(by))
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