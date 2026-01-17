### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, inspect, operator, pathlib, base64, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import (
    ModeMatch, ModeCompare, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Validate:
    @staticmethod
    def truthy(data: t.Any) -> bool:
        return App.to_text(data).lower() in ('y', 'yes', 'on', 'true', '1', '1.0', 'enabled')
    
    @staticmethod
    def falsy(data: t.Any) -> bool:
        return App.to_text(data).lower() in ('n', 'no', 'off', 'false', '0', '0.0', 'disabled')
    
    @staticmethod
    def __blank(data: t.Any) -> bool:
        if data == None:
            return True
        elif data in [inspect._empty, inspect.Parameter.empty]:
            return True
        elif data == App.Sentinel.VOID:
            return True
        elif isinstance(data, str) and data.strip() == '':
            return True
        elif isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)) and len(data) == 0:
            return True
        elif isinstance(data, t.Mapping) and len(data.keys()) == 0:
            return True
        elif Validate.Ansible.blank(data):
            return True
        
        return False
    
    @staticmethod
    def blank(data: t.Any, key: t.Any = App.Sentinel.UNSET) -> bool:
        if key != App.Sentinel.UNSET:
            data = App.Data.get(data, key, App.Sentinel.UNSET)
        
        return Validate.__blank(data)
    
    @staticmethod
    def filled(data: t.Any, key: t.Any = App.Sentinel.UNSET) -> bool:
        if key != App.Sentinel.UNSET:
            data = App.Data.get(data, key, App.Sentinel.UNSET)
        
        return not Validate.__blank(data)
    
    class Python:
        @staticmethod
        def module(*modules: str, **kwargs) -> bool:
            from importlib import import_module
            is_all = kwargs.pop('all', True) != False
            
            for module in modules:
                res = True
                try:
                    import_module(module)
                except ImportError:
                    res = False
                    pass

                if res and not is_all:
                    return True
                elif not res and is_all:
                    return False
                
            return True if is_all else False

    class Ansible:
        @staticmethod
        def blank(data: t.Any) -> bool:
            if not isinstance(data, (str, object, type)):
                return False

            if isinstance(data, str):
                return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
            
            if not isinstance(data, type):
                data = type(data)
            
            for entry in App.Conf.get('ansible.blanks', []):
                if data.__module__ == entry[0] and data.__name__ == entry[1]:
                    return True

            return False
        
        @staticmethod
        def intermediate_mapping(data: t.Any) -> bool:
            return App.resolve('ansible._internal._templating._jinja_bits._internal').is_intermediate_mapping(data)
        
        @staticmethod
        def intermediate_iterable(data: t.Any) -> bool:
            return App.resolve('ansible._internal._templating._jinja_bits._internal').is_intermediate_iterable(data)
        
        @staticmethod
        def trusted_template(*args, **kwargs) -> t.Any:
            return App.resolve('ansible.template.is_trusted_as_template')(*args, **kwargs)
            
        @staticmethod
        def omitted(data: t.Any) -> bool:            
            if isinstance(data, str):
                return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
            elif isinstance(data, object):
                return Validate.Data.module(data, 'ansible._internal._templating._utils') and Validate.Data.name(data, '_OmitType')

            try:
                data = str(data)
            except Exception:
                pass
            
            return isinstance(data, str) and data == '<<Omit>>'

        @staticmethod
        def undefined(data: t.Any)-> bool:
            if not Validate.Data.object(data):
                return False
            
            if Validate.Ansible.undefined_marker(data) or (Validate.Data.module(data, 'ansible.template') and Validate.Data.name(data, 'AnsibleUndefined')):
                return True
            
            return False

        @staticmethod
        def defined(data: t.Any)-> bool:
            return not Validate.Ansible.undefined(data)

        @staticmethod
        def hostvars(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible.vars.hostvars') and Validate.Data.name(data, 'HostVars')

        @staticmethod
        def hostvarsvars(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible.vars.hostvars') and Validate.Data.name(data, 'HostVarsVars')

        @staticmethod
        def lazy_container_module(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible._internal._templating._lazy_containers')

        @staticmethod
        def lazy_template_dict(data: t.Any)-> bool:
            return Validate.Ansible.lazy_container_module(data) and Validate.Data.name(data, '_AnsibleLazyTemplateDict')

        @staticmethod
        def lazy_template_list(data: t.Any)-> bool:
            return Validate.Ansible.lazy_container_module(data) and Validate.Data.name(data, '_AnsibleLazyTemplateList')

        @staticmethod
        def lazy_access_tuple(data: t.Any)-> bool:
            return Validate.Ansible.lazy_container_module(data) and Validate.Data.name(data, '_AnsibleLazyAccessTuple')

        @staticmethod
        def lazy_template(data: t.Any)-> bool:
            return Validate.Ansible.lazy_template_dict(data) or Validate.Ansible.lazy_template_list(data) or Validate.Ansible.lazy_access_tuple(data)

        @staticmethod
        def mapping(data: t.Any)-> bool:
            return Validate.Ansible.hostvars(data) or Validate.Ansible.hostvarsvars(data) or Validate.Ansible.lazy_template_dict(data)

        @staticmethod
        def marker(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible._internal._templating._jinja_common') and Validate.Data.name(data, 'Marker')

        @staticmethod
        def undefined_marker(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible._internal._templating._jinja_common') and Validate.Data.name(data, 'UndefinedMarker')

        @staticmethod
        def tagged_object(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible.module_utils._internal._datatag') and any("AnsibleTaggedObject" == cls.__name__ for cls in type(data).__mro__)

        @staticmethod
        def tagged_data(data: t.Any)-> bool:
            return Validate.Data.object(data) and Validate.Data.module(data, 'ansible.module_utils._internal._datatag')

        @staticmethod
        def tagged_date(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedDate')

        @staticmethod
        def tagged_time(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedTime')

        @staticmethod
        def tagged_datetime(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedDateTime')

        @staticmethod
        def tagged_str(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedStr')

        @staticmethod
        def tagged_int(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedInt')

        @staticmethod
        def tagged_float(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedFloat')

        @staticmethod
        def tagged_list(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedList')

        @staticmethod
        def tagged_set(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedSet')

        @staticmethod
        def tagged_tuple(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedTuple')

        @staticmethod
        def tagged_dict(data: t.Any)-> bool:
            return Validate.Ansible.tagged_data(data) and Validate.Data.name(data, '_AnsibleTaggedDict')

        @staticmethod
        def env()-> bool:
            import sys
            for mod in App.Conf.get('ansible.entrypoints', []):
                if mod in sys.modules:
                    return True
            
            return False

    class Data:
        @staticmethod
        def broken_repr(data: t.Any) -> bool:
            try:
                repr(data)
                return False
            except Exception:
                return True
        
        @staticmethod
        def eq(a: t.Any, b: t.Any, mode: str | ModeCompare = ModeCompare.STRICT) -> bool:
            mode = ModeCompare.make(mode)

            if type(a) == type(b):
                return a == b
            elif mode == ModeCompare.STRICT:
                return False
            elif mode == ModeCompare.LOOSE:
                return App.to_text(a) == App.to_text(b)
            else:
                return App.to_text(a).lower() == App.to_text(b).lower()
        
        @staticmethod
        def neq(a: t.Any, b: t.Any, mode: str | ModeCompare = ModeCompare.STRICT) -> bool:
            return not Validate.Data.eq(a, b, mode)
        
        @staticmethod
        def lt(a: t.Any, b: t.Any) -> bool:
            return operator.lt(a, b)
        
        @staticmethod
        def le(a: t.Any, b: t.Any) -> bool:
            return operator.le(a, b)
        
        @staticmethod
        def ge(a: t.Any, b: t.Any) -> bool:
            return operator.ge(a, b)
        
        @staticmethod
        def gt(a: t.Any, b: t.Any) -> bool:
            return operator.ge(a, b)
        
        @staticmethod
        def true(a: t.Any) -> bool:
            return a == True
        
        @staticmethod
        def false(a: t.Any) -> bool:
            return a == False
        
        @staticmethod
        def str_(data: t.Any)-> bool:
            return isinstance(data, str)
        
        @staticmethod
        def string(data: t.Any)-> bool:
            return Validate.Data.str_(data)

        @staticmethod
        def list_(data: t.Any)-> bool:
            return isinstance(data, list)

        @staticmethod
        def tuple_(data: t.Any)-> bool:
            return isinstance(data, tuple)

        @staticmethod
        def set_(data: t.Any)-> bool:
            return isinstance(data, set)
        
        @staticmethod
        def dict_(data: t.Any)-> bool:
            return isinstance(data, dict)

        @staticmethod
        def bool_(data: t.Any)-> bool:
            return isinstance(data, bool)

        @staticmethod
        def object(data: t.Any)-> bool:
            return isinstance(data, object)

        @staticmethod
        def int_(data: t.Any)-> bool:
            return isinstance(data, int)
        
        @staticmethod
        def integer(data: t.Any)-> bool:
            return Validate.Data.int_(data)

        @staticmethod
        def float_(data: t.Any)-> bool:
            return isinstance(data, float)

        @staticmethod
        def none(data: t.Any)-> bool:
            return data is None

        @staticmethod
        def callable_(data: t.Any)-> bool:
            return callable(data)

        @staticmethod
        def bytes_(data: t.Any)-> bool:
            return isinstance(data, bytes)

        @staticmethod
        def bytearray_(data: t.Any)-> bool:
            return isinstance(data, bytearray)
        
        @staticmethod
        def mapping(data: t.Any) -> bool:
            return isinstance(data, t.Mapping)
        
        @staticmethod
        def mutable_mapping(data: t.Any) -> bool:
            return isinstance(data, t.MutableMapping)
        
        @staticmethod
        def sequence(data, include_strings: bool = False, include_bytes = False)-> bool:
            if not Validate.Data.sequence_excluded(data, include_strings, include_bytes):
                return False
            
            return isinstance(data, t.Sequence)

        @staticmethod
        def iterable(data, include_strings: bool = False, include_bytes = False)-> bool:
            if not Validate.Data.sequence_excluded(data, include_strings, include_bytes):
                return False
            
            return isinstance(data, t.Iterable)
        
        @staticmethod
        def enumeratable(data: t.Any) -> bool:
            return not isinstance(data, (str, bytes)) and isinstance(data, t.Sequence)
        
        @staticmethod
        def sequence_excluded(data, include_strings: bool = False, include_bytes = False)-> bool:
            if not include_strings and isinstance(data, str):
                return False
            
            if not include_bytes and isinstance(data, bytes):
                return False
            
            return True

        @staticmethod
        def enumeratable_of_enumeratables(data: t.Any) -> bool:
            return Validate.Data.enumeratable(data) and all(Validate.Data.enumeratable(item) for item in data)
        
        @staticmethod
        def enumeratable_of_mappings(data: t.Any) -> bool:
            return Validate.Data.enumeratable(data) and all(Validate.Data.mapping(item) for item in data)
        
        @staticmethod
        def enumeratable_of_not_mappings(data: t.Any) -> bool:
            return Validate.Data.enumeratable(data) and all(not Validate.Data.mapping(item) for item in data)

        @staticmethod
        def mapping_of_mappings(data: t.Any)-> bool:
            return Validate.Data.mapping(data) and all(Validate.Data.mapping(item) for item in data.values())
        
        @staticmethod
        def mapping_of_enumeratables(data: t.Any)-> bool:
            return Validate.Data.mapping(data) and all(Validate.Data.enumeratable(item) for item in data.values())

        @staticmethod
        def path(data: t.Any)-> bool:
            return isinstance(data, pathlib.Path)
        
        @staticmethod
        def class_(data: t.Any) -> bool:
            return inspect.isclass(data)

        @staticmethod
        def exception(data: t.Any)-> bool:
            return isinstance(data, BaseException) or (isinstance(data, type) and issubclass(data, BaseException))

        @staticmethod
        def http_error(data: t.Any)-> bool:
            import urllib.error
            return isinstance(data, urllib.error.HTTPError)

        @staticmethod
        def http_response(data: t.Any)-> bool:
            import http.client
            return isinstance(data, http.client.HTTPResponse)

        @staticmethod
        def name(data: t.Any, *of: str) -> bool:
            for type_ in of:
                if type(data).__name__.lower() == type_.lower():
                    return True
            
            return False

        @staticmethod
        def attr(data: t.Any, *of: str, **kwargs) -> bool:
            
            unset = set(App.to_enumeratable(kwargs.pop('unset', [])) + [App.Sentinel.UNSET])
            
            is_all = kwargs.pop('all', False) == True
            for attr in set(of):
                res = hasattr(data, attr) and not getattr(data, attr, App.Sentinel.UNSET) in unset

                if res and not is_all:
                    return True
                elif not res and is_all:
                    return False
                
            return True if is_all else False

        @staticmethod
        def python_native(data: t.Any) -> t.Optional[bool]:
            if not isinstance(data, type):
                data = type(data)
            
            module = None
            
            try:
                module = data.__module__
            except Exception:
                pass
            
            if module == None:
                return None
            
            return module in ['builtins', 'typing', 'typing_extensions', 'dataclasses']

        @staticmethod
        def of(data: t.Any, check: str)-> bool:
            import re
            req = (re
                .sub(r'\_+', '_', re.sub(r'\-+', '-', check.lower()))
                .replace('-', '_')
                .strip('_')
                .replace('_', '')
            )

            match req:
                case 'any':
                    return True
                case 'list':
                    return Validate.Data.list_(data)
                case 'tuple':
                    return Validate.Data.tuple_(data)
                case 'dict':
                    return Validate.Data.dict_(data)
                case 'str' | 'string':
                    return Validate.Data.str_(data)
                case 'int' | 'integer':
                    return Validate.Data.int_(data)
                case 'float':
                    return Validate.Data.float_(data)
                case 'bool' | 'boolean':
                    return Validate.Data.bool_(data)
                case 'none':
                    return Validate.Data.none(data)
                case 'sequence':
                    return Validate.Data.sequence(data)
                case 'iterable':
                    return Validate.Data.iterable(data)
                case 'mapping':
                    return Validate.Data.mapping(data)
                case 'enumeratable':
                    return Validate.Data.enumeratable(data)
                case 'callable':
                    return Validate.Data.callable_(data)
                case 'bytes' | 'byte':
                    return Validate.Data.bytes_(data)
                case 'bytearray' | 'bytesarray':
                    return Validate.Data.bytearray_(data)
                case 'enumeratableofenumeratables' | 'enumeratableenumeratables':
                    return Validate.Data.enumeratable_of_enumeratables(data)
                case 'enumeratableofmappings' | 'enumeratablemappings':
                    return Validate.Data.enumeratable_of_mappings(data)
                case 'mappingofmappings' | 'mappingmappings':
                    return Validate.Data.mapping_of_mappings(data)
                case 'mappingofenumeratables' | 'mappingenumeratables':
                    return Validate.Data.mapping_of_enumeratables(data)
                case _:
                    if type(data).__name__ in [check, req]:
                        return True
                    
                    raise ValueError(f"require, {check} [{req}] is not a valid type to check.")
        
        @staticmethod
        def is_(data: t.Any, *args: str) -> bool:
            for arg in args:
                if Validate.Data.of(data, arg):
                    return True
            
            return False

        @staticmethod
        def blank_(data: t.Any, **kwargs) -> bool:
            if data == None:
                return True
            elif data in [inspect._empty, inspect.Parameter.empty]:
                return True
            elif data == App.Sentinel.UNSET:
                return True
            elif isinstance(data, str) and data.strip() == '':
                return True
            elif isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)) and len(data) == 0:
                return True
            elif isinstance(data, t.Mapping) and len(data.keys()) == 0:
                return True
            elif Validate.Ansible.undefined(data):
                return True
            elif Validate.Ansible.omitted(data):
                return True
            
            return False

        @staticmethod
        def blank(data: t.Any, **kwargs)-> bool:
            type_ = str(kwargs.pop('type', ''))
            return Validate.Data.blank_(data) and (Validate.Data.blank_(type_, **kwargs) or Validate.Data.of(data, type_))

        @staticmethod
        def filled(data: t.Any, **kwargs)-> bool:
            type_ = str(kwargs.pop('type', ''))
            return not Validate.Data.blank_(data, **kwargs) and (Validate.Data.blank_(type_, **kwargs) or Validate.Data.of(data, type_))

        @staticmethod
        def copyable(data):
            import copy
            try:
                copy.copy(data)
                return True
            except Exception:
                return False

        @staticmethod
        def deepcopyable(data):
            import copy
            try:
                copy.deepcopy(data)
                return True
            except Exception:
                return False

        @staticmethod
        def hashable(data: t.Any)-> bool:
            try:
                hash(data)
                return True
            except TypeError:
                return False
        
        @staticmethod
        def __ret_parsable(
            data: t.Any, 
            type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
        ) -> bool:
            return Validate.Data.is_(data, *['mapping', 'enumeratable'] if type_ == 'any' else type_)

        @staticmethod
        def json(
            data: t.Any, 
            type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
        ) -> bool:
            if not Validate.Data.string(data):
                return False
            
            from json import loads
            try:
                parsed = loads(data)
            except (Exception):
                return False
            
            return Validate.Data.__ret_parsable(parsed, type_)

        @staticmethod
        def yaml(
            data: t.Any, 
            type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
        )-> bool:
            if not Validate.Data.string(data):
                return False
            
            from yaml import safe_load, safe_dump
            try:
                parsed = safe_load(data)
            except (Exception):
                return False
            
            return Validate.Data.__ret_parsable(parsed, type_)

        @staticmethod
        def lua(
            data: t.Any, 
            type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
        ) -> bool:
            if not Validate.Data.string(data):
                return False
            
            from luadata import unserialize
            try:
                parsed = unserialize(data)
            except (Exception):
                return False
            
            return Validate.Data.__ret_parsable(parsed, type_)

        @staticmethod
        def toml(
            data: t.Any, 
            type_: t.Literal['any', 'mapping', 'enumeratable'] = 'any'
        ) -> bool:
            if not Validate.Data.string(data):
                return False
            
            from tomlkit import parse
            try:
                parsed = parse(data)
            except (Exception):
                return False
            
            return Validate.Data.__ret_parsable(parsed, type_)
        
        @staticmethod
        def base64(data: t.Any) -> bool:
            if not isinstance(data, str) or not data:
                return False
            
            try:
                bytes_ = data.encode('ascii')
                decoded = base64.b64decode(bytes_, validate=True)
                re_encoded = base64.b64encode(decoded)
                return re_encoded == bytes_
            except Exception:
                return False
        
        @staticmethod
        def parsable(
            data: t.Any, 
            of: t.Literal['any', 'json', 'yaml', 'lua', 'toml'] = 'any'
        ) -> bool:
            if not Validate.Data.string(data):
                return False
            
            if of in ['any', 'json'] and Validate.Data.json(data):
                return True
            elif of in ['any', 'yaml'] and Validate.Data.yaml(data):
                return True
            elif of in ['any', 'lua'] and Validate.Data.lua(data):
                return True
            elif of in ['any', 'toml'] and Validate.Data.toml(data):
                return True

            return False

        @staticmethod
        def int_even(data: int)-> bool:
            return data % 2 == 0

        @staticmethod
        def int_odd(data: int)-> bool:
            return not Validate.Data.int_even(data)
        
        # @staticmethod
        # def contains_new(
        #     data: t.Any,
        #     *args: t.Any,
        #     lookup: str | ModeLookup = ModeLookup.VALUE,
        #     match: str | ModeMatch = ModeMatch.ANY,
        #     **kwargs
        # ) -> bool:
        #     if len(args) == 0:
        #         raise ValueError('Empty contains search arguments provided')
            
        #     lookup = ModeLookup.make(lookup)
        #     match = ModeMatch.make(match)

        #     for needle_ in args:
        #         if lookup == ModeLookup.VALUE:
        #             res = needle_ in data
        #         else:
        #             if 
                        
                    
        #         res = match.early(res)
        #         if res != None:
        #             return res
                
        #     return match.final()

        # @staticmethod
        # def contains(
        #     data: str | ENUMERATABLE[t.Any] | t.Mapping[t.Any, t.Any],
        #     *args: t.Any,
        #     **kwargs
        # ) -> bool:
        #     is_all = kwargs.pop('all', False) == True
        #     is_no_dot = kwargs.pop('no_dot', True) == False
        #     is_value = kwargs.pop('value', False) == True
        #     is_index = kwargs.pop('index', False) == True

        #     for needle_ in args:
        #         if isinstance(data, str):
        #             res = to_text(needle_) in data
        #         elif isinstance(data, (set, list, tuple, frozenset)):
        #             if is_index:
        #                 needle_ = to_text(needle_)
        #                 if '.' in needle_:
        #                     res = App.Pydash.has(data, needle_)
        #                 else:
        #                     res = int(needle_) in range(0, len(data))
        #             else:
        #                 res = needle_ in data
        #         elif isinstance(data, t.Mapping):
        #             if is_value:
        #                 res = needle_ in data.values()
        #             elif is_no_dot:
        #                 res = needle_ in data
        #             else:
        #                 res = App.Pydash.has(data, needle_)

        #         if res and not is_all:
        #             return True
        #         elif not res and is_all:
        #             return False
                
        #     return True if is_all else False
        
        @staticmethod
        def has_method(data: t.Any, method: str) -> bool:
            return Validate.Data.filled(data) and Validate.Data.filled(method) and hasattr(data, method) and callable(getattr(data, method))
        
        @staticmethod
        def hmac_matches(hash_a, hash_b) -> bool:
            import hmac
            return hmac.compare_digest(hash_a, hash_b)

        @staticmethod
        def host_matches_host_hash(hmac_key: str, hmac_hash: str, *args: str)-> bool:
            import hmac, hashlib, base64
            for host in args:
                computed_hash = hmac.new(base64.b64decode(hmac_key), to_bytes(host), hashlib.sha1).digest() #type: ignore
                if hmac.compare_digest(computed_hash, base64.b64decode(hmac_hash)):
                    return True
            
            return False
        
        @staticmethod
        def item_exec(data: t.Mapping)-> bool:
            return not App.truthy(App.Pydash.get(data, '_skip', False)) and not App.falsy(App.Pydash.get(data, '_keep', True))
        
        @staticmethod
        def require_mutable_mappings(a, b):
            if not (isinstance(a, t.MutableMapping) and isinstance(b, t.MutableMapping)):
                from json import loads

                myvars = []
                for x in [a, b]:
                    try:
                        myvars.append(loads(x))
                    except Exception:
                        myvars.append(App.to_text(x))
                
                raise ValueError("failed to combine variables, expected dicts but got a '{0}' and a '{1}': \n{2}\n{3}".format(
                    a.__class__.__name__, b.__class__.__name__, myvars[0], myvars[1])
                )
        
        @staticmethod
        def module(data: t.Any, *args: str) -> bool:
            return type(data).__module__ in args
        
        class Str:
            @staticmethod
            def wrapped(data: str, wrapper: str) -> bool:
                return data.startswith(wrapper) and data.endswith(wrapper)

            @staticmethod
            def starts(data: str, *args: str) -> bool:
                if Validate.Data.blank(args):
                    return False
                
                for needle in args:
                    if data.startswith(needle):
                        return True
                
                return False

            @staticmethod
            def ends(data: str, *args: str) -> bool:
                if Validate.Data.blank(args):
                    return False
                
                for needle in args:
                    if data.endswith(needle):
                        return True
                
                return False

            @staticmethod
            def int_(data: t.Any) -> bool:
                if not Validate.Data.string(data):
                    return False
                
                import re
                return re.match(r"^[-]?[0-9]+$", data) != None

            @staticmethod
            def contains_non_alphanum(data: str)-> bool:
                import re
                return re.search(r'[^A-Za-z0-9]', data) != None

            @staticmethod
            def matches(
                data: str | list[str] | set[str] | tuple[str] | tuple[str, ...], 
                patterns: str | list[str] | set[str] | tuple[str] | tuple[str, ...], 
                **kwargs
            ) -> bool:
                return Validate.Data.filled(App.Str.matches(data, patterns, **kwargs))

    class Fs:
        @staticmethod
        def path_exists(path: pathlib.Path | str, **kwargs)-> bool:
            return pathlib.Path(path).exists(**kwargs)

        @staticmethod
        def file_exists(path: pathlib.Path | str, **kwargs)-> bool:
            path = pathlib.Path(path)
            return path.exists(**kwargs) and path.is_file(**kwargs)

        @staticmethod
        def dir_exists(path: pathlib.Path | str, **kwargs)-> bool:
            path = pathlib.Path(path)
            return path.exists(**kwargs) and path.is_dir(**kwargs)
        
        @staticmethod
        def readable(path: pathlib.Path | str, **kwargs)-> bool:
            import os
            path = pathlib.Path(path)
            return path.exists(**kwargs) and os.access(path, os.R_OK)
        
        @staticmethod
        def writable(path: pathlib.Path | str, **kwargs)-> bool:
            import os
            path = pathlib.Path(path)
            return path.exists(**kwargs) and os.access(path, os.W_OK)

    class Net:
        class IP:
            @staticmethod
            def __ip(
                data: ipaddress._BaseAddress | ipaddress._BaseNetwork,
                version: IPVersion | int | str, 
                scope: IPScope | str,
            ) -> bool:
                version = IPVersion.make(version)
                scope = IPScope.make(scope)
                ret = [True]

                if version != IPVersion.ANY:
                    ret.append(data.version == version.value)
                
                if scope == IPScope.PRIVATE:
                    ret.append(data.is_private) #type: ignore
                elif scope == IPScope.GLOBAL:
                    ret.append(data.is_global) #type: ignore
                
                return all(ret)

            @staticmethod
            def address(
                data: t.Any,
                version: IPVersion | int | str, 
                scope: IPScope | str, 
            ) -> bool:
                

                try:
                    data = App.Convert.To.Net.IP.address(data)
                except Exception:
                    return False
                
                return Validate.Net.IP.__ip(data, version, scope)
            
            @staticmethod
            def network(
                data: t.Any,
                version: IPVersion | int | str, 
                scope: IPScope | str, 
            ) -> bool:
                

                try:
                    data = App.Convert.To.Net.IP.network(data)
                except Exception:
                    return False
                
                return Validate.Net.IP.__ip(data, version, scope)
        
            @staticmethod
            def ip(
                data: t.Any,
                version: IPVersion | int | str, 
                format: IPForm | str,
                scope: IPScope | str, 
            ) -> bool:
                ret = False
                
                if format in [IPForm.ADDRESS, IPForm.ANY]:
                    ret = Validate.Net.IP.address(data, version, scope)
                    
                if ret == False and format in [IPForm.NETWORK, IPForm.ANY]:
                    ret = Validate.Net.IP.network(data, version, scope)

                return ret                

            @staticmethod
            def subnet_of(network_a: t.Any, network_b: t.Any) -> bool:
                try:
                    network_a = App.Convert.To.Net.IP.network(network_a)
                except Exception:
                    return False
                
                try:
                    network_b = App.Convert.To.Net.IP.network(network_b)
                except Exception:
                    return False

                if network_a.version != network_b.version:
                    return False

                try:
                    return (
                        network_b.network_address <= network_a.network_address
                        and network_b.broadcast_address >= network_a.broadcast_address
                    )
                except Exception:
                    return False

            @staticmethod
            def supernet_of(network_a: t.Any, network_b: t.Any) -> bool:
                return Validate.Net.IP.subnet_of(network_b, network_a)
    
    class Callable:
        @staticmethod
        def coroutine(data: t.Callable) -> bool:
            return asyncio.iscoroutinefunction(data)
        
        @staticmethod
        def parameter(data: t.Any) -> bool:
            return isinstance(data, inspect.Parameter)

        @staticmethod
        def parameter_has(data: inspect.Parameter, *of: str, **kwargs) -> bool:
            if Validate.Data.blank(data):
                return False
            
            is_all = kwargs.pop('all', False) == True
            for attr in set(of):
                res = hasattr(data, attr) and getattr(data, attr, App.Sentinel.UNSET) != App.Sentinel.UNSET

                if res and not is_all:
                    return True
                elif not res and is_all:
                    return False
                
            return True if is_all else False
        
        @staticmethod
        def asyncio_loop_running() -> bool:
            try:
                return asyncio.get_running_loop().is_running()
            except Exception:
                return False
        
        class Called:
            @staticmethod
            def by(origin: str, by: str, container: t.Optional[object] = None, **kwargs) -> bool:
                ensure_hierarchy = kwargs.pop('ensure_hierarchy', False) == True
                if ensure_hierarchy and not container:
                    raise ValueError('Container is required to ensure hierarchy')
                
                frame = App.Convert.To.Callable.caller_frame_owner(origin, **kwargs)
                
                if not frame:
                    return False

                caller_name = frame.f_code.co_name
                if caller_name != by:
                    return False
                elif ensure_hierarchy:
                    return Validate.Callable.Called.within_hierarchy(container, origin, frame, **kwargs)
                else:
                    return True

            @staticmethod
            def within_hierarchy(
                container: object, 
                origin: str, 
                frame: t.Optional[tt.FrameType] = None,
                **kwargs,
            ) -> bool:
                frame = frame or App.Convert.To.Callable.caller_frame_owner(origin, **kwargs)
                
                if not frame:
                    return False
                
                caller_self = frame.f_locals.get('self')
                caller_cls_id = id(caller_self.__class__) if caller_self else None
                owner = App.Pydash.get(container, '__metadata__.owner', App.Sentinel.UNSET)
                if caller_cls_id and owner:
                    return True

                mros = tuple([item for item in type(container).__mro__ if not Validate.Data.python_native(item)])
                # if caller_self:
                #     dump_({
                #         'container': container.__class__.__name__,
                #         'container.owner': App.Pydash.get(container, '__metadata__.owner', App.Sentinel.UNSET),
                #         'caller_self': caller_self.__class__.__name__,
                #         'caller_id': id(caller_self),
                #         'caller_cls_id': id(caller_self.__class__),
                #     })
                if caller_self and caller_self.__class__ in mros:
                    return True

                caller_code = frame.f_code
                caller_name = caller_code.co_name

                for cls in mros:
                    indirect = cls.__dict__.get(caller_name)
                    if indirect and getattr(indirect, '__code__', None) == caller_code:
                        return True
                
                return False

    class Regex:
        @staticmethod
        def ip(
            data: str,
            version: t.Literal[4, 6, 46] = 46, 
            format: t.Literal['address', 'network', ''] = '',
        ) -> bool:
            if Validate.Data.blank(data):
                return False
            
            suffix = f'_{format}' if Validate.Data.filled(format) else ''
            keys = [f'v4{suffix}', f'v6{suffix}'] if version == 46 else [f'v{str(version)}{suffix}']
            
            for key_ in keys:
                if bool(App.Conf.get(f'regex.net.ip.{key_}').match(data)):
                    return True
                
            return False
    
    # @staticmethod
    # @functools.cache
    # def Jinja() -> dict[str, t.Callable]:
    #     return {
    #         'blank': Validate.Data.blank,
    #         'filled': Validate.Data.filled,
    #         'truthy': Validate.Data.truthy,
    #         'falsy': Validate.Data.falsy,
    #         'omitted': Validate.Ansible.omitted,
    #         'type': Validate.Data.is_,
    #         'module': Validate.Data.module,
    #         'item_exec': Validate.Data.item_exec,
    #         'contains': Validate.Data.contains,
    #         'fs_path_exists': Validate.Fs.path_exists,
    #         'fs_file_exists': Validate.Fs.file_exists,
    #         'fs_dir_exists': Validate.Fs.dir_exists,
    #         'str_starts': App.Validate.Data.Str.starts,
    #         'str_ends': App.Validate.Data.Str.ends,
    #         'str_matches': App.Validate.Data.Str.matches,
    #         '==': operator.eq,
    #     }