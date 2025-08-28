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
        print(set_facts.get('fs__filter', 'NA'))
        cacheable = boolean(self._task.args.pop('cacheable', False))

        if self._task.args:
            for (k, v) in set_facts.items():
                k = self._templar.template(k)  # a rare case where key templating is allowed; backward-compatibility for dynamic storage

                facts[k] = v
        else:
            raise AnsibleActionFail('No key/value pairs provided, at least one is required for this action to succeed')

        if facts:
            # just as _facts actions, we don't set changed=true as we are not modifying the actual host
            result['ansible_facts'] = facts
            result['_ansible_facts_cacheable'] = cacheable
        else:
            # this should not happen, but JIC we get here
            raise AnsibleActionFail('Unable to create any variables with provided arguments')

        return result

# from ansible.plugins.action import ActionBase

# class ActionModule(ActionBase):



#     def run(self, tmp=None, task_vars=None):
#         result = super().run(tmp, task_vars)

#         # Read the 'items' argument from the task
#         facts = self._task.args.get('facts', [])

#         if not isinstance(facts, dict):
#             result.update({
#                 "failed": True,
#                 "msg": "The 'facts' parameter must be a dict."
#             })
#             return result
        
#         return {
#             'ansible_facts': facts,
#             'changed': False,
#             '_ansible_facts_cacheable': False
#         }
