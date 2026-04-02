### BEGIN: Imports
from __future__ import annotations
import typing as t
from ansible.plugins.action import ActionBase
from ansible import constants as C
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars: t.Optional[dict[str, t.Any]] = None):
        super(ActionModule, self).run(tmp, task_vars)

        from ansible_collections.aybarsm.all.plugins.module_utils.support.role import Role
        
        role = Role.make(
            args = self._task.args.copy(),
            vars = (task_vars.copy() if task_vars else {}),
            module = self,
        )

        cache = role.get_ansible_cache()
        cache.set('deneme', {'hebe': 'ok'})
        
        # role.ret['local_tmp'] = str(role._template_raw("lookup('ansible.builtin.config', 'DEFAULT_LOCAL_TMP', on_missing='skip')")).strip()
        return {'result': {
            'local_tmp': C.DEFAULT_LOCAL_TMP,
            'CACHE_PLUGIN': C.CACHE_PLUGIN,
        }}
        # return role.get_result()