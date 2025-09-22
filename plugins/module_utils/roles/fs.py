from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.plugin_action import PluginAction

class Fs(PluginAction):
    _CONF = {
        'req_dirs': {
            'skip': ['/bin', '/boot', '/dev', '/etc', '/home', '/lib', '/lib64', '/mnt', '/media', '/opt', '/proc', '/root', '/run', '/sbin', '/srv', '/sys', '/tmp', '/usr', '/var']
        }
    }

    def __init__(self, action, vars):
        super().__init__(action, vars)
        
        self._set_meta('req_dirs', {})
    
    def _resolve_common_actions(self):
        for common in self.common():
            hosts = list(set(Filter.to_iterable(common['h'])).intersection(self.play_batch()))
            if Validate.blank(hosts):
                continue
            for src_base in common['p']:
                src_base = {src_base: src_base} if Validate.is_string(src_base) else src_base
                for src, dst in src_base.items():
                    src = Helper.join_paths(self.common_dir(), src)
                    if not Validate.path_exists(src):
                        raise AnsibleActionFail(f"Source path [{src}] does not exist")
                    is_template = not Validate.is_dir(src) and str(src).endswith('.j2')
                    mod = 'template' if is_template else 'copy'
                    self._fs_action('auto', mod, hosts, {'src': src, 'dest': dst})

    def _resolve_shared_actions(self, mod):
        if not self.mod_eligible(mod):
            return
        
        for host in self.play_batch():
            for item in self.host_role_vars(host, mod, []): # type: ignore
                self._fs_action('manual', mod, host, item)
    
    def _require_dir(self, path, hosts):
        hosts = Filter.to_iterable(hosts)
        for host in hosts:
            self._append_meta(f'req_dirs.{host}', path)
    
    def _fs_action(self, discovery, mod, hosts, item):
        if mod not in ['copy', 'template', 'file', 'mount', 'capabilities']:
            raise ValueError(f'Invalid [{mod}] mod')

        if not self.mod_eligible(mod):
            return
        
        v = Validator(self._get_validation_schema_entry(mod, item), allow_unknown=True) # type: ignore
        if v.validate(item) != True: # type: ignore
            raise AnsibleActionFail(v.errors) # type: ignore

        is_req = mod == 'file' and discovery == 'req'
        src = Data.get(item, 'src', '')
        dest = Data.get(item, 'dest', '')

        if mod in ['copy', 'template']:
            src = str(src)
            dest = (Str.start(str(dest).strip(), '/'))
            if mod == 'template':
                dest = Str.before_last(dest, '.j2')
        else:
            dest = Data.get(item, 'path', '')
        
        meta = {
            'mod': mod,
            'discovery': discovery,
        }
        
        for host in Filter.to_iterable(hosts):
            filter = self.host_role_vars(host, 'filter', {})
            if not is_req and Validate.filled(filter) and not Validate.str_is_regex(dest, filter, prepare = True):
                continue
            
            exempt = self.host_role_vars(host, 'exempt', {})
            if not is_req and Validate.filled(exempt) and Validate.str_is_regex(dest, exempt, prepare = True):
                continue

            defaults = self.host_role_vars(host, 'defaults', {})
            if Validate.filled(defaults):
                entry = Filter.combine_match(dest, defaults, '_p', recursive=True)
            else:
                entry = {}
            
            if mod == 'template':
                entry['dest'] = dest
                entry['src'] = src
            elif mod == 'copy':
                entry['dest'] = dest
                if not Data.has(entry, 'content'):
                    entry['src'] = src
            else:
                entry['path'] = dest

            entry_meta = meta.copy()
            entry_meta['host'] = host
            entry['_meta'] = Filter.ansible('ansible.builtin.combine', Data.get(entry, '_meta', {}), entry_meta, recursive=True)
            if is_req:
                entry['state'] = 'directory'
                entry['recurse'] = True
                if 'handler' in entry['_meta']:
                    del entry['_meta']['handler']
                if 'test' in entry['_meta']:
                    del entry['_meta']['test']
            
            self._append_meta('actions', entry)

            if mod in ['copy', 'template', 'mount']:
                req_dir = dest if mod == 'mount' else Filter.dirname(dest)
                req_dir = str(req_dir).rstrip('/')
                self._require_dir(req_dir, host)
    
    def _resolve_required_directory_actions(self):
        for host, paths in self.meta('req_dirs', {}).items():
            paths = Filter.top_level_dirs(list(set(paths)))
            if Validate.blank(paths):
                continue
            for path in paths:
                if path in self.conf('req_dirs.skip', []):
                    continue
                self._fs_action('req', 'file', host, {'path': path})
    
    def conf(self, key = '', default = None):
        return self._get_value(self._CONF, key, default)
    
    def path_root(self):
        return self.args('path_root')
    
    def common_name(self):
        return self.args('common_name')
    
    def common_dir(self, *args):
        return Helper.join_paths(self.path_root(), self.common_name(), *args)
    
    def common(self):
        return self.args('common', [])
    
    def actions(self):
        if not self._has_meta('actions'):
            self._set_meta('actions', [])
            self._resolve_common_actions()
            self._resolve_shared_actions('copy')
            self._resolve_shared_actions('template')
            self._resolve_shared_actions('file')
            self._resolve_shared_actions('mount')
            self._resolve_shared_actions('capabilities')
            self._resolve_required_directory_actions()
        
        actions = self.meta('actions').copy()
        self._forget_meta('actions')
        self.reset()
        return actions

    def post_test(self):
        entry = self.args('entry')
        # result = self.exec_module('ansible.builtin.template', module_args = self.args('entry'), ignore_unknown_opts = True)
        # entry = self.args('entry')
        # module_args = Data.all_except(entry, meta=True, omitted = True)
        # self._action

        self.reset()
        return result
    
    def handler_eligible(self, entry):
        op_name = Data.get(entry, '_meta.handler.module', '')
        return op_name in ['command', 'shell', 'service', 'systemd_service', 'reboot', 'debug']

    def test_eligible(self, entry):
        op_name = Data.get(entry, '_meta.test.module', '')
        return op_name in ['command', 'shell']
    
    def mod_eligible(self, mod):
        if Validate.blank(self.meta('tags', [])):
            ansible_tags = list(self.vars('ansible_run_tags', []))
            fs_tags = list(self.vars(self.args('tags', 'fs__tags'), [])) #type: ignore
            Data.set(self._meta, 'tags', list(set(ansible_tags + fs_tags)))

        if Validate.blank(self.meta('skip_tags', [])):
            ansible_skip_tags = list(self.vars('ansible_skip_tags', []))
            fs_skip_tags = list(self.vars(self.args('skip_tags', 'fs__skip_tags'), [])) #type: ignore
            Data.set(self._meta, 'skip_tags', list(set(ansible_skip_tags + fs_skip_tags)))
        
        if 'all' in self.meta('tags', []):
            return True
        
        if mod in self.meta('skip_tags', []):
            return False
            
        return mod in self.meta('tags', [])
    
    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        ret = {'op': {'required': True, 'type': 'string', 'allowed': [op]}}
        
        if op == 'actions':
            inventory = Data.get(vars, 'groups.all')
            related = {
                'path_root': {'required': True, 'type': 'string', 'dir_exists': True},
                'common_name': {'required': False, 'type': 'string', 'default': 'common'},
                'common': {
                    'required': False,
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
                        'tags': {'required': False, 'type': 'string', 'default': 'fs__tags'},
                        'skip_tags': {'required': False, 'type': 'string', 'default': 'fs__skip_tags'},
                    }
                },
            }
        elif op in ['post_test']:
            related = {'entry': {'required': True, 'type': 'dict'}}
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return Filter.ansible_combine(related, ret, recursive = True)
    
    @staticmethod
    def _get_validation_schema_entry(mod, item):
        if mod == 'copy':
            schema = {
                'dest': {'type': 'string', 'required': True},
            }
            if not Data.has(item, 'src'):
                schema['content'] = {'type': 'string', 'required': True}
            else:
                schema['src'] = {'type': 'string', 'required': True}
                if not Data.get(item, 'remote_src', False):
                    schema['src']['path exists'] = True
        elif mod == 'template':
            schema = {
                'dest': {'type': 'string', 'required': True},
                'src': {'type': 'string', 'required': True, 'file exists': True},
            }
        else:
            schema = {
                'path': {'type': 'string', 'required': True},
            }

        return schema