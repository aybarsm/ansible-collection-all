### BEGIN: Imports
import typing as t
from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    is_enumeratable
)
from ansible_collections.aybarsm.all.plugins.module_utils._app.conf import CONF
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Fs(Role):
    def _resolve_lvm_conf_value(self, val: t.Any) -> str:
        if isinstance(val, int):
            return str(val)
        else:
            return Str.wrap(str(val), '"', '"')

    def _resolve_lvm_conf_entry(self, key: str, val: t.Any) -> str:
        key = str(key).strip()
        
        if is_enumeratable(val):
            val = [self._resolve_lvm_conf_value(_) for _ in val]
            val = Str.wrap(str(val), '[ ', ' ]')
        else:
            val = self._resolve_lvm_conf_value(val)
        
        return f'{key} = {val}'
        
    def resolve_lvm_conf(self) -> None:
        ok = 'ok'
        # for section in CONF['fs']['lvm']['sections']:
            