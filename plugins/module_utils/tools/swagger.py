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
        self._swagger = swagger
        self._meta = {'cfg': cfg}

        self._resolve_docs()
    
    # def _resolve_security_definitions(self) -> None:
    #     for sec_name, sec in (self.swagger('securityDefinitions', {})).items():
            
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
            if Validate.filled(entry['enum']):
                enum_key = 'allowed' if self.is_cerberus() else 'choices'
                self._set_op(path, method, f'{key_}.{enum_key}', Filter.to_iterable(entry['enum']))

            return

        for child_key, child_val in (entry['items'] if entry['type'] == 'list' else entry['props']).items():
            is_ref = child_key == '$ref'
            if is_ref:
                if is_ref and Validate.blank(self.resolve_ref(child_val, {})):
                    entry_type = 'Item' if entry['type'] == 'list' else 'Property'
                    self._error_value(f'{entry_type} reference [{child_val}] could not be resolved', path, method, parent_key, entry['in'], entry['type'], key_)
                child_entry = self.resolve_ref(child_val, {}).copy()
            elif Validate.is_dict(child_val):
                child_entry = child_val.copy()
            else:
                child_entry = {child_key: child_val}
            
            if 'name' not in child_entry:
                child_entry['name'] = child_key

            self._resolve_schema_item(path, method, child_entry, key_)
    
    def _prepare_schema_item(self, entry: dict, path: str = '', method: str = '', parent_key: str = '') -> dict:
        ref_ = entry['schema']['$ref'] if '$ref' in entry.get('schema', {}) else None
        ref_ = self.resolve_ref(ref_, {}) if ref_ else None
        ret = {
            'raw': entry.copy(),
            'type': entry.get('type', ''),
            'format': entry.get('format', ''),
            'in': entry.get('in', ''),
            'name': entry.get('name', ''),
            'props': entry.get('properties', {}),
            'items': entry.get('items', {}),
            'ref': ref_.copy() if ref_ else None,
            'required': entry.get('required', False),
            'default': entry.get('default', ''),
            'enum': entry.get('enum', {})
        }

        if Validate.blank(ret['type']):
            if Validate.filled(ret['props']):
                ret['type'] = 'object'
            elif Validate.filled(ret['items']):
                ret['type'] = 'array'
            elif Validate.filled(ref_):
                ret['type'] = Data.get(ref_, 'type')
                ret['format'] = Data.get(ref_, 'format')
                ret['props'] = Data.get(ref_, 'properties')
                ret['items'] = Data.get(ref_, 'items')
                ret['enum'] = Data.get(ref_, 'enum')
                if Validate.blank(ret['type']) and Validate.filled(ret['props']):
                    ret['type'] = 'object'
                elif Validate.blank(ret['type']) and Validate.filled(ret['items']):
                    ret['type'] = 'array'
        
        if Validate.blank(ret['type']):
            self._error_value('Type could not be resolved', path, method, parent_key)
        
        ret['type'] = self.get_validation_type(ret['type'], ret['format'])

        if (ret['type'] == 'list' and Validate.blank(ret['items'])) or (ret['type'] == 'dict' and Validate.blank(ret['props'])):
            self._error_value(f'Schema does not have children', path, method, parent_key, ret['type'])

        if Validate.blank(ret['type']) and Validate.blank(parent_key):
            self._error_value('Invalid place (in) value', path, method, parent_key, ret['type'])
        elif Validate.blank(ret['in']):
            ret['in'] = Str.before(parent_key, '.')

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
    
    def _is_ansible(self):
        return False
        # return self.cfg('ansible', False) == True
    
    def is_cerberus(self):
        return not self._is_ansible()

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
    def _error_value(msg: str, path: str, method: str, parent_key: str = '', type_: str = '', in_: str = '', key_: str = '') -> None:
        parts = [f'[{msg.strip()}]']

        info = []
        
        if Validate.filled(in_):
            info.append(f'In: {in_.strip()}')
        
        if Validate.filled(parent_key):
            info.append(f'Parent: {parent_key}')
        
        if Validate.filled(key_):
            info.append(f'Key: {key_}')

        if Validate.filled(type_):
            info.append(f'Type: {type_.strip()}')
        
        info.extend([f'Path: {path.strip()}', f'Method: {method.upper()}'])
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
        # ref_sources_ref_keys = [item for item in ref_sources_dotted_keys if pattern.match(item)]
        iterate_ref_keys = ref_sources_ref_keys + ([item for item in ref_keys if item not in ref_sources_ref_keys])
        # return iterate_ref_keys
        # return ref_sources_dotted
        # return Data.only_with(swagger, *ref_sources_keys)
        # return [ref_sources_keys, ref_sources_ref_keys]
    
        for ref_key in ref_sources_ref_keys:
            if ref_key not in ret:
                continue
            
            ref_source = Swagger.resolve_ref_key(dotted[ref_key])
            ref = Data.get(swagger, ref_source, {})
            
            if Validate.blank(ref):
                raise ValueError(f'Could not extract reference source {ref_key} [{ref_source}]')
            
            ref_dest = re.sub(r"\.\$ref(?!.*\.\$ref)", '', ref_key)
            Data.forget(ret, ref_key)
            Data.set(ret, ref_dest, ref.copy())
        
        return Data.only_with(ret, *ref_sources_keys)
        return ret
        return ref_sources_ref_keys
        # return ref_keys
        # refs = dict(sorted(dict(Data.only_with(dotted, *ref_keys, no_dot = True)).items(), key=lambda item: item[0].count('.')))
        prep = []
        for ref_key in ref_keys:
            ref_source = Swagger.resolve_ref_key(dotted[ref_key])
            ref = Data.get(swagger, ref_source, {})
            
            if Validate.blank(ref):
                raise ValueError(f'Could not extract reference source {ref_key} [{ref_source}]')
            
            ref_dest = re.sub(r"\.\$ref(?!.*\.\$ref)", '', ref_key)
            Data.forget(ret, ref_key)
            Data.set(ret, ref_dest, ref.copy())
            # prep.append({'src': ref_source, 'dest': ref_dest, 'item': ref.copy()})
        # return dict(ret)
        # return prep
        return ret
    
    # @staticmethod
    # def docs_extract(swagger: dict, cfg: dict = {}):
    #     extract_ = Data.get(cfg, 'extract', ['definitions', 'parameters'])
    #     pattern_ = Data.get(cfg, 'pattern', '.*\\.\\$ref.*$')
    #     ret = swagger.copy()
    #     dotted = Data.to_dot(Data.only_with(swagger, *extract_))
    #     dotted_keys = list(dotted.keys())
    #     pattern = re.compile(pattern_)
    #     ref_keys = list(reversed(sorted([item for item in dotted_keys if pattern.match(item)], key=lambda s: s.count('.'))))
    #     # return ref_keys
    #     # refs = dict(sorted(dict(Data.only_with(dotted, *ref_keys, no_dot = True)).items(), key=lambda item: item[0].count('.')))
    #     prep = []
    #     for ref_key in ref_keys:
    #         ref_source = Swagger.resolve_ref_key(dotted[ref_key])
    #         ref = Data.get(swagger, ref_source, {})
            
    #         if Validate.blank(ref):
    #             raise ValueError(f'Could not extract reference source {ref_key} [{ref_source}]')
            
    #         ref_dest = re.sub(r"\.\$ref(?!.*\.\$ref)", '', ref_key)
    #         Data.forget(ret, ref_key)
    #         Data.set(ret, ref_dest, ref.copy())
    #         # prep.append({'src': ref_source, 'dest': ref_dest, 'item': ref.copy()})
    #     # return dict(ret)
    #     # return prep
    #     return ret