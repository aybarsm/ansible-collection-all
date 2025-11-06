import re
from ansible_collections.aybarsm.all.plugins.module_utils.roles.proxmox import Proxmox
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Cache, Validate, Str, Validator, Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.channel import Channel

class HostInit:
    def __init__(self, role: Proxmox):
        self.role = role

    def run(self):
        host = self.role.host()
        self.role.set_cache(Fluent(self.role.vars('proxmox__init.result', {})))

        self._resolve_pve(host)
    
    def _resolve_pve(self, host: str)-> None:
        if not self.role._is(host, 'pve'):
            return

        cluster = self.role._pve_sh(method='get', endpoint='cluster/status', extract='data')
        local = Data.first(
            cluster,
            lambda entry: Validate.is_truthy(Data.get(entry, 'local')),
            default={},
        )

        node = Data.get(local, 'name')
        channel = Channel.make(**{'action_module': self.role._module, 'poll': 2.5})
        Helper.dump(channel.action_module)

        # pve_sh_kwargs = {
        #     'method': 'get',
        #     'endpoint': None,
        #     'wrap_async': True,
        #     '_meta': {
        #         'job': {
        #             'alias': None
        #         }
        #     }
        # }

        # for ep in ['version', 'nodes']:
        #     kwargs = pve_sh_kwargs.copy()
        #     kwargs['endpoint'] = ep
        #     kwargs['_meta']['job']['alias'] = ep
        #     channel.jobs.append(lambda: self.role._pve_sh(**kwargs))

        # if Validate.filled(node):
        #     kwargs = pve_sh_kwargs.copy()
        #     kwargs['endpoint'] = f'nodes/{node}/apt/repositories'
        #     kwargs['_meta']['job']['alias'] = 'repos'
        #     channel.jobs.append(lambda: self.role._pve_sh(**kwargs))
        
        # channel.wait()

        # self.role._set('ret.pve.node', node)
        # self.role._set('ret.pve.cluster', cluster)
        # self.role._set('ret.pve.version', channel.data.get('result.version.data', {}))
        # self.role._set('ret.pve.nodes', channel.data.get('result.nodes.data', []))
        # self.role._set('ret.pve.repos', channel.data.get('result.repos.data', []))
        # self.role._set('ret.pve.channel.data', channel.data.all())