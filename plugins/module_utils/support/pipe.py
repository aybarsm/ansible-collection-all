### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, te, dt, 
    ENUMERATABLE, 
    App, 
)
from ansible_collections.aybarsm.utils.plugins.module_utils.support.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.support.collection import Collection
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Pipe:
    callback: t.Optional[t.Callable]
    data: Fluent
    items: Collection

    def __init__(
        self, 
        callback: t.Optional[t.Callable] = None,
        data: t.Any = {}, 
        items: t.Any = [], 
        /
    ):
        self.callback = callback
        self.data = Fluent.make(data)
        self.items = Collection.make(items)

    @classmethod
    def make(cls, callback: t.Optional[t.Callable] = None, data: t.Any = {}, items: t.Any = [], /) -> te.Self:
        if isinstance(data, Pipe):
            return data if type(data) is cls else cls(cls.callback, cls.data, cls.items)
        
        return cls(callback, data, items)
    
    # def exec(*args, **kwargs):
        