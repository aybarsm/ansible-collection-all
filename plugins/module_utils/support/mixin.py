### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, te, dt, uuid, 
    UniqueIdUuid, UniqueAlias, Result, 
    App,
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

@dt.dataclass(kw_only=True)
class IdMixin:
    id: UniqueIdUuid = dt.field(init=False, default_factory=uuid.uuid4, metadata={'frozen': True})
    alias: t.Optional[UniqueAlias] = dt.field(init=True, default=None, metadata={'frozen': True})

class PipeMixin:
    def pipe(self, callback: t.Callable[[te.Self], t.Any]) -> t.Any:
        return callback(self)
    
    def box(self, callback: t.Callable[[te.Self], t.Any]) -> Result:
        result = None
    
        try:
            result = callback(self)
        except Exception as e:
            result = e
            pass

        return Result(value=result)

class CallMixin:
    def call(self, callback: t.Callable, *args, **kwargs) -> t.Any:
        return App.Caller.call(callback, {'self_': self, 'args': args, 'kwargs': kwargs})

class PassableMixin:
    def with_(self, callback: t.Callable[[te.Self], te.Self]) -> te.Self:
        return callback(self)
    
    def tap_(self, callback: t.Callable[[te.Self], t.Any]) -> te.Self:
        callback(self)
        return self

class DataclassMappingMixin(t.Mapping):
    def __dict__(self) -> dict:
        return dt.asdict(self) #type: ignore[assignment]
    
    def __getitem__(self, key):
        return self.__dict__()[key]

    def __iter__(self):
        return iter(self.__dict__())

    def __len__(self):
        return len(self.__dict__())