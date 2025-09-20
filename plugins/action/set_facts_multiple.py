from __future__ import annotations

from ansible.errors import AnsibleActionFail
from ansible.module_utils.parsing.convert_bool import boolean
from ansible.plugins.action import ActionBase

class ActionModule(ActionBase):

    TRANSFERS_FILES = False
    _requires_connection = False

    def run(self, tmp=None, task_vars=None):
        if task_vars is None:
            task_vars = dict()

        result = super(ActionModule, self).run(tmp, task_vars)
        del tmp

        facts = {}
        set_facts = self._task.args.get('facts', [])
        cacheable = boolean(self._task.args.pop('cacheable', False))

        if self._task.args:
            for (k, v) in set_facts.items():
                k = self._templar.template(k)

                facts[k] = v
        else:
            raise AnsibleActionFail('No key/value pairs provided, at least one is required for this action to succeed')

        if facts:
            result['ansible_facts'] = facts
            result['_ansible_facts_cacheable'] = cacheable
        else:
            raise AnsibleActionFail('Unable to create any variables with provided arguments')

        return result
