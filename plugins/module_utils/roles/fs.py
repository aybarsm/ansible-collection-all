from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validator import Validator
from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from pathlib import Path

class Fs:
    def __init__(self, args, vars):
        self._vars = vars

        schema = fs__facts_validator_schema(self.vars('groups.all', []))
        v = Validator(schema)
        if not v.validate(args) == True:
            raise AnsibleActionFail(v.errors) # type: ignore
        
        self._args = v.normalized(args)
        self._entries = []
        self._meta = {}

        self._resolve_common()
    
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
                        raise AnsibleActionFail(f"Source file [{src}] does not exist")
                    self._fs_entry(src, dst, hosts, 'auto')
                        
    
    def _fs_entry(self, src, dst, hosts, discovery, mod = None):
        src = str(src)
        is_dir = Validate.is_dir(src)
        
        if is_dir:
            for f in Path(src).rglob("*"):
                self._fs_entry(f.resolve(), Helper.join_paths(dst, str(f.relative_to(src))), hosts, discovery, mod)
            return

        dst = (Str.start(str(dst).strip(), '/'))
        is_template = not is_dir and (str(dst).endswith('.j2') or str(src).endswith('.j2'))
        dst = Str.before_last(dst, '.j2') if is_template else dst

        hosts = Filter.to_iterable(hosts)
        
        if not mod:
            if is_template:
                mod = 'template'
            elif not is_dir:
                mod = 'copy'
            elif is_dir:
                mod = 'file'
            else:
                raise AnsibleActionFail('Mod could not be resolved')

        if not self.mod_eligible(mod):
            return        
        
        meta = {
            'src': src,
            'dst': dst,
            'mod': mod,
            'discovery': discovery,
            'dir': is_dir, 
            'hosts': hosts,
        }
        
        for host in hosts:
            filter = self.host_role_vars(host, 'filter', {})
            if Validate.filled(filter) and not Validate.str_is_regex(dst, filter, prepare = True):
                continue
            
            exempt = self.host_role_vars(host, 'exempt', {})
            if Validate.filled(exempt) and Validate.str_is_regex(dst, exempt, prepare = True):
                continue

            defaults = self.host_role_vars(host, 'defaults', {})
            if Validate.filled(defaults):
                entry = Filter.combine_match(dst, defaults, '_p', recursive=True)
            else:
                entry = {}

            entry['_meta'] = meta.copy()

            self._entries.append(entry)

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