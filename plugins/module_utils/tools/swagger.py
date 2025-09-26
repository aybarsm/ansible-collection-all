from typing import Any
from rich.pretty import pprint

class Swagger:
    def __init__(self, cfg: dict = {}):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        from ansible_collections.aybarsm.all.plugins import COLLECTION_CONFIG, DEFAULTS_SWAGGER
        self._meta = {'cfg': Data.combine(cfg, DEFAULTS_SWAGGER, {}, recursive = True)}
        self._set_meta('_', COLLECTION_CONFIG.copy())
        self._set_meta('_.path.file.cache', self._get_path_file_cache())
        self._handle_cfg_changes()
        
        self._swagger = {}
        # self.docs_extract(swagger, self.cfg('extraction', {}))
    
    def get_validation_schema(self, path: str, method: str):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        docs = self.swagger(f'paths.{path}.{method.lower()}')
        if Validate.blank(docs):
            raise ValueError(f'Path entry not found for {path} - {method.lower()} in docs')
        
        nest_key = 'schema' if self.is_validation_cerberus() else 'options'
        ret = self.prepare_validation_schema()
        for param in docs.get('parameters'):
            in_ = param.get('in', '')
            name_ = param.get('name', '')
            if nest_key not in ret[in_]:
                ret[in_][nest_key] = {}
            ret[in_][nest_key][name_] = self._build_component_validation_schema(param)
            if ret[in_][nest_key][name_]['required'] == True and ret[in_]['required'] == False:
                ret[in_]['required'] = True
                del ret[in_]['default']
        
        sec_defs = self.swagger(f'securityDefinitions', {})
        if Validate.blank(sec_defs):
            return ret
        
        secs = docs.get('security', self.swagger('security', []))
        secs = list(set([list(sec.keys())[0] for sec in secs if list(sec.keys())[0] in sec_defs]))
        if Validate.blank(secs):
            return ret

        for sec_def_name in secs:
            sec_def = sec_defs[sec_def_name].copy()
            if Validate.blank(sec_def):
                raise ValueError(f'Security definition for [{sec_def_name}] could not be found')

            type_ = sec_def.get('type', '')
            if type_ not in ['apiKey', 'basic']:
                raise ValueError(f'Unknown security type [{type_}]')

            in_ = sec_def.get('in', '')
            name_ = sec_def.get('name', '')
            sec_def['required'] = sec_def.get('required', len(secs) == 1)
            
            if nest_key not in ret[in_]:
                ret[in_][nest_key] = {}
            
            ret[in_][nest_key][name_] = self._build_component_validation_schema(sec_def)

            if ret[in_][nest_key][name_]['required'] == True and ret[in_]['required'] == False:
                ret[in_]['required'] = True
                del ret[in_]['default']

        return ret
    
    def prepare_validation_schema(self) -> dict:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        ret = {}
        for segment in self.cfg('segments.keys', []):
            for default_key, default_val in self.cfg('segments.defaults', {}).items():
                key = f'{segment}.{default_key}'
                Data.set(ret, key, default_val)

        return ret
    
    def _build_component_validation_schema(self, item: dict) -> dict:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        ret = {
            'type': item.get('type', ''),
            'required': item.get('required', False),
        }

        props_ = Data.get(item, 'properties', Data.get(item, 'schema.properties', {}))
        items_ = Data.get(item, 'items', {})
        if Validate.filled(item.get('default', '')):
            ret['default'] = item.get('default', '')

        if Validate.blank(ret['type']):
            if Validate.filled(props_):
                ret['type'] = 'object'
            elif Validate.filled(items_):
                ret['type'] = 'array'
        
        if Validate.blank(ret['type']):
            self._error_value('Type could not be resolved', ret)
        
        ret['type'] = self.get_validation_type(ret['type'], item.get('format', ''))

        if (ret['type'] == 'list' and Validate.blank(items_)) or (ret['type'] == 'dict' and Validate.blank(props_)):
            self._error_value(f'Schema does not have children', ret)
        
        if Validate.filled(item.get('enum', {})):
            enum_key = 'allowed' if self.is_validation_cerberus() else 'choices'
            ret[enum_key] = item.get('enum', {}).copy()
        
        if ret['type'] not in ['list', 'dict']:
            return ret

        nest_key = 'schema' if self.is_validation_cerberus() else 'options'
        if ret['type'] == 'list':
            if not self.is_validation_cerberus():
                options = self._build_component_validation_schema(items_)
                ret['elements'] = options['type']
                if options['type'] == 'dict':
                    ret['options'] = options['options']
            else:
                ret[nest_key] = self._build_component_validation_schema(items_)
            
            return ret

        ret[nest_key] = {}
        for child_key, child_val in props_.items():
            child_ref = child_val.copy()
            if Validate.is_sequence(ret['required']) and child_key in ret['required']:
                child_ref['required'] = True
            ret[nest_key][child_key] = self._build_component_validation_schema(child_ref)
        
        if Validate.is_sequence(ret['required']):
            ret['required'] = False
            
        return ret

    def _get_value(self, container, key = '', default = None) -> Any:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate        
        return Data.get(container, key, default) if Validate.filled(key) else container

    def meta(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._meta, key, default)
    
    def cfg(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._meta['cfg'], key, default)

    def set_cfg(self, key: str, value: Any) -> None:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data        
        Data.set(self._meta['cfg'], key, value)
        self._handle_cfg_changes()
    
    def _handle_cfg_changes(self) -> None:
        from ansible.module_utils.basic import _load_params
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        import json
        ansible_load_params = self.cfg('ansible.load_params', False)
        if  ansible_load_params == True and not self.has_meta('_.params'):
            self._set_meta('_.params', dict(_load_params()))
        
        path_file_cache = self.meta('_.path.file.cache')
        if Validate.filled(path_file_cache) and not self.has_meta('_.cache'):
            if Validate.file_exists(path_file_cache):
                self._set_meta('_.cache', json.loads((lambda f: f.read())(open(path_file_cache))))
            else:
                self._set_meta('_.cache', {'meta': {}, 'docs': {}})
    
    def _save_cache(self):
        import json
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        path_file_cache = self.meta('_.path.file.cache')
        if Validate.filled(path_file_cache):
            with open(path_file_cache, "w", encoding="utf-8") as f:
                json.dump(self.meta('_.cache'), f, ensure_ascii=False)

    def swagger(self, key: str = '', default: Any = None) -> Any:
        return self._get_value(self._swagger, key, default)
    
    def _set_meta(self, key: str, value: Any) -> None:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        Data.set(self._meta, key, value)
    
    def _forget_meta(self, key: str) -> None:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        Data.forget(self._meta, key)
    
    def has_meta(self, key: str) -> bool:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        return Data.has(self._meta, key)
    
    def is_validation_ansible(self):
        return self.cfg('ansible.validation', False) == True
    
    def is_validation_cerberus(self):
        return not self.is_validation_ansible()
    
    def get_validation_type(self, type_: str, format_: str | None) -> str:
        if self.is_validation_cerberus():
            return self.get_cerberus_type(type_, format_)
        else:
            return self.get_ansible_type(type_)
    
    def _get_path_file_cache(self) -> str:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        filename = 'cache_tool_swagger.json'
        path_tmp = self.meta('_.path.dir.tmp')
        if not Validate.is_dir_writable(path_tmp):
            return Helper.path_tmp(filename)
        else:
            return Helper.join_paths(path_tmp, filename)

    @staticmethod
    def get_cerberus_type(type_: str, format_: str | None) -> str:
        mapping = {
            ('string', None): 'string',
            ('string', 'byte'): 'binary',
            ('string', 'binary'): 'binary',
            ('string', 'password'): 'string',
            ('string', 'date'): 'date',
            ('string', 'date-time'): 'datetime',
            ('number', None): 'float',
            ('number', 'float'): 'float',
            ('number', 'double'): 'float',
            ('integer', None): 'integer',
            ('integer', 'int32'): 'integer',
            ('integer', 'int64'): 'integer',
            ('boolean', None): 'boolean',
            ('array', None): 'list',
            ('object', None): 'dict',
        }

        cerberus_type = mapping.get((type_, format_)) or mapping.get((type_, None))

        return cerberus_type if cerberus_type else 'string'
    
    @staticmethod
    def get_ansible_type(type_: str) -> str:
        match type_:
            case 'int' | 'integer':
                return 'integer'
            case 'bool' | 'boolean':
                return 'bool'
            case 'float' | 'double' | 'number':
                return 'float'
            case 'list' | 'array' | 'arr':
                return 'list'
            case 'dict' | 'object':
                return 'dict'
            case 'path' | 'file':
                return 'path'
            case _:
                return 'str'

    @staticmethod
    def _error_value(msg: str, item: dict) -> None:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        parts = [f'[{msg.strip()}]']

        info = []
        infoable = Data.only_with(item, 'name', 'parent_key', 'in', 'type', 'path', 'method')
        
        if Validate.filled(infoable):
            for key, value in infoable.items(): #type: ignore
                if Validate.blank(value):
                    continue
                title = str(key).title()
                info.append(f'{title}: {str(value)}')
    
        parts.append(' - '.join(info))
        raise ValueError(' '.join(parts))
    
    @staticmethod
    def resolve_ref_key(ref) -> str:
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
        return Str.replace(Str.chop_start(ref, '#/'), '/', '.')
    
    @staticmethod
    def docs_extract(swagger: dict, cfg: dict = {}):
        import re
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
        pattern_ = Data.get(cfg, 'ref_pattern', '.*\\.\\$ref.*$')
        pattern = re.compile(pattern_)
        ret = swagger.copy()
        dotted = Data.to_dot(swagger)
        dotted_keys = list(dotted.keys())
        ref_keys = list(reversed(sorted([item for item in dotted_keys if pattern.match(item)], key=lambda s: s.count('.'))))
        ref_map = dict(reversed(sorted(dict(Data.only_with(dotted, *ref_keys, no_dot = True)).items(), key=lambda item: item[0].count('.')))) #type: ignore
        ref_sources_keys = [Swagger.resolve_ref_key(ref_source_key) for ref_source_key in set(ref_map.values())]
        ref_sources_dotted = Data.to_dot(Data.only_with(swagger, *ref_sources_keys))
        ref_sources_dotted_keys = list(ref_sources_dotted.keys())
        ref_sources_ref_keys = list(reversed(sorted([item for item in ref_sources_dotted_keys if pattern.match(item)], key=lambda s: s.count('.'))))
        iterate_ref_keys = ref_sources_ref_keys + ([item for item in ref_keys if item not in ref_sources_ref_keys])
    
        for ref_key in iterate_ref_keys:
            ref_source = Data.get(ret, ref_key)
            if Validate.blank(ref_source):
                continue
            
            ref_source = Swagger.resolve_ref_key(ref_source)
            ref = Data.get(swagger, ref_source, {})
            
            if Validate.blank(ref):
                raise ValueError(f'Could not extract reference source {ref_key} [{ref_source}]')
            
            ref_dest = re.sub(r"\.\$ref(?!.*\.\$ref)", '', ref_key)
            Data.forget(ret, ref_key)
            Data.set(ret, ref_dest, ref.copy())
        
        return ret