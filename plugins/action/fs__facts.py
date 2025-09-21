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

def fs__facts_validator_schema(inventory):
    return {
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
                }
            }
        },
        'common': {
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
        },
        'vars': {
            'required': False,
            'type': 'dict',
            'default': {},
            'schema': {
                'filter': {'required': False, 'type': 'string', 'default': 'fs__filter'},
                'exempt': {'required': False, 'type': 'string', 'default': 'fs__exempt'},
                'defaults': {'required': False, 'type': 'string', 'default': 'fs__defaults'},
                'file': {'required': False, 'type': 'string', 'default': 'fs__file'},
                'copy': {'required': False, 'type': 'string', 'default': 'fs__copy'},
                'template': {'required': False, 'type': 'string', 'default': 'fs__template'},
                'mount': {'required': False, 'type': 'string', 'default': 'fs__mount'},
                'capabilities': {'required': False, 'type': 'string', 'default': 'fs__capabilities'},
            }
        },
    }

def to_file_entry(src, dst, dir, hosts, type, mod = None):
    src = str(src)
    dst = (Str.start(str(dst).strip(), '/'))
    hosts = Filter.to_iterable(hosts)
    is_template = not dir and (str(dst).endswith('.j2') or str(src).endswith('.j2'))
    dst = Str.before_last(dst, '.j2') if is_template else dst
    if not mod:
        if is_template:
            mod = 'template'
        elif not dir:
            mod = 'copy'
        elif dir:
            mod = 'file'
        else:
            raise AnsibleActionFail('Mod could not be resolved')
    
    meta = {
        'mod': mod,
        'type': type,
        'dir': dir, 
        'hosts': hosts,
    }

    return {'src': src, 'dst': dst, '_meta': meta}

class ActionModule(ActionBase):
    def run(self, tmp=None, task_vars={}):
        super(ActionModule, self).run(tmp, task_vars)
        
        inventory = Data.get(task_vars, 'groups.all', [])
        schema = fs__facts_validator_schema(inventory)        
        data = self._task.args.copy()

        v = Validator(schema)
        if not v.validate(data) == True:
            raise AnsibleActionFail(v.errors) # type: ignore
        
        data = v.normalized(data) # type: dict # type: ignore
        v = None

        path_root = Data.get(data, 'path_root', '')
        common_name = Data.get(data, 'common_name', 'common')
        common_dir = Helper.join_paths(path_root, common_name)
        play_batch = Data.get(task_vars, 'ansible_play_batch', [])
        files = []

        for common in data['common']:
            hosts = list(set(Filter.to_iterable(common['h'])).intersection(play_batch))
            if Validate.blank(hosts):
                continue
            for src_base in common['p']:
                if Validate.is_dict(src_base):
                    for src_inner, dst_inner in src_base.items():
                        src = Helper.join_paths(common_dir, src_inner)
                        if not Validate.path_exists(src):
                            raise AnsibleActionFail(f"Source file [{src}] does not exist")
                        is_dir = Validate.is_dir(src)
                        files.append(to_file_entry(src, dst_inner, is_dir, hosts))
                        if is_dir:
                            for f in Path(src).rglob("*"):
                                files.append(to_file_entry(f.resolve(), Helper.join_paths(dst_inner, f.relative_to(src)), f.is_dir(), hosts))
                else:
                    src = Helper.join_paths(common_dir, src_base)
                    if not Validate.path_exists(src):
                        raise AnsibleActionFail(f"Source file [{src}] does not exist")
                    is_dir = Validate.is_dir(src)
                    files.append(to_file_entry(src, src_base, is_dir, hosts))
                    if is_dir:
                        for f in Path(src).rglob("*"):
                            files.append(to_file_entry(f.resolve(), f.relative_to(src), f.is_dir(), hosts))
        
        for host in play_batch:
            dir = Helper.join_paths(path_root, host)
            if not Validate.dir_exists(dir):
                continue
            
            for f in Path(dir).rglob("*"):
                files.append({'src': str(f.resolve()), 'dst': (Str.start(str(f.relative_to(dir)).strip(), '/')), 'dir': f.is_dir(), 'hosts': [host]})
            


        # exempts = Data.get(data, 'exempts', [])
        # filters = Data.get(data, 'filters', [])
        # defaults = Data.get(data, 'defaults', [])
        
        # for file in files:
        #     is_template = not file.dir and (str(file.dst).endswith('.j2') or str(file.src).endswith('.j2'))
        #     dst = Str.before_last(file.dst, '.j2') if is_template else file.dst
            
        #     filtered = Validate.filled(filters) and not Validate.str_is_regex(dst, filters, prepare = True)
        #     exempt = not filtered and Validate.filled(exempts) and Validate.str_is_regex(dst, exempts, prepare = True)
            
        #     if filtered or exempt:
        #         continue

        # fs__file = task_vars.get('hostvars', {}).get('localhost', {}).get('fs__file', [])
        return {'response': {'files': files}}
