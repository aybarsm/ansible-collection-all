import typing as t
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.constants import CONF
from ansible_collections.aybarsm.utils.plugins.module_utils.helpers import Convert, Data, Str, Validate, Utils

class Proxmox(RoleManager):
    def _calback_pre_op(self) -> None:
        self.meta.set('role.conf', dict(CONF))

    def _get_operation_validation_schema(self, args: t.Mapping[str, t.Any], vars: t.Mapping[str, t.Any]) -> dict:
        op = args.get('op', '')
        if op in ['role_data_init', 'host_data_init', 'role_data_consolidate', 'debug']:
            ret = {}
        elif op == 'query_host_actions':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])
            ret = {
                'config': {
                    'type': 'dict',
                    'required': True,
                    'empty': False,
                    'allow_unknown': True,
                    'schema': {
                        'hash': {
                            'type': 'md5',
                            'required': True,
                            'empty': False,
                        },
                        'host': {
                            'type': 'string',
                            'required': True,
                            'empty': False,
                            'allowed': inventory,
                        },
                    }
                }
            }
        else:
            raise ValueError(f'Unknown operation: {op}')
        
        return ret

    def is_node(self, key: str, host: str = '') -> bool:
        if Validate.blank(host):
            host = self.host()
        
        key = Convert.to_data_key('is', key)
        if self.is_op('host_data_init'):
            return self.ret.get(key) == True
        else:
            return self.host_vars(host, key) == True
    
    def _is_play_kind(self, kind: str) -> bool:
        key = Convert.to_data_key('role', 'conf', 'tags', kind)
        return self.tag_eligible(self.meta.get(key, []))
    
    @staticmethod
    def make(args: t.Mapping[str, t.Any], vars: t.Mapping[str, t.Any], module):
        if args.get('op') == 'host_data_init':
            from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.host_data_init import HostDataInit
            return HostDataInit(args, vars, module)
        elif args.get('op') == 'role_data_init':
            from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_init import RoleDataInit
            return RoleDataInit(args, vars, module)
        elif args.get('op') == 'role_data_consolidate':
            from ansible_collections.aybarsm.all.plugins.module_utils._proxmox.role_data_consolidate import RoleDataConsolidate
            return RoleDataConsolidate(args, vars, module)
        else:
            return Proxmox(args, vars, module)