### BEGIN: Imports
import typing as t
import pydash
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Data:
    @staticmethod
    def pydash():
        return pydash
    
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