from __future__ import annotations
import time
from typing import Optional, Mapping
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Helper, Data, Validate
from ansible_collections.aybarsm.utils.plugins.module_utils.channel import Channel

# def channel_on_job_start(job: Mapping, channel: Channel)-> str:
#     jid = Data.get(job, 'ansible_job_id')
#     async_file = Data.get(job, 'results_file')
#     async_dir = Helper.dirname(async_file)

#     channel.data.set(f'start.{jid}', Helper.copy(job))
    
#     channel.data.set(f'_meta.{jid}', {
#         'jid': jid,
#         'async_file': async_file,
#         'async_dir': async_dir,
#     })

#     return jid

# def channel_on_status(jid: str, channel: Channel, action: Proxmox)-> bool:
#     async_dir = channel.data.get(f'_meta.{jid}.async_dir')
#     res = action._async_status(jid, async_dir)
#     is_finished = Validate.truthy(Data.get(res, 'finished'))
    
#     if is_finished:
#         channel.data.set(f'result.{jid}', Helper.copy(res))

#     return is_finished

# def channel_on_complete(jid: str, channel: Channel, action: Proxmox)-> None:
#     jid = jid
#     async_dir = channel.data.get(f'_meta.{jid}.async_dir')

#     action._async_status(jid, async_dir, False)


class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        action = Proxmox(self._task.args.copy(), task_vars) #type: ignore
        
        channel = Channel.make(**{'action_module': self, 'poll': 2.5})


        # jobs = {
        #     'host': Data.get(task_vars, 'inventory_hostname'),
        #     'init': {},
        #     'status': {},
        #     'started': Helper.ts(),
        # }

        # for job, ep in {'cluster': 'cluster/status', 'version': 'version', 'nodes': 'nodes'}.items():
        #     jobs['init'][job] = self._execute_module(
        #         module_name = 'aybarsm.utils.pve_sh',
        #         module_args = {'method': 'get', 'endpoint': ep},
        #         wrap_async = True,
        #         task_vars = task_vars,
        #     )
            
        # while True:
        #     ts = Helper.ts()
        #     diff = ts - jobs['started']
            
        #     if diff.total_seconds() > 30:
        #         Helper.dump('GIVE UP')
        #         break

        #     time.sleep(5)
        #     for name_, job in jobs['init'].items():
        #         init_finished = Validate.truthy(Data.get(job, 'finished'))
        #         statuses = Data.get(jobs, f'status.{name_}', [])
        #         last_status = statuses[-1] if Validate.filled(statuses) else {}
        #         status_finished = Validate.truthy(Data.get(last_status, 'finished'))
        #         if init_finished or status_finished:
        #             continue
                
        #         jid = Data.get(job, 'ansible_job_id')
        #         results_file = Data.get(job, 'results_file')
        #         async_dir = Helper.dirname(results_file)
        #         Data.append(jobs, f'status.{name_}', self._execute_module(
        #             module_name = 'ansible.builtin.async_status',
        #             module_args = {'jid': jid, '_async_dir': async_dir},
        #             task_vars = task_vars,
        #         ))
        
        # channel = Channel(
        #     on_job_start = channel_on_job_start,
        #     on_status = lambda jid, chan: channel_on_status(jid, chan, action),
        #     on_complete = lambda jid, chan: channel_on_complete(jid, chan, action),
        # )

        # channel = Channel(
        #     on_job_start = action.channel_on_job_start,
        #     on_status = action.channel_on_status,
        #     on_complete = action.channel_on_complete,
        # )

        # for job, ep in {'cluster': 'cluster/status', 'version': 'version', 'nodes': 'nodes'}.items():
        #     channel.jobs.append(lambda: action._pve_sh(
        #         method = 'get',
        #         endpoint = ep,
        #         wrap_async = True,
        #     ))

        # channel.wait()
        
        # jobs = {
        #     'host': Data.get(task_vars, 'inventory_hostname'),
        #     'data': channel.data.all(),
        # }

        

        # res = self._execute_module(
        #     module_name = 'aybarsm.utils.pve_sh',
        #     module_args = {'method': 'get', 'endpoint': 'cluster/status'},
        #     wrap_async = True,
        #     task_vars = task_vars,
        # )

        # Helper.dump(jobs)


        return {'result': 'ok'}
        
        # 
        # # lookup = lookup_loader.get(
        # #     'ansible.builtin.inventory_hostnames',
        # #     loader=self._loader,
        # #     templar=self._templar
        # # )

        # # lookup_res = lookup.run(['proxmox'], variables=task_vars)
        # lookup_res = action._lookup('ansible.builtin.inventory_hostnames', 'proxmox')

        # return {'lookup': lookup_res}