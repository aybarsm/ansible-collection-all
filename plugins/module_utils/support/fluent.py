### BEGIN: Imports
import typing as t
from pydash.chaining.chaining import Chain
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import dp, blank, filled
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class Fluent(Chain):
    def blank(self, key: t.Optional[t.Union[str, int]] = None) -> bool:
        return blank(self.value if key == None else self.get(dp(key), Sentinel.UNSET))

    def filled(self, key: t.Optional[t.Union[str, int]] = None) -> bool:
        return filled(self.value if key == None else self.get(dp(key), Sentinel.UNSET))
