import re, json
from typing import Any, Mapping, Optional
from ansible.errors import AnsibleActionFail
from pydash import is_json
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Proxmox(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        
    def get_result(self, module: Optional[ActionBase] = None):
        self._module = module

        if self.is_op('init'):
            return {
                'data': {
                    'play_meta': Helper.play_meta(self.vars(), make_cache=True),
                },
            }
        elif self.is_op('facts_host'):
            return self.facts_host()
        else:
            return {}
    
    def facts_common(self):
        self._resolve_host_pve_meta()

        return {}
    
    def facts_host(self):
        self._resolve_host_pve_meta()

        return {
            'host': self.args('host'),
            'node': self.args('node', {}),
            'meta': self._('meta', {}),
        }
        
    def _resolve_host_pve_meta(self):
        self._set('stubs.node', self.args('node.hostname', {}))
        # self._resolve_pve_proxy_endpoint()
        self._resolve_pve_version()
    
    def _resolve_pve_version(self):
        self._set('meta.pve.version', self.pveSh('get', 'version'))

    def _resolve_pve_proxy_endpoint(self):
        cmd = self._module._low_level_execute_command('ss -tlnp | grep pveproxy') #type: ignore
        
        if cmd['rc'] != 0:
            cmd = self._module._low_level_execute_command('netstat -tlnp | grep pveproxy') #type: ignore
        
        if cmd['rc'] != 0:
            raise RuntimeError('Could not resolve pve proxy endpoint: Commands have failed.')
        
        ret = re.sub(r'\s+', ' ', str(cmd['stdout']).strip())
        if Validate.blank(ret):
            raise RuntimeError('Could not resolve pve proxy endpoint: Blank stdout.')
        
        segments = ret.split(' ')
        if len(segments) < 4:
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid stdout segments.')
        
        ret = str(segments[3]).strip()
        if Validate.blank(ret):
            raise RuntimeError('Could not resolve pve proxy endpoint: Blank segment.')
        
        if Validate.str_startswith(ret, '*', ':'):
            ret = '127.0.0.1:' + ret.strip('*').strip(':').strip()
        
        self._set('meta.pve.proxy.raw', ret)
        
        ip = Str.before_last(ret, ':')
        if not Validate.is_ip(ip):
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid IP.')
        
        self._set('meta.pve.proxy.ip', str(ip))
        
        port = Str.after_last(ret, ':')
        if not Validate.str_is_numeric(port) or int(port) < 1 or int(port) > 65535:
            raise RuntimeError('Could not resolve pve proxy endpoint: Invalid Port.')
        
        self._set('meta.pve.proxy.port', int(port))
        self._set('meta.pve.proxy.ep', str(ip) + ':' + str(port))
    
    def pveSh(self, method: str, endpoint: str, data: Mapping = {}):
        method = method.lower()
        query = self._get_validated_pvesh_query(method, endpoint, self._('stubs', {}))
        data = dict(data)

        cmd = [
            'pvesh',
            query['method'],
            query['endpoint'],
            '--output-format=json'
        ]

        cmd = ' '.join(cmd)

        ret = self._module._low_level_execute_command(cmd) #type: ignore
        
        if ret.get('rc', 1) != 0:
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: {ret.get('stderr', '')}')
        
        ret = str(ret['stdout']).strip()
        if not Validate.is_json_string(ret):
            raise RuntimeError(f'Failed to execute pvesh command [{cmd}]. Error: Invalid json string: {ret}')
        
        return json.loads(ret)
    
    @staticmethod
    def _get_validated_pvesh_query(method: str, endpoint: str, replacements: Mapping)-> dict:
        method = method.strip()
        endpoint = re.sub('}+', '}', re.sub(r'{+', '{', endpoint))
        replacements = dict(replacements)
        
        schema = {
            'method': {
                'required': True,
                'empty': False,
                'type': 'string', 
                'allowed': ['create', 'delete', 'get', 'ls', 'set', 'usage']
            },
            'endpoint': {'required': True, 'empty': False, 'type': 'string'},
            'replacements': {'required': False, 'type': 'dict', 'allow_unknown': True},
        }

        required = list(set(re.findall(r'{([a-zA-Z0-9_-]+)}', endpoint)))
        for req in required:
            if schema['replacements']['required'] == False:
                schema['replacements']['required'] = True
            
            Data.set(schema, f'replacements.schema.{req}', {'required': True, 'empty': False, 'type': 'string'})
        
        ret = {
            'method': method,
            'endpoint': endpoint,
            'replacements': replacements,
        }

        v = Validator(schema) # type: ignore
        if v.validate(ret) != True: # type: ignore
            raise ValueError(v.error_message()) # type: ignore
        
        ret = v.normalized(ret) # type: ignore
        ret['endpoint'] = '/' + Helper.replace_stubs(ret['endpoint'], replacements)

        return ret

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'init':
            inventory = Data.get(vars, 'groups.all')
            groups = list(Data.get(vars, 'groups', {}).keys())

            ret_base = {
                'groups': {
                    'required': False,
                    'type': 'list',
                    'schema': {
                        'type': 'string',
                        'allowed': groups,
                    },
                },
                'hosts': {
                    'required': False,
                    'type': 'list',
                    'schema': {
                        'type': 'string',
                        'allowed': inventory,
                    },
                },
            }
            # ret = {}
            # inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

            ret = {
                'url': {
                    'repo': {
                        'required': True,
                        'empty': False,
                        'allow_unknown': False,
                        'type': 'dict',
                        'schema': {
                            'enterprise': {
                                'required': True,
                                'empty': False,
                                'type': 'string',
                            },
                            'no_subscription': {
                                'required': True,
                                'empty': False,
                                'type': 'string',
                            },
                            'key': {
                                'required': True,
                                'empty': False,
                                'type': 'string',
                            },
                        },
                    },
                    'path': {
                        'required': True,
                        'empty': False,
                        'allow_unknown': False,
                        'type': 'dict',
                        'schema': {
                            'repo_key': {
                                'required': True,
                                'empty': False,
                                'type': 'string',
                            },
                        },
                    },
                },
                'pve': {
                    'required': False, 
                    'type': 'dict', 
                    'allow_unknown': True, 
                    'schema': {
                        'repo_type': {
                            'required': True,
                            'empty': False,
                            'type': 'string',
                            'allowed': ['enterprise', 'no_subscription']
                        },
                        'clusters': {
                            'required': False,
                            'type': 'list', 
                            'schema': {
                                'type': 'dict', 
                                'allow_unknown': True,
                                'schema': {
                                    'name': {
                                        'required': True, 
                                        'type': 'string'
                                    },
                                    'members': {
                                        'required': True,
                                        'type': 'dict',
                                        'keysrules': {
                                            'type': 'string', 
                                            'allowed': inventory,
                                        },
                                        'schema': {
                                            'hostname': {
                                                'required': True, 
                                                'type': 'string', 
                                                'empty': False
                                            },
                                            'domain': {
                                                'required': False, 
                                                'type': 'string', 
                                                'empty': True
                                            },
                                        },
                                    },
                                    'init': {
                                        'required': True, 
                                        'type': 'string'
                                    },
                                },
                            },
                        },
                    },
                },
            }
        # elif op == 'facts_common':
        #     inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

        #     ret = {
        #         'nodes': {
        #             'required': True,
        #             'type': 'dict',
        #             'keysrules': {
        #                 'type': 'string', 
        #                 'allowed': inventory,
        #             },
        #             'schema': {
        #                 'hostname': {
        #                     'required': True, 
        #                     'type': 'string', 
        #                     'empty': False
        #                 },
        #                 'domain': {
        #                     'required': False, 
        #                     'type': 'string', 
        #                     'empty': True
        #                 },
        #                 'roles': {
        #                     'type': 'list', 
        #                     'schema': {
        #                         'type': 'string', 
        #                         'allowed': ['pve', 'pmg', 'pbs']
        #                     },
        #                 },
        #             },
        #         },
        #         # 'pve': {
        #         #     'required': False, 
        #         #     'type': 'dict', 
        #         #     'allow_unknown': True, 
        #         #     'schema': {
        #         #         'clusters': {
        #         #             'required': False,
        #         #             'type': 'list', 
        #         #             'schema': {
        #         #                 'type': 'dict', 
        #         #                 'allow_unknown': True,
        #         #                 'schema': {
        #         #                     'name': {
        #         #                         'required': True, 
        #         #                         'type': 'string'
        #         #                     },
        #         #                     'members': {
        #         #                         'required': True,
        #         #                         'type': 'dict',
        #         #                         'keysrules': {
        #         #                             'type': 'string', 
        #         #                             'allowed': inventory,
        #         #                         },
        #         #                         'schema': {
        #         #                             'hostname': {
        #         #                                 'required': True, 
        #         #                                 'type': 'string', 
        #         #                                 'empty': False
        #         #                             },
        #         #                             'domain': {
        #         #                                 'required': False, 
        #         #                                 'type': 'string', 
        #         #                                 'empty': True
        #         #                             },
        #         #                         },
        #         #                     },
        #         #                     'init': {
        #         #                         'required': True, 
        #         #                         'type': 'string'
        #         #                     },
        #         #                 },
        #         #             },
        #         #         },
        #         #     },
        #         # },
        #     }
        elif op == 'facts_host':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

            ret = {
                'host': {
                    'required': True, 
                    'type': 'string', 
                    'allowed': inventory
                },
                'node': {
                    'required': True, 
                    'type': 'dict', 
                    'allow_unknown': True,
                    'empty': False, 
                    'schema': {
                        'hostname': {
                            'required': True, 
                            'type': 'string', 
                            'empty': False
                        },
                        'domain': {
                            'required': False, 
                            'type': 'string', 
                            'empty': True
                        },
                        'roles': {
                            'type': 'list', 
                            'schema': {
                                'type': 'string', 
                                'allowed': ['pve', 'pmg', 'pbs']
                            },
                        },
                    }
                }
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret