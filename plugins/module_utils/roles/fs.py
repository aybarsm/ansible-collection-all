from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

class Fs:
    _CONF = {
        'req_dirs': {
            'skip': ['/bin', '/boot', '/dev', '/etc', '/home', '/lib', '/lib64', '/mnt', '/media', '/opt', '/proc', '/root', '/run', '/sbin', '/srv', '/sys', '/tmp', '/usr', '/var']
        }
    }
    def __init__(self, args, vars):
        self._vars = vars

        schema = fs__facts_validator_schema(self.vars('groups.all', []))
        v = Validator(schema) # type: ignore
        if not v.validate(args) == True: # type: ignore
            raise AnsibleActionFail(v.errors) # type: ignore
        
        self._args = v.normalized(args) # type: ignore
        self._entries = []
        self._meta = {
            'req_dirs': {},
            'ph': Helper.placeholder(mod='hash')
        }

        self._resolve_common()
        self._resolve_shared('copy')
        self._resolve_shared('template')
        self._resolve_shared('file')
        self._resolve_shared('mount')
        self._resolve_shared('capabilities')
        self._resolve_required_directories()
    
    def _resolve_common(self):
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
                    self._fs_entry('auto', mod, hosts, {'src': src, 'dest': dst})

    def _resolve_shared(self, mod):
        if not self.mod_eligible(mod):
            return
        
        for host in self.play_batch():
            for item in self.host_role_vars(host, mod, []): # type: ignore
                self._fs_entry('manual', mod, host, item)
    
    def _require_dir(self, path, hosts):
        hosts = Filter.to_iterable(hosts)
        for host in hosts:
            if host not in self._meta['req_dirs']:
                self._meta['req_dirs'][host] = []
            
            self._meta['req_dirs'][host].append(path)
    
    def _fs_entry(self, discovery, mod, hosts, item):
        if mod not in ['copy', 'template', 'file', 'mount', 'capabilities']:
            raise ValueError(f'Invalid [{mod}] mod')

        if not self.mod_eligible(mod):
            return
        
        v = Validator(fs__facts_entry_validator_schema(mod, item), allow_unknown=True) # type: ignore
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
                entry = Filter.combine_match(dest, defaults, '_p', recursive=True).copy()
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
            
            self._entries.append(entry)

            if mod in ['copy', 'template', 'mount']:
                req_dir = dest if mod == 'mount' else Filter.dirname(dest)
                req_dir = str(req_dir).rstrip('/')
                self._require_dir(req_dir, host)
    
    def _resolve_required_directories(self):
        for host, paths in self.meta('req_dirs', {}).items():
            paths = Filter.top_level_dirs(list(set(paths)))
            if Validate.blank(paths):
                continue
            for path in paths:
                if path in self.conf('req_dirs.skip', []):
                    continue
                self._fs_entry('req', 'file', host, {'path': path})

    def _get_value(self, container, key = '', default = None):
        return Data.get(container, key, default) if Validate.filled(key) else container
    
    def host_vars(self, host, key = '', default = None):
        key = str(Str.start(key, 'hostvars.' + host + '.')).rstrip('.')
        return self.vars(key, default)
    
    def vars(self, key = '', default = None):
        return self._get_value(self._vars, key, default)
    
    def args(self, key = '', default = None):
        return self._get_value(self._args, key, default)
    
    def meta(self, key = '', default = None):
        return self._get_value(self._meta, key, default)
    
    def conf(self, key = '', default = None):
        return self._get_value(self._CONF, key, default)
    
    def host_role_vars(self, host, key, default = None):
        meta_key = f'hosts.{host}.{key}'
        if Data.has(self._meta, meta_key):
            return self.meta(meta_key, default)
        
        key = Str.start(key, 'vars.')
        key = self.args(key, None)
        if key == None:
            return default
        
        ret = self.host_vars(host, key, default)
        
        Data.set(self._meta, meta_key, ret)

        return ret
    
    def path_root(self):
        return self.args('path_root')
    
    def common_name(self):
        return self.args('common_name')
    
    def common_dir(self, *args):
        return Helper.join_paths(self.path_root(), self.common_name(), *args)
    
    def common(self):
        return self.args('common', [])
    
    def play_batch(self):
        return self.vars('ansible_play_batch')
    
    def entries(self):
        return self._entries
    
    def handler_eligible(self, entry):
        op_name = Data.get(entry, '_meta.handler.module', '')
        return op_name in ['command', 'shell', 'service', 'systemd_service', 'reboot', 'debug']

    def test_eligible(self, entry):
        op_name = Data.get(entry, '_meta.test.module', '')
        return op_name in ['command', 'shell']
    
    def mod_eligible(self, mod):
        if Validate.blank(self.meta('tags', [])):
            ansible_tags = list(self.vars('ansible_run_tags', []))
            fs_tags = list(self.vars(self.args('tags', 'fs__tags'), []))
            Data.set(self._meta, 'tags', list(set(ansible_tags + fs_tags)))

        if Validate.blank(self.meta('skip_tags', [])):
            ansible_skip_tags = list(self.vars('ansible_skip_tags', []))
            fs_skip_tags = list(self.vars(self.args('skip_tags', 'fs__skip_tags'), []))
            Data.set(self._meta, 'skip_tags', list(set(ansible_skip_tags + fs_skip_tags)))
        
        if 'all' in self.meta('tags', []):
            return True
        
        if mod in self.meta('skip_tags', []):
            return False
            
        return mod in self.meta('tags', [])

def fs__facts_validator_schema(inventory):
    return {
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

def fs__facts_entry_validator_schema(mod, item):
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
