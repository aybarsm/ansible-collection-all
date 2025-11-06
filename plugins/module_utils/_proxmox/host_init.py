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
        channel = Channel.make(**{'manager': self.role, 'poll': 1})

        pve_sh_kwargs = {
            'method': 'get',
            'endpoint': None,
            'wrap_async': True,
        }

        for ep in ['version', 'nodes']:
            kwargs = pve_sh_kwargs.copy()
            kwargs['endpoint'] = ep
            callback = lambda job_id, chan_: self.role._pve_sh(**kwargs)
            callback.__alias__ = ep
            channel.jobs.append(callback)

        if Validate.filled(node):
            kwargs = pve_sh_kwargs.copy()
            kwargs['endpoint'] = f'nodes/{node}/apt/repositories'
            callback = lambda job_id, chan_: self.role._pve_sh(**kwargs)
            callback.__alias__ = 'repos'
            channel.jobs.append(callback)
        
        channel.wait()

        self.role._set('ret.pve.node', node)
        self.role._set('ret.pve.cluster', cluster)
        self.role._set('ret.pve.version', channel.data.get('result.version.data', {}))
        self.role._set('ret.pve.nodes', channel.data.get('result.nodes.data', []))
        self.role._set('ret.pve.repos', channel.data.get('result.repos.data', []))