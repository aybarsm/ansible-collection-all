import itertools
from typing import Any
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from rich.pretty import pprint

class Swagger:
    def __init__(self, swagger: dict):
        self._swagger = swagger
        self._meta = {}

        self._resolve_docs()
    
    def _resolve_docs(self) -> None:
        for path, methods in (self.swagger('paths', {})).items():
            for method, op in methods.items():
                # self._set_op(path, method, '_meta.summary', Data.get(op, 'summary'))
                # self._set_op(path, method, '_meta.description', Data.get(op, 'description'))
                # self._set_op(path, method, '_meta.id', Data.get(op, 'operationId'))
                # self._set_op(path, method, '_meta.tags', Data.get(op, 'tags'))
                self._set_op(path, method, '_meta.security', Data.get(op, 'security', self.swagger('security', [])))
                params = Data.get(op, 'parameters', [])
                for param in params:
                    self._resolve_schema_item(path, method, param.copy())
    
    def _resolve_schema_item(self, path: str, method: str, entry: dict, segments: list[str | int] = []) -> None:
        in_ = entry.get('in', '')
        name_ = entry.get('name', '')
        type_ = entry.get('type', '')

        if Validate.blank(name_):
            pprint(self.meta(), expand_all=True)
            self._error_value('Invalid name value', path, method, name_, in_, type_, parents)
        
        if Validate.blank(in_):
            self._error_value('Invalid place (in) value', path, method, name_, in_, type_, parents)
        
        format_ = entry.get('format', '')
        props_ = entry.get('properties', {})
        items_ = entry.get('items', {})
        enum_ = entry.get('enum', {})
        ref_ = entry['schema']['$ref'] if '$ref' in entry.get('schema', {}) else None
        ref_ = self.resolve_ref(ref_, {}) if ref_ else None
        
        if Validate.blank(type_):
            if Validate.filled(props_):
                type_ = 'object'
            elif Validate.filled(items_):
                type_ = 'array'
            elif Validate.filled(ref_):
                type_ = Data.get(ref_, 'type')
                format_ = Data.get(ref_, 'format')
                props_ = Data.get(ref_, 'properties')
                items_ = Data.get(ref_, 'items')
                enum_ = Data.get(ref_, 'enum')
                if Validate.blank(type_) and Validate.filled(props_):
                    type_ = 'object'
                elif Validate.blank(type_) and Validate.filled(items_):
                    type_ = 'array'
        
        if Validate.blank(type_):
            self._error_value('Type could not be resolved', path, method, schema_type, name_, in_, type_, parents)
        
        if (type_ == 'list' and Validate.blank(items_)) or (type_ == 'dict' and Validate.blank(props_)):
            self._error_value(f'Schema [{type_}] does not have children', path, method, schema_type, name_, in_, type_, parents)
        
        type_ = self.get_validation_type(type_, format_)
        required_ = entry.get('required', False)
        default_ = entry.get('default', '')
        key_ = self.get_schema_item_op_key(in_, name_, 0, parents)

        if Validate.filled(parents):
            # if Validate.blank(name_):
            #     parent_key = key_
            #     parent = self.op(path, method, parent_key, {})
            #     pprint(parent_key)
            #     pprint(parent)
            #     pprint(self.meta(), expand_all=True)
            #     if parent['type'] == 'list':
            #         key_ += '.schema'
            #     else:
            #         self._error_value('Invalid name value', path, method, schema_type, name_, in_, type_, parents)
            # else:
            #     parent_key = self.get_schema_item_op_key(in_, name_, -1, parents)
            #     parent = self.op(path, method, parent_key, {})

            parent_key = self.get_schema_item_op_key(in_, name_, -1, parents)
            parent = self.op(path, method, parent_key, {})
            if Validate.blank(parent):
                self._error_value('Parent could not be resolved', path, method, schema_type, name_, in_, type_, parents)
            
            # if Validate.blank(parent_type):
            #     parent_type = 'dict'
            #     self._set_op(path, method, f'{parent_key}.type', parent_type)

            # if required_ and nested_ and parent_required == False:
            #     parent_required = True
            #     self._set_op(path, method, 'required', parent_required)
        else:
            master_type = self.op(path, method, f'{in_}.type')
            if Validate.blank(master_type):
                master_type = 'dict'
                self._set_op(path, method, f'{in_}.type', master_type)
            
            master_required = self.op(path, method, f'{in_}.required')
            if (required_ and master_required == False) or Validate.blank(master_required):
                master_required = required_
                self._set_op(path, method, f'{in_}.required', master_required)
            
            if master_required and self.has_op(path, method, f'{in_}.default'):
                self._forget_op(path, method, f'{in_}.default')
            elif not master_required and not self.has_op(path, method, f'{in_}.default'):
                self._set_op(path, method, f'{in_}.default', {}, filled = False)

            parent_key = ''
            parent = {}

        self._set_op(path, method, f'{key_}.required', required_)
        self._set_op(path, method, f'{key_}.default', default_)
        self._set_op(path, method, f'{key_}.type', type_)
        # self._set_op(path, method, f'{key_}._meta.title', entry.get('title'))
        # self._set_op(path, method, f'{key_}._meta.description', entry.get('description'))
        # self._set_op(path, method, f'{key_}._meta.summary', entry.get('summary'))
        # self._set_op(path, method, f'{key_}._meta.externalDocs.url', Data.get(entry, 'externalDocs.url'))
        # self._set_op(path, method, f'{key_}._meta.title', entry.get('title'))

        if type_ not in ['list', 'dict']:
            if Validate.filled(enum_):
                self._set_op(path, method, f'{key_}.allowed', Filter.to_iterable(enum_))

            return
        
        parents_next_ = parents.copy()
        parents_next_.append(name_)
        children_ = items_ if type_ == 'list' else props_

        for entry_key, entry_val in children_.items():
            is_ref = entry_key == '$ref'
            entry_ref = self.resolve_ref(entry_val, {}).copy() if is_ref else entry_val.copy()
            
            if is_ref and Validate.blank(entry_ref):
                entry_type = 'Item' if type_ == 'list' else 'Property'
                self._error_value(f'{entry_type} reference [{entry_val}] could not be resolved', path, method, schema_type, name_, in_, type_, parents)
            
            if not is_ref and 'name' not in entry_ref:
                entry_ref['name'] = entry_key

            if 'in' not in entry_ref:
                entry_ref['in'] = in_

            # self._set_meta('last_child', entry_ref)
            # self._set_meta('last_child_next_parents', parents_next_)
            self._resolve_schema_item(path, method, entry_ref, schema_type, parents_next_)

        # if Validate.filled(items_):
        #     self._set_op(path, method, f'{key_}._meta.items', items_)
        
        # if Validate.filled(props_):
        #     self._set_op(path, method, f'{key_}._meta.props', props_)


    
    def _get_value(self, container, key = '', default = None) -> Any:
        return Data.get(container, key, default) if Validate.filled(key) else container

    def meta(self, key: str  = '', default: Any = None) -> Any:
        return self._get_value(self._meta, key, default)

    def swagger(self, key: str = '', default: Any = None) -> Any:
        return self._get_value(self._swagger, key, default)
    
    def _set_meta(self, key: str, value: Any) -> None:
        Data.set(self._meta, key, value)
    
    def _forget_meta(self, key: str) -> None:
        Data.forget(self._meta, key)
    
    def has_meta(self, key: str) -> bool:
        return Data.has(self._meta, key)

    def _op_key(self, path: str, method: str, key: str) -> str:
        return Str.start(key, f'ops.{path}.{method}.')
    
    def op(self, path: str, method: str, key: str = '', default: Any = None) -> Any:
        return self.meta(self._op_key(path, method, key), default)

    def _set_op(self, path: str, method: str, key: str, value: Any, filled: bool = True) -> None:
        if filled and Validate.blank(value):
            return
        
        self._set_meta(self._op_key(path, method, key), value)
    
    def _forget_op(self, path: str, method: str, key: str) -> None:
        self._forget_meta(self._op_key(path, method, key))
    
    def has_op(self, path: str, method: str, key: str) -> bool:
        return self.has_meta(self._op_key(path, method, key))
    
    def resolve_ref(self, ref, default = {}) -> Any:
        ref = Str.replace(Str.chop_start(ref, '#/'), '/', '.')
        return self.swagger(ref, default)
    
    @staticmethod
    def get_validation_type(type_: str, format_: str | None) -> str:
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
    def get_schema_item_parent_key(*parents: str | int) -> str:
        return '.'.join(list(map(lambda items: '.'.join(items), itertools.product(['schema'], Str.to_str(parents)))))

    @staticmethod
    def get_schema_item_op_key(in_: str, name_: str = '', level: int = 0, parents: list[str | int] = []) -> str:
        key_ = f'{in_}.schema'
        
        if level < 0 and Validate.filled(parents):
            parents = parents[:level]
        
        if Validate.filled(parents):
            key_ = f'{key_}.{Swagger.get_schema_item_parent_key(*parents)}'
        
        if level >= 0 and Validate.filled(name_):
            key_ = f'{key_}.{name_}'

        return key_
    
    @staticmethod
    def _error_value(msg: str, path: str, method: str, schema_type: str, name_: str = '', in_: str = '', type_: str = '', parents: list[str | int] = []) -> None:
        parts = [f'[{msg.strip()}]']

        info = [f'Schema Type: {schema_type.strip()}']

        if Validate.filled(name_):
            info.append(f'Name: {name_.strip()}')

        if Validate.filled(parents):
            info.append(f'Parents: {'.'.join(Str.to_str(parents))}')
        
        if Validate.filled(in_):
            info.append(f'In: {in_.strip()}')
        
        if Validate.filled(type_):
            info.append(f'Type: {type_.strip()}')
        
        info.extend([f'Path: {path.strip()}', f'Method: {method.upper()}'])
        parts.append(' - '.join(info))
        raise ValueError(' '.join(parts))