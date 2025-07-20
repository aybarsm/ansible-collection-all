from ansible.plugins.action import ActionBase

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars=None):
        result = super().run(tmp, task_vars)

        # Read the 'items' argument from the task
        facts = self._task.args.get('facts', [])

        if not isinstance(facts, dict):
            result.update({
                "failed": True,
                "msg": "The 'facts' parameter must be a dict."
            })
            return result
        
        return {
            'ansible_facts': facts,
            'changed': False
        }
