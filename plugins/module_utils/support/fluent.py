### BEGIN: Imports
import typing as t
from pydash.chaining.chaining import Chain
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Utils
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class Fluent(Chain):
    def all(self) -> t.Any:
        return Utils.to_copied(self._value)
    
    def get(self, key: t.Any, default: t.Any = None) -> t.Any:
        return super().get(key, default).value()