### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, re, netaddr, 
    to_text, raise_if, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Proxmox(Manager):
    def facts_host(self):
        self.ret.reset({
            'cfg': self._resolve_role_cfg(),
        })

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
        return {}
    
    # def _calback_pre_op(self) -> None:
    #     self.meta.set('role.conf', dict(CONF))

    # def _get_operation_validation_schema(self, args: t.Mapping[str, t.Any], vars: t.Mapping[str, t.Any]) -> dict:
    #     op = args.get('op', '')
    #     if op in ['role_data_init', 'host_data_init', 'role_data_consolidate', 'debug']:
    #         ret = {}
    #     elif op == 'query_host_actions':
    #         inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])
    #         ret = {
    #             'config': {
    #                 'type': 'dict',
    #                 'required': True,
    #                 'empty': False,
    #                 'allow_unknown': True,
    #                 'schema': {
    #                     'hash': {
    #                         'type': 'md5',
    #                         'required': True,
    #                         'empty': False,
    #                     },
    #                     'host': {
    #                         'type': 'string',
    #                         'required': True,
    #                         'empty': False,
    #                         'allowed': inventory,
    #                     },
    #                 }
    #             }
    #         }
    #     else:
    #         raise ValueError(f'Unknown operation: {op}')
        
    #     return ret

    # def is_node(self, key: str, host: str = '') -> bool:
    #     if Validate.blank(host):
    #         host = self.host()
        
    #     key = Convert.to_data_key('is', key)
    #     if self.is_op('host_data_init'):
    #         return self.ret.get(key) == True
    #     else:
    #         return self.host_vars(host, key) == True
    
    # def _is_play_kind(self, kind: str) -> bool:
    #     key = Convert.to_data_key('role', 'conf', 'tags', kind)
    #     return self.tag_eligible(self.meta.get(key, []))
    
    # def _pve_sh(self, method: str, endpoint: str, options: str = '', **kwargs) -> CommandModel:
    #     is_as_command = kwargs.pop('as_command', False) == True

    #     method = method.strip().lower()
    #     if method not in ['create', 'delete', 'get', 'ls', 'set', 'usage']:
    #         raise ValueError(f'Invalid pvesh method [{method}]')
        
    #     endpoint = '/' + str(endpoint).strip().strip('/')

    #     cmd = f'pvesh {method} {endpoint} --output-format=json'
    #     if Validate.filled(options):
    #        cmd += f' {options.strip()}'
        
    #     if is_as_command:
    #         return CommandModel(command=cmd)
        
    #     return self._exec_cmd(cmd)

    # def _pve_cm(self, method: str, options: str = '', **kwargs) -> CommandModel:
    #     is_as_command = kwargs.pop('as_command', False) == True

    #     method = method.strip().lower()
    #     if method not in ['qdevice', 'addnode', 'apiver', 'create', 'delnode', 'add', 'expected', 'keygen', 'mtunnel', 'nodes', 'status', 'updatecerts']:
    #         raise ValueError(f'Invalid pvecm method [{method}]')

    #     no_exception = Validate.truthy(kwargs.pop('no_exception', False))

    #     cmd = f'pvecm {method}'
    #     if Validate.filled(options):
    #        cmd += f' {options.strip()}'
        
    #     if is_as_command:
    #         return CommandModel(command=cmd)

    #     ret = self._exec_cmd(cmd)
        
    #     if ret.failed and not no_exception:
    #         msg = [f'Failed to execute pvesh command [{cmd}].']
            
    #         if ret.has_error:
    #             msg.append(f'Error: {ret.err}')
    #         elif ret.has_output:
    #             msg.append(f'Output: {ret.out}')
            
    #         raise RuntimeError(' '.join(msg))
        
    #     return ret
    
    # @staticmethod
    # def make(args: t.Mapping[str, t.Any], vars: t.Mapping[str, t.Any], module):
    #     if args.get('op') == 'host_data_init':
    #         from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_init import HostDataInit
    #         return HostDataInit(args, vars, module)
    #     elif args.get('op') == 'role_data_init':
    #         from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_init import RoleDataInit
    #         return RoleDataInit(args, vars, module)
    #     elif args.get('op') == 'role_data_consolidate':
    #         from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_consolidate import RoleDataConsolidate
    #         return RoleDataConsolidate(args, vars, module)
    #     else:
    #         return Proxmox(args, vars, module)
    