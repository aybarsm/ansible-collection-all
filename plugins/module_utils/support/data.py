### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, inspect, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import (
    ModeMatch
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Data:
    @staticmethod
    def get(data: t.Any, key: t.Any, default: t.Any = None) -> t.Any:
        return App.Pydash.get(data, key, default)
    
    @staticmethod
    def filled(data: t.Any, key: t.Any) -> bool:
        return App.Validate.filled(Data.get(data, key, App.Sentinel.UNSET))

    @staticmethod
    def contains(
        data: t.Any,
        *args: t.Any,
        match: str | ModeMatch = ModeMatch.ANY,
    ) -> bool:
        if len(args) == 0:
            raise ValueError('Empty contains search arguments provided')
        
        match = ModeMatch.make(match)
        if isinstance(data, t.Mapping):
            data = data.values()
        
        for needle_ in args:
            res = match.early(needle_ in data)
            if res != None:
                return res
        
        return match.final()
    