from __future__ import annotations
import time
from typing import Optional, Mapping
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Helper, Data, Validate
from ansible_collections.aybarsm.utils.plugins.module_utils.channel import Channel

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        ret = {}
        action = Proxmox(self._task.args.copy(), task_vars) #type: ignore
        action.set_action_module(self)

        ret = action._pve_sh_new('get', 'version')

        # host = Data.get(task_vars, 'inventory_hostname')
        # channel = Channel.make(**{'manager': action, 'poll': 2.5})

        # pve_sh_kwargs = {
        #     'method': 'get',
        #     'endpoint': None,
        #     'wrap_async': True,
        # }

        # for job, ep in {'cluster': 'cluster/status', 'version': 'version', 'nodes': 'nodes'}.items():
        #     kwargs = pve_sh_kwargs.copy()
        #     kwargs['endpoint'] = ep
        #     callback = lambda job_id, chan_: action._pve_sh(**kwargs)
        #     callback.__alias__ = job
        #     channel.jobs.append(callback)
        
        # channel.wait()

        # dump = {
        #     'host': host,
        #     'channel.data': channel.data.all(),
        #     # 'channel.on_start': channel.on_start,
        #     # 'channel.on_status': channel.on_status,
        #     # 'channel.on_complete': channel.on_complete,
        # }

        # Helper.dump(dump)

        return {'result': ret}