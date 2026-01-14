### BEGIN: Imports
from ansible_collections.aybarsm.utils.plugins.module_utils import (
    t, re, netaddr, 
    to_text, raise_if, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils.abstracts.manager import Manager
from ansible_collections.aybarsm.utils.plugins.module_utils.support.fluent import Fluent
from ansible_collections.aybarsm.utils.plugins.module_utils.support.net import IP
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Fs(Manager):
    def facts_host(self):
        self.ret.reset({
            'cfg': self._resolve_role_cfg(),
        })

    def _get_operation_validation_schema(self, args, vars, module) -> dict:
        return {}

    # def actions(self)-> None:
    #     self.meta.set('req_dirs', {})
    #     self.meta.set('actions', [])
    #     self._resolve_common_actions()
    #     self._resolve_static_actions()
    #     self._resolve_shared_actions('copy')
    #     self._resolve_shared_actions('template')
    #     self._resolve_shared_actions('file')
    #     self._resolve_shared_actions('mount')
    #     self._resolve_shared_actions('capabilities')
    #     self._resolve_required_directory_actions()
        
    #     self.ret.reset({'actions': self.meta.get('actions', [])})

    # def post_test(self):                
    #     entry = self.args('entry')
    #     deploy = self.args('deploy')
    #     test = self.args('test')
        
    #     ret = {
    #         'handlers': self.host_arg_vars('exec_post_test', append=['response', 'handlers'], default=[])
    #     }

    #     if Data.get(deploy, 'changed') != True:
    #         return ret
        
    #     if Data.get(entry, '_meta.has_handler'):
    #         Data.append(ret, 'handlers', Data.get(entry, '_meta.handler', {}))
        
    #     backup_file = Data.get(deploy, 'backup_file')
    #     if Data.get(test, 'skipped') != True and Data.get(test, 'rc') != 0:
    #         dest = Data.get(deploy, 'dest')
    #         if Validate.filled(backup_file):
    #             ret['restore'] = {
    #                 'src': backup_file,
    #                 'dest': dest
    #             }
    #         else:
    #             ret['delete'] = {
    #                 'path': dest,
    #             }
    #     elif Validate.filled(backup_file) and Data.get(entry, 'backup', False) != True:
    #         ret['delete'] = {
    #             'path': backup_file,
    #         }
        
    #     self._set('ret', ret)

    # def handlers(self):
    #     self._set('ret', self._resolve_handlers())

    # def _resolve_handlers(self):
    #     ret = {}
    #     register_names = Data.difference(list(self.args('vars').keys()), ['exec_post_test'])
        
    #     for host in self.play_batch():
    #         ret[host] = self.host_arg_vars('exec_post_test', append=['response', 'handlers'], default=[], host=host)
    #         for register_name in register_names:
    #                 results = Data.only_with(self.host_arg_vars(register_name, append=['results'], default=[], host=host), 'changed', 'failed', 'item')
    #                 if Validate.blank(results):
    #                     continue
                    
    #                 results = Data.iterate(results, lambda result: self._is_result_handler_eligible(result))

    #                 if Validate.blank(results):
    #                     continue

    #                 results = Data.iterate(results, lambda result: result['item']['_meta']['handler'], mode = 'map')
    #                 ret[host].extend(results)
        
    #     return self._resolve_duplicate_handlers(ret)
    
    # def _resolve_duplicate_handlers(self, handlers_all: Mapping):
    #     ret = []

    #     for host, handlers in handlers_all.items():
    #         host_handlers = {}
    #         handler_reboot = {}
    #         for handler in handlers:
    #             if Data.get(handler, '_module.name') == 'reboot':
    #                 handler_reboot = Data.combine(handler_reboot, handler, {'_meta': {'host': host}}, recursive = True)
    #                 continue
                
    #             handler_hash = self._handler_hash(handler)
    #             host_handlers[handler_hash] = Data.combine(Data.get(host_handlers, handler_hash, {}), handler, {'_meta': {'host': host}}, recursive = True)
            
    #         if Validate.filled(host_handlers):
    #             ret.extend(list(host_handlers.values()))

    #         if Validate.filled(handler_reboot):
    #             ret.append(handler_reboot.copy())
        
    #     return ret

    # def _resolve_auto_action_item(self, hosts, src: str, dest: str)-> None:
    #     dest = Str.start(str(dest).strip(), '/')

    #     for host in Helper.to_iterable(hosts):
    #         if not Validate.is_dir(src):
    #             mod = 'template' if src.endswith('.j2') else 'copy'
    #             if self.is_dest_eligible(host, dest):
    #                 self._fs_action('auto', mod, host, {'src': src, 'dest': dest})
    #             continue
            
    #         contents_dir = Helper.fs_glob(src, recursive=True)
    #         for path in contents_dir:
    #             content_dest = Str.start(Helper.join_paths(dest, path.relative_to(src)), '/')
    #             if not self.is_dest_eligible(host, content_dest):
    #                 continue

    #             if path.is_dir():
    #                 files_dir = Helper.fs_glob(src, recursive=False, dirs=False)
    #                 if Validate.blank(files_dir):
    #                     self._require_dir(content_dest, host)
                    
    #                 continue
                
    #             content_src = str(path.resolve())
    #             mod = 'template' if content_src.endswith('.j2') else 'copy'
    #             self._fs_action('auto', mod, hosts, {'src': content_src, 'dest': content_dest})

    # def _resolve_common_actions(self):
    #     for common in self.common():
    #         hosts = Helper.to_iterable(common['h']) if Validate.filled(common.get('h', [])) else []
            
    #         if Validate.filled(common.get('g', [])):
    #             for group in Helper.to_iterable(common['g']):
    #                 hosts.extend(Helper.to_iterable(self.vars(f'groups.{group}', [])))

    #         hosts = list(set(hosts).intersection(self.play_batch()))

    #         if Validate.blank(hosts):
    #             continue
    #         for src_base in common['p']:
    #             src_base = {src_base: src_base} if Validate.is_string(src_base) else src_base
    #             for src, dest in src_base.items():
    #                 src = str(Helper.join_paths(self.common_dir(), src))
    #                 if not Validate.path_exists(src):
    #                     raise AnsibleActionFail(f"Source path [{src}] does not exist")
                    
    #                 self._resolve_auto_action_item(hosts, src, dest)
    
    # def _resolve_static_actions(self):
    #     for host in self.play_batch():
    #         src = Helper.join_paths(self.path_root(), host)
            
    #         if not Validate.dir_exists(src):
    #             continue
            
    #         self._resolve_auto_action_item(host, src, '/')

    # def _resolve_shared_actions(self, mod):
    #     if not self.mod_eligible(mod):
    #         return
        
    #     for host in self.play_batch():
    #         for item in self.host_role_vars(host, mod, []): # type: ignore
    #             self._fs_action('manual', mod, host, item)
    
    # def _require_dir(self, path, hosts):
    #     for host in Helper.to_iterable(hosts):
    #         self._meta_append(f'req_dirs.{host}', path)
    
    # def _fs_action(self, discovery, mod, hosts, item):
    #     if mod not in ['copy', 'template', 'file', 'mount', 'capabilities']:
    #         raise ValueError(f'Invalid [{mod}] mod')

    #     if not self.mod_eligible(mod):
    #         return

    #     v = Validator(self._get_validation_schema_entry(mod, item), allow_unknown=True) # type: ignore
    #     if v.validate(item) != True: # type: ignore
    #         raise AnsibleActionFail(v.errors) # type: ignore
        
    #     is_req = mod == 'file' and discovery == 'req'
    #     src = Data.get(item, 'src', '')
    #     dest = Data.get(item, 'dest', '')

    #     if mod in ['copy', 'template']:
    #         src = str(src)
    #         dest = (Str.start(str(dest).strip(), '/'))
    #         if mod == 'template':
    #             dest = Str.before_last(dest, '.j2')
    #     else:
    #         dest = Data.get(item, 'path', '')

    #     for host in Helper.to_iterable(hosts):
    #         if not is_req and not self.is_dest_in_filters(host, dest):
    #             continue

    #         if not is_req and self.is_dest_exempt(host, dest):
    #             if Validate.filled(src) and Validate.file_exists(src):
    #                 filtered = self._get_externalisable('filter', host)
    #                 exempt = self._get_externalisable('exempt', host)
    #                 dir_dest = Helper.dirname(dest)
    #                 dir_filtered = Validate.filled(filtered) and not Validate.str_is_regex(dir_dest, filtered, prepare = True)
    #                 dir_exempt = Validate.filled(exempt) and Validate.str_is_regex(dir_dest, exempt, prepare = True)
    #                 if dir_filtered == False and dir_exempt == False:
    #                     self._require_dir(dir_dest, host)
    #             continue
                        
    #         defaults = self._get_externalisable('defaults', host)
    #         if Validate.filled(defaults):
    #             entry_defaults = Data.combine_match(dest, defaults, '_p', recursive=True)
    #         else:
    #             entry_defaults = {}

    #         entry = entry_defaults.copy()

    #         if discovery == 'manual':
    #             entry = Data.combine(item, entry, recursive = True)
            
    #         if mod == 'template':
    #             entry['dest'] = dest
    #             entry['src'] = src
    #         elif mod == 'copy':
    #             entry['dest'] = dest
    #             if not Data.has(entry, 'content'):
    #                 entry['src'] = src
    #         else:
    #             entry['path'] = dest

    #         entry['_meta'] = {
    #             'mod': mod,
    #             'discovery': discovery,
    #             'host': host
    #         }

    #         entry['_meta'] = Data.combine(Data.get(entry_defaults, '_meta', {}), entry['_meta'], recursive=True)
            
    #         if is_req:
    #             entry['state'] = 'directory'
    #             entry['recurse'] = True
            
    #         self._meta_append('actions', entry)
    #         Data.set(entry, '_meta.has_test', Validate.filled(Data.get(entry, '_meta.test._module.name')))
    #         Data.set(entry, '_meta.has_handler', Validate.filled(Data.get(entry, '_meta.handler._module.name')))

    #         if mod in ['copy', 'template', 'mount']:
    #             req_dir = dest if mod == 'mount' else Helper.dirname(dest)
    #             req_dir = str(req_dir).rstrip('/')
    #             self._require_dir(req_dir, host)
    
    # def _resolve_required_directory_actions(self):
    #     for host, paths in self.meta('req_dirs', {}).items():
    #         paths = Helper.top_level_dirs(list(set(paths)))
    #         if Validate.blank(paths):
    #             continue
    #         for path in paths:
    #             if path in self.conf('roles.fs.req_dirs.skip', []):
    #                 continue
    #             self._fs_action('req', 'file', host, {'path': path})
    
    # @staticmethod
    # def _is_filtered(data, filters, **kwargs):
    #     return Validate.filled(filters) and not Validate.str_is_regex(data, filters, **kwargs)

    # @staticmethod
    # def _is_result_handler_eligible(result):
    #     return Data.get(result, 'failed') == False and Data.get(result, 'changed') == True and Validate.filled(Data.get(result, 'item._meta.handler._module.name'))

    # @staticmethod
    # def _handler_hash(handler):
    #     module = Data.get(handler, '_module.name')
    #     parts = [module]
        
    #     if module in ['service', 'systemd_service']:
    #         parts.append(Data.get(handler, 'name', ''))
    #     elif module == 'shell':
    #         parts.append(';'.join(Helper.to_iterable(Data.get(handler, 'cmd', ''))))
    #     elif module == 'shell':
    #         parts.append(';'.join(Helper.to_iterable(Data.get(handler, 'cmd', Data.get(handler, 'argv', '')))))
    #     else:
    #         parts.extend([Helper.uuid(), Helper.ts(mod='long_safe')])
                
    #     return Str.to_md5('|'.join(parts))

    # def path_root(self):
    #     return self.args('path_root')
    
    # def common_name(self):
    #     return self.args('common_name')
    
    # def common_dir(self, *args):
    #     return Helper.join_paths(self.path_root(), self.common_name(), *args)
    
    # def common(self):
    #     return self.args('common', [])
    
    # def run_handlers_host(self, host = None):
    #     if Validate.blank(host):
    #         host = self.host()
    #     return self.host_vars(host, self.args('vars.run_handlers', 'fs__run_handlers'), False) == True #type: ignore

    # def run_tests_host(self, host = None):
    #     if Validate.blank(host):
    #         host = self.host()
    #     return self.host_vars(host, self.args('vars.run_handlers', 'fs__run_tests'), False) == True #type: ignore
    
    # def handler_eligible(self, entry):
    #     op_name = Data.get(entry, '_meta.handler.module', '')
    #     return op_name in ['command', 'shell', 'service', 'systemd_service', 'reboot', 'debug']

    # def test_eligible(self, entry):
    #     op_name = Data.get(entry, '_meta.test.module', '')
    #     return op_name in ['command', 'shell']
    
    # def _get_externalisable(self, target: str, host: str)-> list:
    #     vals_host = self.host_arg_vars(target, host=host, default=[])
    #     vals_external = self.args(f'external_{target}', [])
        
    #     try:
    #         return list(set(vals_host + vals_external))
    #     except Exception as e:
    #         return list(vals_external + vals_host)
    
    # def is_dest_in_filters(self, host: str, dest: str)-> bool:
    #     fs_filters = self._get_externalisable('filter', host)
    #     return Validate.blank(fs_filters) or Validate.str_is_regex(dest, fs_filters, prepare = True)
    
    # def is_dest_exempt(self, host: str, dest: str)-> bool:
    #     fs_exempt = self._get_externalisable('exempt', host)
    #     return Validate.filled(fs_exempt) and Validate.str_is_regex(dest, fs_exempt, prepare = True)
    
    # def is_dest_eligible(self, host: str, dest: str)-> bool:
    #     return self.is_dest_in_filters(host, dest) and not self.is_dest_exempt(host, dest)
    
    # def _get_validation_schema_operation(self, args, vars):
    #     op = args.get('op', '')
    #     ret = {'op': {'required': True, 'type': 'string', 'allowed': [op]}}
        
    #     if op == 'actions':
    #         inventory = Data.get(vars, 'groups.all')
    #         # groups = list(dict(Data.all_except(Data.get(vars, 'groups', {}), meta=True)).keys()) #type: ignore
    #         groups = list(Data.get(vars, 'groups', {}).keys())

    #         related = {
    #             'tags': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
    #                 'run': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
    #                 'skip': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
    #             }},
    #             'external_filter': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
    #             'external_exempt': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
    #             'external_defaults': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'dict', 'allow_unknown': True}},
    #             'path_root': {'required': True, 'type': 'string', 'dir_exists': True},
    #             'common_name': {'required': False, 'type': 'string', 'default': 'common'},
    #             'common': {
    #                 'required': False,
    #                 'type': 'list',
    #                 'schema': {
    #                     'type': 'dict',
    #                     'anyof': [
    #                         {
    #                             'schema': {
    #                                 'h': {
    #                                     'required': True,
    #                                     'anyof': [
    #                                         {'type': 'string', 'allowed': inventory},
    #                                         {'type': 'list', 'schema': {'type': 'string', 'allowed': inventory}},
    #                                     ]
    #                                 },
    #                                 'g': {
    #                                     'required': False,
    #                                     'anyof': [
    #                                         {'type': 'string', 'allowed': groups},
    #                                         {'type': 'list', 'schema': {'type': 'string', 'allowed': groups}},
    #                                     ]
    #                                 },
    #                                 'p': {
    #                                     'type': 'list',
    #                                     'schema': {
    #                                         'anyof': [
    #                                             {'type': 'string'},
    #                                             {'type': 'dict'},
    #                                         ]
    #                                     }
    #                                 },
    #                             }
    #                         },
    #                         {
    #                             'schema': {
    #                                 'h': {
    #                                     'required': False,
    #                                     'anyof': [
    #                                         {'type': 'string', 'allowed': inventory},
    #                                         {'type': 'list', 'schema': {'type': 'string', 'allowed': inventory}},
    #                                     ]
    #                                 },
    #                                 'g': {
    #                                     'required': True,
    #                                     'anyof': [
    #                                         {'type': 'string', 'allowed': groups},
    #                                         {'type': 'list', 'schema': {'type': 'string', 'allowed': groups}},
    #                                     ]
    #                                 },
    #                                 'p': {
    #                                     'type': 'list',
    #                                     'schema': {
    #                                         'anyof': [
    #                                             {'type': 'string'},
    #                                             {'type': 'dict'},
    #                                         ]
    #                                     }
    #                                 },
    #                             }
    #                         },
    #                     ],
    #                 }
    #             },
    #             'vars': {
    #                 'required': False,
    #                 'type': 'dict',
    #                 'default': {},
    #                 'schema': {
    #                     'filter': {'required': False, 'type': 'string', 'default': 'fs__filter'},
    #                     'exempt': {'required': False, 'type': 'string', 'default': 'fs__exempt'},
    #                     'defaults': {'required': False, 'type': 'string', 'default': 'fs__defaults'},
    #                     'file': {'required': False, 'type': 'string', 'default': 'fs__file'},
    #                     'copy': {'required': False, 'type': 'string', 'default': 'fs__copy'},
    #                     'template': {'required': False, 'type': 'string', 'default': 'fs__template'},
    #                     'mount': {'required': False, 'type': 'string', 'default': 'fs__mount'},
    #                     'capabilities': {'required': False, 'type': 'string', 'default': 'fs__capabilities'},
    #                     'run_handlers': {'required': False, 'type': 'string', 'default': 'fs__run_handlers'},
    #                 }
    #             },
    #         }
    #     elif op in ['post_test']:
    #         related = {
    #             'entry': {'required': True, 'type': 'dict', 'allow_unknown': True},
    #             'deploy': {
    #                 'required': True,
    #                 'type': 'dict',
    #                 'allow_unknown': True,
    #                 'schema': {
    #                     'changed': {'required': True, 'type': 'boolean'},
    #                     'failed': {'required': True, 'type': 'boolean'},
    #                     'skipped': {'required': False, 'type': 'boolean', 'default': False},
    #                 }
    #             },
    #             'test': {
    #                 'required': True,
    #                 'type': 'dict',
    #                 'allow_unknown': True,
    #                 'anyof': [
    #                     {
    #                         'schema': {
    #                             'changed': {'required': True, 'type': 'boolean'},
    #                             'failed': {'required': True, 'type': 'boolean'},
    #                             'skipped': {'required': False, 'type': 'boolean', 'default': False, 'allowed': [False]},
    #                             'rc': {'required': True, 'type': 'integer'},
    #                         }
    #                     },
    #                     {
    #                         'schema': {
    #                             'changed': {'required': False, 'type': 'boolean'},
    #                             'failed': {'required': False, 'type': 'boolean'},
    #                             'skipped': {'required': True, 'type': 'boolean', 'allowed': [True]},
    #                             'rc': {'required': False, 'type': 'integer'},
    #                         }
    #                     },
    #                 ]
    #             },
    #             'vars': {
    #                 'required': False,
    #                 'type': 'dict',
    #                 'default': {},
    #                 'schema': {
    #                     'exec_post_test': {'required': False, 'type': 'string', 'default': 'fs__exec_post_test'},
    #                 }
    #             },
    #         }
    #     elif op in ['handlers']:
    #         related = {
    #             'vars': {
    #                 'required': False,
    #                 'type': 'dict',
    #                 'default': {},
    #                 'schema': {
    #                     'exec_file': {'required': False, 'type': 'string', 'default': 'fs__exec_file'},
    #                     'exec_copy': {'required': False, 'type': 'string', 'default': 'fs__exec_copy'},
    #                     'exec_template': {'required': False, 'type': 'string', 'default': 'fs__exec_template'},
    #                     'exec_mount': {'required': False, 'type': 'string', 'default': 'fs__exec_mount'},
    #                     'exec_capabilities': {'required': False, 'type': 'string', 'default': 'fs__exec_capabilities'},
    #                     'exec_post_test': {'required': False, 'type': 'string', 'default': 'fs__exec_post_test'},
    #                 }
    #             },
    #         }
    #     else:
    #         raise AnsibleActionFail(f'Unknown operation: {op}')
        
    #     return Data.combine(related, ret, recursive = True)
    
    # @staticmethod
    # def _get_validation_schema_entry(mod, item):
    #     if mod == 'copy':
    #         schema = {
    #             'dest': {'type': 'string', 'required': True},
    #         }
    #         if not Data.has(item, 'src'):
    #             schema['content'] = {'type': 'string', 'required': True}
    #         else:
    #             schema['src'] = {'type': 'string', 'required': True}
    #             if not Data.get(item, 'remote_src', False):
    #                 schema['src']['path exists'] = True
    #     elif mod == 'template':
    #         schema = {
    #             'dest': {'type': 'string', 'required': True},
    #             'src': {'type': 'string', 'required': True, 'file exists': True},
    #         }
    #     else:
    #         schema = {
    #             'path': {'type': 'string', 'required': True},
    #         }

    #     return schema