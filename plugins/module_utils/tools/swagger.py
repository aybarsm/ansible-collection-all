import itertools, re
from typing import Any

from more_itertools import extract
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from rich.pretty import pprint

class Swagger:
    _CONF = {
        'segments': {
            'keys': ['path', 'query', 'header', 'body', 'form'],
            'defaults': {
                'type': 'dict',
                'required': False,
                'default': {},
            }
        }
    }

    def __init__(self, swagger: dict, cfg: dict = {}):
        self._meta = {'cfg': cfg}
        self._swagger = self.docs_extract(swagger, self.cfg('extraction', {}))

        # self._resolve_docs()
            
    def _resolve_docs(self) -> None:
        for path, methods in (self.swagger('paths', {})).items():
            for method, op in methods.items():
                self._set_op_meta(path, method, 'summary', Data.get(op, 'summary'))
                self._set_op_meta(path, method, 'description', Data.get(op, 'description'))
                self._set_op_meta(path, method, 'id', Data.get(op, 'operationId'))
                self._set_op_meta(path, method, 'tags', Data.get(op, 'tags'))
                self._set_op_meta(path, method, 'security', Data.get(op, 'security', self.swagger('security', [])))
                params = Data.get(op, 'parameters', [])
                for param in params:
                    self._resolve_schema_item(path, method, param.copy())
    
    def _resolve_schema_item(self, path: str, method: str, entry: dict, parent_key: str = '') -> None:
        entry = self._prepare_schema_item(entry, path, method, parent_key)

        if Validate.blank(entry['name']) and Validate.blank(parent_key):
            self._error_value('Invalid key segment structure', path, method, parent_key, entry['type'], entry['in'])
        
        parent = self.op(path, method, parent_key, {}) if Validate.filled(parent_key) else {}
        parent_type = Data.get(parent, 'type', '')
        key_ = self.get_schema_op_key(path, method, entry['type'], entry['in'], parent_key, entry['name'])

        self._set_op(path, method, f'{key_}.type', entry['type'])
        self._set_op(path, method, f'{key_}.default', entry['default'])

        if Validate.filled(entry['enum']):
            enum_key = 'allowed' if self.is_cerberus() else 'choices'
            self._set_op(path, method, f'{key_}.{enum_key}', Filter.to_iterable(entry['enum']))

        if Validate.is_bool(entry['required']):
            if parent_type == 'dict' and Validate.filled(entry['name']):
                parent_required = self.op_meta(path, method, f'{parent_key}.required', [])
                if entry['name'] in parent_required:
                    entry['required'] = True

            self._set_op(path, method, f'{key_}.required', entry['required'])
        else:
            self._set_op_meta(path, method, f'{key_}.required', entry['required'])
        
        self._set_op_meta(path, method, f'{key_}.title', Data.get(entry, 'raw.title'))
        self._set_op_meta(path, method, f'{key_}.description', Data.get(entry, 'raw.description'))
        self._set_op_meta(path, method, f'{key_}.summary', Data.get(entry, 'raw.summary'))
        self._set_op_meta(path, method, f'{key_}.externalDocs.url', Data.get(entry, 'raw.externalDocs.url'))

        if Validate.blank(parent_key) and entry['required'] and self.op(path, method, f'{entry['in']}.required') == False:
            self._set_op(path, method, f'{entry['in']}.required', True)
            if self.has_op(path, method, f'{entry['in']}.default'):
                self._forget_op(path, method, f'{entry['in']}.default')

        if entry['type'] not in ['list', 'dict']:
            

            return

        for child_key, child_val in (entry['items'] if entry['type'] == 'list' else entry['props']).items():
            if Validate.is_dict(child_val):
                child_entry = child_val.copy()
                
                if 'name' not in child_entry:
                    child_entry['name'] = child_key
            else:
                child_entry = {child_key: child_val}

            self._resolve_schema_item(path, method, child_entry, key_)
    
    def _build_component_validation_schema(self, item: dict) -> dict:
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
            pprint(item)
            self._error_value('Type could not be resolved', ret)
        
        ret['type'] = self.get_validation_type(ret['type'], item.get('format', ''))

        if (ret['type'] == 'list' and Validate.blank(items_)) or (ret['type'] == 'dict' and Validate.blank(props_)):
            self._error_value(f'Schema does not have children', ret)
        
        if Validate.filled(item.get('enum', {})):
            enum_key = 'allowed' if self.is_cerberus() else 'choices'
            ret[enum_key] = item.get('enum', {}).copy()
        
        if ret['type'] not in ['list', 'dict']:
            return ret

        nest_key = 'schema' if self.is_cerberus() else 'options'
        if ret['type'] == 'list':
            if not self.is_cerberus():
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
        return Data.get(container, key, default) if Validate.filled(key) else container

    def meta(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._meta, key, default)
    
    def cfg(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._meta['cfg'], key, default)

    def swagger(self, key: str = '', default: Any = None) -> Any:
        return self._get_value(self._swagger, key, default)
    
    def conf(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._CONF, key, default)
    
    def _set_meta(self, key: str, value: Any) -> None:
        Data.set(self._meta, key, value)
    
    def _forget_meta(self, key: str) -> None:
        Data.forget(self._meta, key)
    
    def has_meta(self, key: str) -> bool:
        return Data.has(self._meta, key)

    def _op_key(self, path: str, method: str, key: str) -> str:
        return Str.start(key, f'ops.{path}.{method}.')
    
    def _op_meta_key(self, path: str, method: str, key: str) -> str:
        return Str.start(key, f'ops._meta.{path}.{method}.')
    
    def op(self, path: str, method: str, key: str = '', default: Any = None) -> Any:
        return self.meta(self._op_key(path, method, key), default)
    
    def op_meta(self, path: str, method: str, key: str = '', default: Any = None) -> Any:
        return self.meta(self._op_meta_key(path, method, key), default)

    def _set_op(self, path: str, method: str, key: str, value: Any, filled: bool = True) -> None:
        if filled and Validate.blank(value):
            return
        
        self._set_meta(self._op_key(path, method, key), value)
    
    def _set_op_meta(self, path: str, method: str, key: str, value: Any, filled: bool = True) -> None:
        if filled and Validate.blank(value):
            return
        
        self._set_meta(self._op_meta_key(path, method, key), value)
    
    def _forget_op(self, path: str, method: str, key: str) -> None:
        self._forget_meta(self._op_key(path, method, key))
    
    def has_op(self, path: str, method: str, key: str) -> bool:
        return self.has_meta(self._op_key(path, method, key))
    
    def prepare_validation_schema(self) -> dict:
        ret = {}
        for segment in self.conf('segments.keys', []):
            for default_key, default_val in self.conf('segments.defaults', {}).items():
                key = f'{segment}.{default_key}'
                Data.set(ret, key, default_val)

        return ret
    
    def _prepare_op(self, path: str, method: str) -> None:
        for segment in self.conf('segments.keys', []):
            for default_key, default_val in self.conf('segments.defaults', {}).items():
                key = f'{segment}.{default_key}'
                if not self.has_op(path, method, key):
                    self._set_op(path, method, key, default_val, filled = False)
            
            self._set_op_meta(path, method, f'{segment}.prepared', True)
    
    @staticmethod
    def resolve_ref_key(ref) -> str:
        return Str.replace(Str.chop_start(ref, '#/'), '/', '.')
    
    def resolve_ref(self, ref, default = {}) -> Any:
        return self.swagger(self.resolve_ref_key(ref), default)
    
    def is_ansible(self):
        return self.cfg('ansible', False) == True
    
    def is_cerberus(self):
        return not self.is_ansible()

    def get_validation_schema(self, path: str, method: str):
        docs = self.swagger(f'paths.{path}.{method.lower()}')
        if Validate.blank(docs):
            raise ValueError(f'Path entry not found for {path} - {method.lower()} in docs')
        
        nest_key = 'schema' if self.is_cerberus() else 'options'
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
        
        return ret


    def get_schema_op_key(self, path: str, method: str, type_: str, in_: str, parent_key: str, name_: str):
        parent = self.op(path, method, parent_key, {}) if Validate.filled(parent_key) else {}
        parent_type = Data.get(parent, 'type', '')

        if Validate.blank(parent_key):
            if self.op_meta(path, method, f'{in_}.prepared') != True:
                self._prepare_op(path, method)
            
            key_parts = [in_]
            if self.is_cerberus():
                key_parts.append('schema')
            else:
                key_parts.append('options')
            
            key_parts.append(name_)
        else:            
            if Validate.blank(parent):
                self._error_value('Parent could not be resolved', path, method, parent_key, in_, type_)
            elif Validate.blank(parent_type):
                self._error_value('Parent type is blank', path, method, parent_key, in_, type_)
            elif parent_type not in ['list', 'dict']:
                self._error_value('Invalid parent type', path, method, parent_key, in_, type_)
            elif parent_type == 'dict' and Validate.blank(name_):
                self._error_value('Invalid name value', path, method, parent_key, in_, type_)

            key_parts = [parent_key]
            if self.is_cerberus():
                key_parts.append('schema')

                if parent_type == 'dict':
                    key_parts.append(name_)
            else:
                if parent_type in 'dict':
                    key_parts.extend(['options', name_])
                elif parent_type == 'list':
                    key_parts.append('elements')
        
        return '.'.join(key_parts)
    
    def get_validation_type(self, type_: str, format_: str | None) -> str:
        if self.is_cerberus():
            return self.get_cerberus_type(type_, format_)
        else:
            return self.get_ansible_type(type_)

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
        parts = [f'[{msg.strip()}]']

        info = []
        infoable = dict(Data.only_with(item, 'name', 'parent_key', 'in', 'type', 'path', 'method'))
        
        if Validate.filled(infoable):
            for key, value in infoable.items():
                if Validate.blank(value):
                    continue
                title = str(key).title()
                info.append(f'{title}: {str(value)}')
    
        parts.append(' - '.join(info))
        raise ValueError(' '.join(parts))
    
    @staticmethod
    def docs_extract(swagger: dict, cfg: dict = {}):
        pattern_ = Data.get(cfg, 'pattern', '.*\\.\\$ref.*$')
        pattern = re.compile(pattern_)
        ret = swagger.copy()
        dotted = Data.to_dot(swagger)
        dotted_keys = list(dotted.keys())
        ref_keys = list(reversed(sorted([item for item in dotted_keys if pattern.match(item)], key=lambda s: s.count('.'))))
        ref_map = dict(reversed(sorted(dict(Data.only_with(dotted, *ref_keys, no_dot = True)).items(), key=lambda item: item[0].count('.'))))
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