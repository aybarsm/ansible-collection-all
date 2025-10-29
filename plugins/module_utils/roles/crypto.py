import re
from typing import Mapping, Optional
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Validator, Fluent
from ansible.plugins.action import ActionBase

class Crypto(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
        
    def get_result(self, module: Optional[ActionBase] = None):
        self._module = module

        if self.is_op('facts_x509'):
            self._facts_x509()

        return self._('ret', {})
    
    def _facts_x509(self)-> None:
        host = Data.get(self._module._task, 'delegate_to', '') #type: ignore
        
        cfg = Fluent()
        for var_name, var_value in self.vars(default = {}).items():
            var_name = str(var_name)
            cfg_key = Str.chop_start(var_name, 'crypto__')
            if not var_name.startswith('crypto__') or cfg_key.startswith('acme_'):
                continue

            cfg.set(cfg_key, Helper.copy(var_value))
        # delegated = Helper.first_filled(
        #     Data.get(self._module._task, 'delegate_to', ''),
        #     self.vars('inventory_hostname', ''),

        # )
        # data_path = self.host_vars(delegated, 'crypto__x509_path_data')
        self._set('ret', {
            'cfg': cfg.all(),
            # 'delegated': delegated,
            # 'running': Data.get(self._module._task, 'delegate_to', ''),
            # 'data_path': data_path,
        })
        return
        # data_path = self.args('data_path')
        # file_exts = self.args('file_extensions', {})
        # file_exts_regex = list(set(map(lambda file_ext: re.escape(file_ext), list(file_exts.values()))))

        # files = {
        #     'privatekey': [
        #         f'ca.root{file_exts['privatekey']}',
        #         f'ca.intermediate{file_exts['privatekey']}',
        #     ],
        #     'csr': [
        #         f'ca.root{file_exts['csr']}',
        #         f'ca.intermediate{file_exts['csr']}',
        #     ],
        #     'cert': [
        #         f'ca.root{file_exts['cert']}',
        #         f'ca.intermediate{file_exts['cert']}',
        #     ],
        #     'chain': [
        #         f'ca.root{file_exts['chain']}',
        #         f'ca.intermediate{file_exts['chain']}',
        #     ],
        # }

        # for type_ in ['server', 'client']:
        #     for item in self.args(f'{type_}s'):
        #         files['privatekey'].append(f'{type_}.{item}{file_exts['privatekey']}')
        #         files['csr'].append(f'{type_}.{item}{file_exts['csr']}')
        #         files['cert'].append(f'{type_}.{item}{file_exts['cert']}')
        #         files['chain'].append(f'{type_}.{item}{file_exts['chain']}')

        # self._set('ret._meta.files.required', Helper.copy(files))

        # module_args = {
        #     'paths': data_path,
        #     'follow': True,
        #     'file_type': 'file',
        #     'patterns': f'.*({'|'.join(file_exts_regex)})',
        #     'use_regex': True,
        # }
    
        # files_find = self._module._execute_module( #type: ignore
        #     module_name = 'ansible.builtin.find',
        #     module_args = module_args,
        #     task_vars = self.vars()
        # )

        # files_found = list(map(lambda item: Helper.basename(item['path']), files_find.get('files', [])))

        # for type_, files_ in files.items():
        #     for file_ in files_:
        #         if file_ in files[type_]:
        #             continue

        #         if 

        # return {
        #     'files': files,
        #     'files_found': files_found,
        #     # 'data_path': data_path,
        #     # 'file_exts': file_exts,
        #     # 'module_args': module_args,
        # }

        

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        
        if op == 'facts_x509':
            ret = {
                'data_path': {
                    'required': True,
                    'empty': False,
                    'type': 'string'
                },
                'csrs': {
                    'required': False,
                    'type': 'list', 
                    'schema': {
                        'required': False,
                        'empty': False,
                        'type': 'dict',
                        'allow_unknown': True,
                        'schema': {
                            '_meta': {
                                'required': True,
                                'empty': False,
                                'type': 'dict',
                                'allow_unknown': True,
                                'schema': {
                                    'type': {
                                        'required': True,
                                        'empty': False,
                                        'type': 'string',
                                        'allowed': ['ca_root', 'ca_intermediate', 'server', 'client'],
                                    },
                                },
                            },
                        },
                    },
                },
                'privatekeys': {
                    'required': False,
                    'type': 'list', 
                    'schema': {
                        'required': False,
                        'empty': False,
                        'type': 'dict',
                        'allow_unknown': True,
                        'schema': {
                            '_meta': {
                                'required': True,
                                'empty': False,
                                'type': 'dict',
                                'allow_unknown': True,
                                'schema': {
                                    'type': {
                                        'required': True,
                                        'empty': False,
                                        'type': 'string',
                                        'allowed': ['ca_root', 'ca_intermediate', 'server', 'client'],
                                    },
                                },
                            },
                        },
                    },
                },
                # 'domains': {
                #     'required': False,
                #     'type': 'list', 
                #     'schema': {
                #         'required': False,
                #         'type': 'string'
                #     },
                # },
                # 'servers': {
                #     'required': False,
                #     'type': 'list', 
                #     'schema': {
                #         'required': False,
                #         'type': 'string'
                #     },
                # },
                # 'clients': {
                #     'required': False,
                #     'type': 'list', 
                #     'schema': {
                #         'required': False,
                #         'type': 'string'
                #     },
                # },
                # 'defaults': {
                #     'required': True,
                #     'empty': False, 
                #     'type': 'dict', 
                #     'schema': {
                #         'csr': {
                #             'required': True,
                #             'empty': False, 
                #             'type': 'dict',
                #             'allow_unknown': True,
                #         },
                #         'privatekey': {
                #             'required': True,
                #             'empty': False, 
                #             'type': 'dict',
                #             'allow_unknown': True,
                #         },
                #     },
                # },
                'file_extensions': {
                    'required': True,
                    'empty': False, 
                    'type': 'dict', 
                    'schema': {
                        'csr': {
                            'required': True,
                            'empty': False, 
                            'type': 'string'
                        },
                        'privatekey': {
                            'required': True,
                            'empty': False, 
                            'type': 'string'
                        },
                        'cert': {
                            'required': True,
                            'empty': False, 
                            'type': 'string'
                        },
                        'chain': {
                            'required': True,
                            'empty': False, 
                            'type': 'string'
                        },
                    },
                },
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret