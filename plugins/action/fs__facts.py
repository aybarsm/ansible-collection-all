from __future__ import annotations
from ansible.errors import AnsibleActionFail
from ansible.plugins.action import ActionBase
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from pathlib import Path

def action_module_fs__facts_validation(data, inventory, stage = 0):
    schema = {
        'path_root': {'required': True, 'type': 'string', 'dir_exists': True},
        'common_name': {'required': False, 'type': 'string', 'default': 'common'},
        'filters': {'required': False, 'type': 'list', 'schema': {'type': 'string'}},
        'exempts': {'required': False, 'type': 'list', 'schema': {'type': 'string'}},
        'defaults': {
            'required': False, 
            'type': 'list', 
            'schema': {
                'type': 'dict',
                'allow_unknown': True,
                'schema': {
                    '_p': {'required': True, 'type': 'string'},
                    '_handler': {
                        'required': False,
                        'type': 'dict',
                        'allow_unknown': True,
                        'schema': {
                            '_module': {'required': True, 'type': 'string', 'allowed': ['service', 'systemd_service', 'command', 'shell', 'reboot', 'debug']},
                        }
                    },
                    '_test': {
                        'required': False,
                        'type': 'dict',
                        'allow_unknown': True,
                        'schema': {
                            '_module': {'required': True, 'type': 'string', 'allowed': ['command', 'shell']},
                        }
                    },
                    # '_role': {
                    #     'required': False, 
                    #     'type': 'dict', 
                    #     'schema': {
                    #         'handler': {
                    #             'required': False,
                    #             'type': 'dict',
                    #             'schema': {
                    #                 'module': {
                    #                     'required': True,
                    #                     'type': 'dict',
                    #                     'schema': {
                    #                         'name': {
                    #                             'required': True,
                    #                             'type': 'string',
                    #                         }
                    #                     }
                    #                 }
                    #             }
                    #         },
                    #         'test': {
                    #             'required': False,
                    #             'type': 'dict',
                    #             'schema': {
                    #                 'module': {
                    #                     'required': True,
                    #                     'type': 'dict',
                    #                     'schema': {
                    #                         'name': {
                    #                             'required': True,
                    #                             'type': 'string',
                    #                         }
                    #                     }
                    #                 }
                    #             }
                    #         }
                    #     }
                    # }
                }
            }
        },
        'files': {
            'required': True,
            'type': 'list',
            'schema': {
                'type': 'dict',
                'schema': {
                    'h': {
                        'required': True,
                        'anyof': [
                            {'type': 'string', 'allowed': inventory},
                            {'type': 'list', 'schema': {'type': 'string', 'allowed': inventory}},
                        ]
                    },
                    'p': {
                        'type': 'list',
                        'schema': {
                            'anyof': [
                                {'type': 'string'},
                                {'type': 'dict'},
                            ]
                        }
                    },
                }
            }
        }
    }

    v = Validator(schema)
    if v.validate(data) == True:
        return True
    else:
        return v.errors

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        super(ActionModule, self).run(tmp, task_vars)
        data = dict(self._task.args.copy())
        
        inventory = Data.get(task_vars, 'groups.all', [])
        is_valid = action_module_fs__facts_validation(data, inventory)
        if is_valid != True:
            raise AnsibleActionFail(is_valid)
        
        path_root = Data.get(data, 'path_root', '')
        common_dir = Helper.join_paths(path_root, Data.get(data, 'common_name', 'common'))
        play_batch = Data.get(task_vars, 'ansible_play_batch', [])
        files = []

        # for idx in range(0, len(data['files'])):
        #     hosts = Filter.to_iterable(data['files'][idx]['h'])
        #     hosts = list(set(hosts).intersection(play_batch))
        #     for src_base in data['files'][idx]['p']:
        #         if Validate.is_dict(src_base):
        #             for src_inner, dst_inner in src_base.items():
        #                 src = Helper.join_paths(common_dir, src_inner)
        #                 if not Validate.path_exists(src):
        #                     raise AnsibleActionFail(f"Source file [{src}] does not exist")
        #                 files.append({'src': src, 'dst': (Str.start(str(dst_inner).strip(), '/')), 'hosts': hosts})
        #         else:
        #             src = Helper.join_paths(common_dir, src_base)
        #             if not Validate.path_exists(src):
        #                 raise AnsibleActionFail(f"Source file [{src}] does not exist")
        #             files.append({'src': src, 'dst': (Str.start(str(src_base).strip(), '/')), 'hosts': hosts})
        
        # exempts = Data.get(data, 'exempts', [])
        
        # for host in play_batch:
        #     dir = Helper.join_paths(path_root, host)
        #     if not Validate.dir_exists(dir):
        #         continue
            
        #     for f in Path(dir).rglob("*"):
        #         files.append({'src': f.resolve(), 'dst': (Str.start(str(f.relative_to(dir)).strip(), '/')), 'hosts': [host]})

        # filters = Data.get(data, 'filters', [])
        # defaults = Data.get(data, 'defaults', [])

        # for idx in range(0, len(files)):
        #     src = files[idx]['src']
        #     dst = files[idx]['dst']
            
        #     is_dir = Validate.is_dir(src)
        #     dst = Str.start(str(dst).strip(), '/')
        #     is_template = str(dst).endswith('.j2') or str(src).endswith('.j2')
        #     dst = Str.before_last(dst, '.j2')
        #     filtered = Validate.filled(filters) and not Validate.str_is_regex(dst, filters, prepare = True)
        #     exempt = not filtered and Validate.filled(exempts) and not Validate.str_is_regex(dst, exempts, prepare = True)
            
        #     if filtered or exempt:
        #         del files[idx]
        #         continue

        return {'response': {'files': files}}
