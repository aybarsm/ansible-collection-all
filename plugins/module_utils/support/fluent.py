### BEGIN: Imports
import typing as t
from pydash.chaining.chaining import Chain
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils.support.convert import Convert
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

def _dp(*segments: t.Union[str, int]) -> str:
    return Convert.to_data_path(*segments)

class Fluent(Chain):
    def blank(self, key: t.Optional[t.Union[str, int]] = None) -> bool:
        return Validate.blank(self.value if key == None else self.get(_dp(key), Sentinel.UNSET))

    def filled(self, key: t.Optional[t.Union[str, int]] = None) -> bool:
        return Validate.filled(self.value if key == None else self.get(_dp(key), Sentinel.UNSET))
