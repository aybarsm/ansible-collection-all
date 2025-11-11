import re, json, base64
from typing import Any, Mapping, Optional, Iterable
from ansible.errors import AnsibleActionFail
from ansible.playbook.task import ActionBase
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Validate, Fluent, Helper, Str

class Proxmox(RoleManager):
    _CONF = {
        'markers': {
            'sshd_config': 'Proxmox SSH Daemon Configuration (managed by ansible)',
            'secure_sshd': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
            'pve': {
                'cluster': {
                    'hosts_file_adjusted': 'Proxmox PVE Adjusted Hosts File Configuration (managed by ansible)',
                    'hosts_file_cluster': 'Proxmox PVE Cluster Hosts File Configuration (managed by ansible)',
                    'ssh_config': 'Proxmox PVE Cluster SSH Client Configuration (managed by ansible)',
                    'sshd_config': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
                    'known_hosts': 'Proxmox PVE Cluster Known Hosts File Configuration (managed by ansible)'
                }
            },
        },
        'type_role_cfg': {
            'node_roles': 'iterable',
            'node_sshd_config_extra_lines': 'iterable',
            'node_ssh_port': 'int',
            'enterprise': 'truthy',
        },
        'default_role_cfg': [
            'node_ssh_port', 
            'node_sshd_config_extra_lines',
            'node_path_sshd_config', 
            'node_sshd_config_insert_before',
            'node_sshd_config_insert_after'
            'enterprise'
        ],
        'tags': [
            'deploy', 
            'pve::cluster::deploy', 
            'pve::deploy'
        ],
        'tasks': {
            'result_role_data': 'proxmox__data.result',
            'result_host_data': 'proxmox__host_data.result',
            'pve_c': {
                'ssh_key': 'proxmox__exec_cluster_root_user.ssh_public_key',
                'stat_ssh_key': 'proxmox__stat_cluster_root_user_ssh_public_key.stat.exists',
                'content_ssh_key': 'proxmox__get_cluster_root_user_ssh_public_key.content',
                'content_known_hosts': 'proxmox__get_cluster_root_user_ssh_known_hosts.content',
                'content_host_key': 'proxmox__get_cluster_host_public_key_file.content',
                'content_hosts': 'proxmox__get_cluster_hosts_file.content',
            }
        },
        'regex': {
            'pvecm': {
                'cluster_missing': '^Error:.*is this node part of a cluster?$'
            }
        }
    }

    def role_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_init import RoleDataInit
        RoleDataInit(self).run()
            
    def host_data_init(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_init import HostDataInit
        HostDataInit(self).run()
    
    def role_data_consolidate(self):
        from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_consolidate import RoleDataConsolidate
        RoleDataConsolidate(self).run()

    def _pve_sh(self, method: str, endpoint: str, options: str = ''):
        method = method.strip().lower()
        if method not in ['create', 'delete', 'get', 'ls', 'set', 'usage']:
            raise ValueError(f'Invalid pvesh method [{method}]')
        
        endpoint = '/' + str(endpoint).strip().strip('/')

        cmd = f'pvesh {method} {endpoint} --output-format=json'
        if Validate.filled(options):
           cmd += f' {options.strip()}'

        ret = self._exec_cmd(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        ret = str(ret['stdout']).strip()
        if not Validate.is_json_string(ret):
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: Invalid json string: {ret}')
        
        return json.loads(ret)
    
    def _pve_cm(self, method: str, options: str = '', **kwargs)-> dict:
        method = method.strip().lower()
        if method not in ['qdevice', 'addnode', 'apiver', 'create', 'delnode', 'add', 'expected', 'keygen', 'mtunnel', 'nodes', 'status', 'updatecerts']:
            raise ValueError(f'Invalid pvecm method [{method}]')

        no_exception = Validate.truthy(kwargs.pop('no_exception', False))
        lines = Validate.truthy(kwargs.pop('lines', False))
        clean_lines = Validate.truthy(kwargs.pop('clean_lines', False))

        cmd = f'pvecm {method}'
        if Validate.filled(options):
           cmd += f' {options.strip()}'

        ret = self._exec_cmd(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0 and not no_exception:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        if lines or clean_lines:
            ret['lines'] = ret.get('stderr_lines', []) + ret.get('stdout_lines', [])
            if clean_lines:
                ret['lines'] = Data.reject(Data.map(
                    ret['lines'],
                    lambda entry: re.sub(r'\s+', ' ', str(entry).strip())
                ),
                lambda entry: Validate.blank(entry)) 
        
        return ret

    def _play_hash(self):
        return self.cache.get('play.id.hash')
    
    def _is(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.is.{of}'))
    
    def _is_pve(self, host: str)-> bool:
        return self._is(host, 'pve')

    def _is_ceph(self, host: str)-> bool:
        return self._is(host, 'ceph')

    def _is_pve_cluster(self, host: str)-> bool:
        return self._is(host, 'pve_cluster')
    
    def _is_pbs(self, host: str)-> bool:
        return self._is(host, 'pbs')
    
    def _is_pmg(self, host: str)-> bool:
        return self._is(host, 'pmg')
    
    def _has(self, host: str, of: str)-> bool:
        return Validate.truthy(self.cache.get(f'hosts.{host}.has.{of}'))
    
    def _run_tag(self, *args):
        for tag_ in args:
            tag_key = self._get_play_run_tag_key(tag_)
            if Validate.truthy(self.cache.get(f'play.tags.{tag_key}')):
                return True

        return False
    
    def _conf(self, key: str = '', default = None):
        return Data.get(self._CONF, Helper.data_key(key), default)
    
    def _get_host(self, host: str, key: str = '', default = None):
        return self.cache.get(Helper.data_key(f'hosts.{host}', key), default)
    
    def _get_host_cfg(self, host: str, key: str = '', default = None):
        return self.cache.get(Helper.data_key(f'hosts.{host}.cfg', key), default)

    def _get_node(self, host: str, key: str = '', default = None):
        return self.cache.get(Helper.data_key(f'hosts.{host}.node', key), default)

    def _get_host_pve(self, host: str, key: str = '', default = None):
        return self.cache.get(Helper.data_key(f'hosts.{host}.pve', key), default)
    
    def _get_host_pve_cluster(self, host: str, key: str = '', default = None):
        return self.cache.get(Helper.data_key(f'hosts.{host}.pve.cluster', key), default)
    
    def _get_pve(self, key: str = '', default: Any = None):
        return self.cache.get(Helper.data_key('pve', key), default)
    
    def _get_pve_clusters(self, key: str = '', default: Any = None):
        return self.cache.get(Helper.data_key('pve.clusters', key), default)
    
    def _get_pve_cluster(self, name: str, key: str = '', default: Any = None):
        return self.cache.get(Helper.data_key(f'pve.clusters.{name}', key), default)
    
    # def _get_pve_clusters(self):
    #     return self.cache.get('pve.clusters', {})
    
    # def _get_pve_cluster(self, cluster: str, key: str = '', default = None):
    #     target_key = f'pve.clusters.{cluster}'
    #     if Validate.filled(key):
    #         target_key += f'.{key}'
    #     return self.cache.get(target_key, default)
    
    # def _get_cfg(self, host: str, key: str, default: Any = None):
    #     key = key.strip().strip('.').strip()
    #     target_key = f'hosts.{host}.cfg'
    #     if Validate.filled(key):
    #         target_key += f'.{key}'
    #     return self.cache.get(target_key, default)
    
    # def _get_pve(self, host: str, key: str, default: Any = None):
    #     key = key.strip().strip('.').strip()
    #     target_key = f'hosts.{host}.pve'
    #     if Validate.filled(key):
    #         target_key += f'.{key}'
    #     return self.cache.get(target_key, default)
    
    
    
    def _get_pve_sh_endpoint(self, host: str, endpoint: str)-> str:
        for stub in ['node']:
            stub_val = self._get_pve(host, f'info._meta.{stub}')
            if Validate.filled(stub_val):
                endpoint = endpoint.replace(f'{{{stub}}}', Helper.to_text(stub_val))
        
        return endpoint
    
    def to_module_action(self, module: str, host: str, **kwargs)-> dict:
        ret = {
            '_meta': {
                'hash': self._play_hash(),
                'module': module,
                'host': host,
            },
            '_module': {
                'become': True,
            },
        }

        _meta = kwargs.pop('_meta', {})
        if Validate.filled(_meta):
            ret['_meta'] = Data.combine(_meta, ret['_meta'], recursive = True)
        
        _module = kwargs.pop('_module', {})
        if Validate.filled(_module):
            ret['_module'] = Data.combine(_module, ret['_module'], recursive = True)
        
        kwargs = dict(kwargs)
        if module in ['aybarsm.utils.pve_sh', 'aybarsm.utils.pve_cm']:
            include_parsed_cmd = Validate.truthy(kwargs.pop('include_parsed_cmd', False))
            cmd_parts = ['pvesh' if module == 'aybarsm.utils.pve_sh' else 'pvecm']

            kwargs['method'] = str(kwargs['method']).lower()
            cmd_parts.append(kwargs['method'])
            
            if module == 'aybarsm.utils.pve_sh':
                kwargs['endpoint'] = self._get_pve_sh_endpoint(host, kwargs['endpoint'])
                cmd_parts.append(kwargs['endpoint'])
            
            new_args = []
            params = kwargs.pop('params', [])
            for param_ in params:
                new_args.append(str(param_).strip().strip('-').strip())
                
            if Validate.filled(kwargs.get('args'), type='str'):
                new_args.append(Str.start(str(kwargs['args']), '--'))
            elif Validate.filled(kwargs.get('args'), type='iterable'):
                for arg in kwargs.get('args', []):
                    new_args.append(Str.start(str(arg).strip(), '--'))
                
            kwargs['args'] = ' '.join(new_args)
            cmd_parts.append(kwargs['args'])
        
            if include_parsed_cmd:
                Data.set(ret, '_meta.parsed_cmd', ' '.join(cmd_parts))

        return Data.combine(ret, kwargs, recursive=True)
    
    def _is_play_deployment(self)-> bool:
        tags_deploy = Data.where(
            self._CONF['tags'],
            lambda entry: str(entry) == 'deploy' or str(entry).endswith('::deploy'),
            default = []
        )

        return Validate.filled(tags_deploy) and self._run_tag(*tags_deploy)
    
    @staticmethod
    def _get_play_run_tag_key(tag_: str)-> str:
        return re.sub(r'\:+', ':', tag_).replace(':', '.')

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op in ['role_data_init', 'host_data_init', 'role_data_consolidate', 'debug']:
            ret = {}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret
    
    @staticmethod
    def _to_pve_cm_cluster_action(
        method: str,
        name: str, 
        link_primary: str, 
        links: Iterable[str],
        link_priorities: Optional[Mapping] = None,
        node_id: Optional[int] = None,
        votes: Optional[int] = None,
    )-> dict:
        meta_ = {'links_done': []}
        args = []
        
        if method == 'add':
            args.append('use_ssh')
        
        links = list(links)
        links.insert(0, link_primary)
        
        if not link_priorities:
            link_priorities = {}
        
        if not node_id:
            node_id = 0
        
        if not votes:
            votes = 0

        for link_ in links:
            if link_ in meta_['links_done']:
                continue
            
            link_arg = f'link{str(len(meta_['links_done']))} address={link_}'
            if link_ in link_priorities:
                link_arg += f',priority={str(link_priorities.get(link_))}'
            
            args.append(link_arg)
            Data.append(meta_, 'links_done', link_, unique=True)
        
        if node_id > 0:
            args.append(f'nodeid {str(node_id)}')
        
        if votes > 0:
            args.append(f'votes {str(votes)}')

        params = []
        if method in ['create', 'add']:
            params = [name]
        
        return {
            'include_parsed_cmd': True,
            'params': params,
            '_meta': {
                'segment': 'pve::cluster::deploy',
                'purpose': f'cluster_{method}',
            },
            'method': method,
            'args': args,
        }