import itertools
from typing import Any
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
    
    def _resolve_docs(self) -> None:
        for path, methods in (self.swagger('paths', {})).items():
            for method, op in methods.items():
                # self._set_op(path, method, '_meta.summary', Data.get(op, 'summary'))
                # self._set_op(path, method, '_meta.description', Data.get(op, 'description'))
                # self._set_op(path, method, '_meta.id', Data.get(op, 'operationId'))
                # self._set_op(path, method, '_meta.tags', Data.get(op, 'tags'))
                # self._set_op(path, method, '_meta.security', Data.get(op, 'security', self.swagger('security', [])))
                params = Data.get(op, 'parameters', [])
                for param in params:
                    self._resolve_schema_item(path, method, param.copy())
    
    def _resolve_schema_item(self, path: str, method: str, entry: dict, parent_key: str = '') -> None:
        pprint(entry)
        type_ = entry.get('type', '')
        format_ = entry.get('format', '')
        props_ = entry.get('properties', {})
        items_ = entry.get('items', {})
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
            self._error_value('Type could not be resolved', path, method, parent_key)
        
        type_ = self.get_validation_type(type_, format_)

        if (type_ == 'list' and Validate.blank(items_)) or (type_ == 'dict' and Validate.blank(props_)):
            self._error_value(f'Schema does not have children', path, method, parent_key, type_)      

        if Validate.blank(entry.get('in', '')) and Validate.blank(parent_key):
            self._error_value('Invalid place (in) value', path, method, parent_key, type_)
        elif Validate.blank(parent_key):
            in_ = entry.get('in', '')
        else:
            in_ = Str.before(parent_key, '.')

        if Validate.blank(entry.get('name', '')) and Validate.blank(parent_key):
            self._error_value('Invalid key segment structure', path, method, parent_key, type_, in_)
        
        parent = {}
        parent_type = ''
        if Validate.blank(parent_key):
            if self.op(path, method, '_meta.prepared') != True:
                self._prepare_op(path, method)
            elif self.has_op(path, method, 'default'):
                self._forget_op(path, method, 'default')

            key_parts = [in_, 'schema', entry.get('name', '')]
        else:
            parent = self.op(path, method, parent_key, {})
            parent_type = Data.get(parent, 'type', '')
            
            if Validate.blank(parent):
                self._error_value('Parent could not be resolved', path, method, parent_key, in_, type_)
            elif Validate.blank(parent_type):
                self._error_value('Parent type is blank', path, method, parent_key, in_, type_)
            elif parent_type not in ['list', 'dict']:
                self._error_value('Invalid parent type', path, method, parent_key, in_, type_)
            elif parent_type == 'dict' and Validate.blank(entry.get('name', '')):
                self._error_value('Invalid name value', path, method, parent_key, in_, type_)

            key_parts = [parent_key, 'schema']

            if parent_type == 'dict':
                key_parts.append(entry.get('name', ''))

        key_ = '.'.join(key_parts)

        name_ = entry.get('name', '')
        required_ = entry.get('required', False)
        default_ = entry.get('default', '')
        enum_ = entry.get('enum', {})
        
        self._set_op(path, method, f'{key_}.type', type_)
        
        if Validate.is_bool(required_):
            if parent_type == 'dict' and Validate.filled(name_):
                parent_required = Data.get(parent, '_meta.required', [])
                if name_ in parent_required:
                    required_ = True

            self._set_op(path, method, f'{key_}.required', required_)
        else:
            self._set_op(path, method, f'{key_}._meta.required', required_)
        
        self._set_op(path, method, f'{key_}.default', default_)
        # self._set_op(path, method, f'{key_}._meta.title', entry.get('title'))
        # self._set_op(path, method, f'{key_}._meta.description', entry.get('description'))
        # self._set_op(path, method, f'{key_}._meta.summary', entry.get('summary'))
        # self._set_op(path, method, f'{key_}._meta.externalDocs.url', Data.get(entry, 'externalDocs.url'))
        # self._set_op(path, method, f'{key_}._meta.title', entry.get('title'))


        if type_ not in ['list', 'dict']:
            if Validate.filled(enum_):
                self._set_op(path, method, f'{key_}.allowed', Filter.to_iterable(enum_))

            return

        children_ = items_ if type_ == 'list' else props_

        for entry_key, entry_val in children_.items():
            is_ref = entry_key == '$ref'
            if is_ref:
                if is_ref and Validate.blank(self.resolve_ref(entry_val, {})):
                    entry_type = 'Item' if type_ == 'list' else 'Property'
                    self._error_value(f'{entry_type} reference [{entry_val}] could not be resolved', path, method, parent_key, in_, type_, key_)
                child_entry = self.resolve_ref(entry_val, {}).copy()
            elif Validate.is_dict(entry_val):
                child_entry = entry_val.copy()
            else:
                child_entry = {entry_key: entry_val}
            
            if 'name' not in child_entry:
                child_entry['name'] = entry_key

            # child_entry = self.resolve_ref(entry_val, {}).copy() if is_ref else {entry_key: entry_val}
            
            # if not is_ref and 'name' not in child_entry:
            #     child_entry['name'] = entry_key

            self._resolve_schema_item(path, method, child_entry, key_)
            # children_key = f'{key_}._meta.children.{type_}'
            # children = self.op(path, method, children_key, [])
            # children.append({'parent_key': key_, 'key': self.get_schema_item_op_key(path, method, in_, child_entry, key_), 'entry': child_entry})
            # self._set_op(path, method, children_key, children)

        # key_ = self.get_schema_item_op_key(in_, name_, 0, parents)

        # name_ = entry.get('name', '')
        

        # if Validate.blank(name_):
        #     pprint(self.meta(), expand_all=True)
        #     self._error_value('Invalid name value', path, method, name_, in_, type_, parents)

        # if Validate.filled(parents):
        #     # if Validate.blank(name_):
        #     #     parent_key = key_
        #     #     parent = self.op(path, method, parent_key, {})
        #     #     pprint(parent_key)
        #     #     pprint(parent)
        #     #     pprint(self.meta(), expand_all=True)
        #     #     if parent['type'] == 'list':
        #     #         key_ += '.schema'
        #     #     else:
        #     #         self._error_value('Invalid name value', path, method, schema_type, name_, in_, type_, parents)
        #     # else:
        #     #     parent_key = self.get_schema_item_op_key(in_, name_, -1, parents)
        #     #     parent = self.op(path, method, parent_key, {})

        #     parent_key = self.get_schema_item_op_key(in_, name_, -1, parents)
        #     parent = self.op(path, method, parent_key, {})
        #     if Validate.blank(parent):
        #         self._error_value('Parent could not be resolved', path, method, schema_type, name_, in_, type_, parents)
            
        #     # if Validate.blank(parent_type):
        #     #     parent_type = 'dict'
        #     #     self._set_op(path, method, f'{parent_key}.type', parent_type)

        #     # if required_ and nested_ and parent_required == False:
        #     #     parent_required = True
        #     #     self._set_op(path, method, 'required', parent_required)
        # else:
        #     master_type = self.op(path, method, f'{in_}.type')
        #     if Validate.blank(master_type):
        #         master_type = 'dict'
        #         self._set_op(path, method, f'{in_}.type', master_type)
            
        #     master_required = self.op(path, method, f'{in_}.required')
        #     if (required_ and master_required == False) or Validate.blank(master_required):
        #         master_required = required_
        #         self._set_op(path, method, f'{in_}.required', master_required)
            
        #     if master_required and self.has_op(path, method, f'{in_}.default'):
        #         self._forget_op(path, method, f'{in_}.default')
        #     elif not master_required and not self.has_op(path, method, f'{in_}.default'):
        #         self._set_op(path, method, f'{in_}.default', {}, filled = False)

        #     parent_key = ''
        #     parent = {}



        # if type_ not in ['list', 'dict']:
        #     if Validate.filled(enum_):
        #         self._set_op(path, method, f'{key_}.allowed', Filter.to_iterable(enum_))

        #     return
        
        # parents_next_ = parents.copy()
        # parents_next_.append(name_)
        # children_ = items_ if type_ == 'list' else props_

        # for entry_key, entry_val in children_.items():
        #     is_ref = entry_key == '$ref'
        #     entry_ref = self.resolve_ref(entry_val, {}).copy() if is_ref else entry_val.copy()
            
        #     if is_ref and Validate.blank(entry_ref):
        #         entry_type = 'Item' if type_ == 'list' else 'Property'
        #         self._error_value(f'{entry_type} reference [{entry_val}] could not be resolved', path, method, schema_type, name_, in_, type_, parents)
            
        #     if not is_ref and 'name' not in entry_ref:
        #         entry_ref['name'] = entry_key

        #     if 'in' not in entry_ref:
        #         entry_ref['in'] = in_

        #     # self._set_meta('last_child', entry_ref)
        #     # self._set_meta('last_child_next_parents', parents_next_)
        #     self._resolve_schema_item(path, method, entry_ref, schema_type, parents_next_)

        # if Validate.filled(items_):
        #     self._set_op(path, method, f'{key_}._meta.items', items_)
        
        # if Validate.filled(props_):
        #     self._set_op(path, method, f'{key_}._meta.props', props_)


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
    
    def _prepare_op(self, path: str, method: str) -> None:
        for segment in self.conf('segments.keys', []):
            for default_key, default_val in self.conf('segments.defaults', {}).items():
                key = f'{segment}.{default_key}'
                if not self.has_op(path, method, key):
                    self._set_op(path, method, key, default_val, filled = False)
            
            self._set_op(path, method, f'{segment}._meta.prepared', True)
    
    def resolve_ref(self, ref, default = {}) -> Any:
        ref = Str.replace(Str.chop_start(ref, '#/'), '/', '.')
        return self.swagger(ref, default)
    
    def is_ansible(self):
        return self.cfg('ansible', False) == True
    
    def get_validation_type(self, type_: str, format_: str | None) -> str:
        if self.is_ansible():
            return self.get_ansible_type(type_)
        else:
            return self.get_cerberus_type(type_, format_)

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
    
    def get_schema_item_op_key(self, path: str, method: str, in_: str, entry: dict, parent_key: str = '') -> str:
        if Validate.blank(parent_key):
            if self.op(path, method, '_meta.prepared') != True:
                self._prepare_op(path, method)
            elif self.has_op(path, method, 'default'):
                self._forget_op(path, method, 'default')

            key_parts = [in_, 'schema', entry.get('name', '')]
        else:
            parent = self.op(path, method, parent_key, {})
            parent_type = Data.get(parent, 'type', '')

            key_parts = [parent_key, 'schema']

            if parent_type == 'dict':
                key_parts.append(entry.get('name', ''))

        return '.'.join(key_parts)

    def get_op_key(self, in_: str, segments: list[str | int] = []) -> str:
        parts = [in_, 'schema']
        
        if Validate.filled(segments):
            parts.extend(Str.to_str(segments))
        
        return '.'.join(parts)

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