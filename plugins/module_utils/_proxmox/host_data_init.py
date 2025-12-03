import typing as t
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers.definitions import (
    GenericStatus, StatusChangedEvent
)
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Task, TaskGroup, TaskPipeline
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Utils, Validate

class HostDataInit(Proxmox):
    def host_data_init(self) -> None:
        self.ret.set('host', self.host())
        self.ret.set('cfg', self.meta.get('role.cfg', {}))
        
        self._resolve_node_tags()
        self._resolve_pve_info()

        # module = self.get_module_action()
        
        # if module:
        #     Utils.dump(module._connection.exec_command)

        # pipeline = TaskPipeline()
        # groups = [
        #     TaskGroup(alias='pre', is_concurrent=True),
        #     TaskGroup(alias='secondary', is_concurrent=True),
        # ]
        # pipeline.add([
        #     Task(
        #         callback=lambda: self.ret.set('pve.sh.cluster.status', self._pve_sh('get', 'cluster/status')),
        #         alias='cluster.status',
        #         group=groups[0],
        #     ),
        #     Task(
        #         callback=lambda: self.ret.set('pve.sh.version', self._pve_sh('get', 'version')),
        #         alias='version',
        #         group=groups[0],
        #     ),
        #     Task(
        #         callback=lambda: self.ret.set('pve.sh.nodes', self._pve_sh('get', 'nodes')),
        #         alias='nodes',
        #         group=groups[0],
        #     ),
        # ])
        
        # pipeline.dispatch()

        # for task in pipeline.all():
        #     if task.status.value == 'completed':
        #         continue

        #     self.ret.set(f'pve._meta.{str(task.alias)}', {'status': task.status.value, 'result': Convert.to_text(task.result)})

    def _resolve_node_tags(self) -> None:
        node_roles = self.ret.get('cfg.node.roles', [])
        
        for role in ['pve', 'pbs', 'pmg', 'ceph', 'pve_cluster']:
            check = []
            if role not in ['pve_cluster']:
                check.append(role in node_roles)
            
            if role in ['ceph', 'pve_cluster']:
                check.append(self.ret.get('is.pve'))

                if role == 'pve_cluster':
                    check.append(self.ret.filled('cfg.pve_cluster.name'))
            
            self.ret.set(f'is.{role}', all(check))

    def _resolve_pve_info(self) -> None:
        # if not self.is_node('pve') or not self._is_play_kind('deploy'):
        #     return
        commands = {}

        for idx, ep in enumerate(['cluster/status', 'version', 'nodes']):
            cmd_key = str(idx + 1)
            commands[cmd_key] = {
                'path': f'pve.sh.{ep.replace('/', '.')}',
                'cmd': self._pve_sh('get', ep, as_command=True),
            }
        
        if self.is_node('pve_cluster'):
            cmd_key = str(int(list(commands.keys())[-1]) + 1)
            commands[cmd_key] = {
                'path': 'pve.cm.status',
                'cmd': self._pve_cm('status', as_command=True)
            }
        
        

        # groups = [
        #     TaskGroup(alias='pre', is_concurrent=True),
        #     TaskGroup(alias='secondary', is_concurrent=True),
        # ]
        # pipeline = TaskPipeline()
        
        # for ep in ['cluster/status', 'version', 'nodes']:
        #     pipeline.add(Task(
        #             callback=lambda ep=ep: self._pve_sh('get', ep), 
        #             alias=f'pve.sh.{ep.replace('/', '.')}',
        #             group=groups[0],
        #             on_status_change=self.__on_task_status_change,
        #         )
        #     )

        # if self.is_node('pve_cluster'):
        #     pipeline.add(
        #         Task(
        #             callback=lambda: self._pve_cm('status', no_exception=True, clean_lines=True),
        #             alias='pve.cm.status',
        #             group=groups[0],
        #             on_status_change=self.__on_task_status_change,
        #         )
        #     )
        
        # for ep in ['apt/repositories', 'certificates/info']:
        #     pipeline.add(Task(
        #             callback=lambda ep=ep: Utils.when(
        #                 lambda: self.ret.get('pve._meta.node'),
        #                 lambda node_, ep=ep: self._pve_sh('get', f'nodes/{node_}/{ep}'),
        #                 lambda ep=ep: ValueError(f'Node name not found to query `nodes/{{node}}/{ep}` endpoint.'),
        #             ),
        #             alias=f'pve.sh.{ep.replace('/', '.')}',
        #             group=groups[1],
        #             on_status_change=self.__on_task_status_change,
        #         )
        #     )
        
        # pipeline.dispatch()
    
    def __on_task_status_change(self, event: StatusChangedEvent) -> None:
        task: Task = event.related
        status: GenericStatus = event.current
        
        self.ret.append(f'pve._meta.{str(task.alias)}.statuses', {'pre': event.previous.value, 'now': event.current.value})
        
        if not status.finished():
            return
        
        self.ret.set(str(task.alias), task.result)

        if task.alias == 'pve.sh.cluster.status':
            local = Data.first(
                task.result,
                lambda entry: Validate.truthy(Data.get(entry, 'local')),
                default={},
            )

            self.ret.set('pve._meta.node', Data.get(local, 'name'))