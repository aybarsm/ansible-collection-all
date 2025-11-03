from __future__ import annotations
from typing import Optional
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Proxmox(self._task.args.copy(), task_vars) #type: ignore
        action.set_module(self)
        # lookup = lookup_loader.get(
        #     'ansible.builtin.inventory_hostnames',
        #     loader=self._loader,
        #     templar=self._templar
        # )

        # lookup_res = lookup.run(['proxmox'], variables=task_vars)
        lookup_res = action._lookup('ansible.builtin.inventory_hostnames', 'proxmox')

        return {'lookup': lookup_res}