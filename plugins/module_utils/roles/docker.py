### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    re,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Docker(Manager):
    def facts_host(self):
        self._resolve_role_cfg()
        self.ret.reset({
            'cfg': self.meta.get('role.cfg', {}),
        })

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
        return {}