### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, re, netaddr, 
    to_text, raise_if, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Auth(Manager):
    def facts_host(self):
        self.ret.reset({
            'cfg': self._resolve_role_cfg(),
        })

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
        return {}