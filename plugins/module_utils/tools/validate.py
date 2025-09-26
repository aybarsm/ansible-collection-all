from typing import Any, overload, Union
import re, json, yaml
from collections.abc import Sequence, Mapping, MutableMapping
from pathlib import Path

class Validate:
    @staticmethod
    def is_string(data):
        return isinstance(data, str)

    @staticmethod
    def is_list(data):
        return isinstance(data, list)
    
    @staticmethod
    def is_tuple(data):
        return isinstance(data, tuple)
    
    @staticmethod
    def is_iterable(data: Any, **kwargs) -> bool:
        return Validate.is_sequence(data, **kwargs)
    
    @staticmethod
    def is_dict(data):
        return isinstance(data, dict)
    
    @staticmethod
    def is_bool(data):
        return isinstance(data, bool)
    
    @staticmethod
    def is_object(data):
        return isinstance(data, object)
    
    @staticmethod
    def is_omitted(data):
        return Validate.is_string(data) and str(data).startswith('__omit_place_holder__')
    
    @staticmethod
    def is_defined(data):
        return not Validate.is_undefined(data)
    
    @staticmethod
    def is_undefined(data):
        return Validate.is_object(data) and type(data).__name__.startswith('AnsibleUndefined')
    
    @staticmethod
    def is_hostvars(data):
        return Validate.is_object(data) and type(data).__name__ == 'HostVars'
    
    @staticmethod
    def is_hostvarsvars(data):
        return Validate.is_object(data) and type(data).__name__ == 'HostVarsVars'
    
    @staticmethod
    def is_lazytemplatedict(data):
        return Validate.is_object(data) and type(data).__name__ == '_AnsibleLazyTemplateDict'
    
    @staticmethod
    def is_ansible_mapping(data):
        return Validate.is_hostvars(data) or Validate.is_hostvarsvars(data) or Validate.is_lazytemplatedict(data)
    
    @staticmethod
    def is_int(data):
        return isinstance(data, int)

    @staticmethod
    def is_float(data):
        return isinstance(data, float)
    
    @staticmethod
    def is_none(data):
        return data is None
    
    @staticmethod
    def is_callable(data):
        return callable(data)
    
    @staticmethod
    def is_bytes(data):
        return isinstance(data, bytes)
    
    @staticmethod
    def is_bytearray(data):
        return isinstance(data, bytearray)
    
    @staticmethod
    def is_mapping(data):
        return isinstance(data, Mapping)
    
    @staticmethod
    def is_object_path(data):
        return isinstance(data, Path)
    
    # @staticmethod
    # def is_sequence(data, exclude_str = True, exclude_bytes = True, exclude_bytearray = True):
    #     from collections.abc import Sequence
    #     is_seq = isinstance(data, Sequence)
    #     ret = []
    #     if exclude_str:
    #         ret.append(is_seq and not Validate.is_string(data))
    #     if exclude_bytes:
    #         ret.append(is_seq and not Validate.is_bytes(data))
    #     if exclude_bytearray:
    #         ret.append(is_seq and not Validate.is_bytearray(data))
        
    #     return is_seq if Validate.blank(ret) else all(ret)

    @staticmethod
    def is_sequence(data, include_strings = False):
        if not include_strings and Validate.is_string(data):
            return False
        
        return isinstance(data, Sequence)
    
    @staticmethod
    def is_list_of_dicts(data):
        return Validate.is_list(data) and all(Validate.is_dict(item) for item in data)
    
    @staticmethod
    def is_list_of_lists(data):
        return Validate.is_list(data) and all(Validate.is_list(item) for item in data)
    
    @staticmethod
    def is_list_of_tuples(data):
        return Validate.is_list(data) and all(Validate.is_tuple(item) for item in data)
    
    @staticmethod
    def is_dict_of_lists(data):
        return Validate.is_dict(data) and all(Validate.is_list(item) for item in data.values())
    
    @staticmethod
    def is_dict_of_dicts(data):
        return Validate.is_dict(data) and all(Validate.is_dict(item) for item in data.values())
    
    @staticmethod
    def is_dict_of_iterables(data):
        return Validate.is_dict(data) and all(Validate.is_iterable(item) for item in data.values())

    @staticmethod
    def is_list_of_strings(data):
        return Validate.is_list(data) and all(Validate.is_string(item) for item in data)
    
    @staticmethod
    def is_tuple_of_strings(data):
        return Validate.is_tuple(data) and all(Validate.is_string(item) for item in data)
    
    @staticmethod
    def is_iterable_of_strings(data):
        return Validate.is_iterable(data) and all(Validate.is_string(item) for item in data)
    
    @staticmethod
    def is_iterable_of_dicts(data):
        return Validate.is_iterable(data) and all(Validate.is_dict(item) for item in data)
    
    @staticmethod
    def is_list_of_bools(data):
        return Validate.is_list(data) and all(Validate.is_bool(item) for item in data)

    @staticmethod
    def is_blank(data):
        if Validate.is_string(data) and data.strip() == '':
            return True
        elif Validate.is_sequence(data) and len(data) == 0:
            return True
        elif Validate.is_mapping(data) and len(data.keys()) == 0:
            return True
        elif data is None:
            return True
        elif Validate.is_undefined(data):
            return True
        elif Validate.is_omitted(data):
            return True
        
        return False
    @staticmethod
    def is_filled(data):
        return not Validate.is_blank(data)
    
    @staticmethod
    def blank(data):
        return Validate.is_blank(data)
    
    @staticmethod
    def filled(data):
        return Validate.is_filled(data)
    
    @staticmethod
    def contains(data, *args, **kwargs):
        is_all = kwargs.get('all', False)
        args = list(args)
        
        return all([item in data for item in args]) if is_all else any([item in data for item in args])
    
    @staticmethod
    def is_type_of(data, check):
        req = str(check).lower().replace('_', '').replace('-', '')

        match req:
            case 'list':
                return Validate.is_list(data)
            case 'tuple':
                return Validate.is_tuple(data)
            case 'dict':
                return Validate.is_dict(data)
            case 'string':
                return Validate.is_string(data)
            case 'int' | 'integer':
                return Validate.is_int(data)
            case 'float':
                return Validate.is_float(data)
            case 'bool' | 'boolean':
                return Validate.is_bool(data)
            case 'none':
                return Validate.is_none(data)
            case 'listoflists' | 'listoflist':
                return Validate.is_list_of_lists(data)
            case 'listofdicts' | 'listofdict':
                return Validate.is_list_of_dicts(data)
            case 'listofstrings' | 'listofstring':
                return Validate.is_list_of_strings(data)
            case 'iterable':
                return Validate.is_iterable(data)
            case 'iterableofstrings':
                return Validate.is_iterable_of_strings(data)
            case 'listoftuples' | 'listoftuple':
                return Validate.is_list_of_tuples(data)
            case 'listofbooleans' | 'listofboolean' | 'listofbools' | 'listofbool':
                return Validate.is_list_of_bools(data)
            case 'tupleofstrings' | 'tupleofstring':
                return Validate.is_tuple_of_strings(data)
            case 'dictoflists' | 'dictoflist':
                return Validate.is_dict_of_lists(data)
            case 'dictofdicts' | 'dictofdict':
                return Validate.is_dict_of_dicts(data)
            case 'iterableofdicts':
                return Validate.is_iterable_of_dicts(data)
            case 'dictofiterables':
                return Validate.is_dict_of_iterables(data)
            case 'callable':
                return Validate.is_callable(data)
            case _:
                raise ValueError(f"require, {req} is not a valid type to check.")
    
    @staticmethod
    def require(required, data, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter

        if not (Validate.is_string(required) or Validate.is_iterable_of_strings(required)):
            raise ValueError(f"validate.require, required must be string or iterable of strings, {type(required).__name__} given.")
        
        attr = kwargs.get('attr', '')
        fn = kwargs.get('fn', '')
        all = kwargs.get('all', False) == True

        results = []
        for req in Filter.to_iterable(required):
            results.append(Validate.is_type_of(data, req))

            if results[-1] and not all:
                break
        
        res = all(results) if all else any(results)

        if not res and Validate.filled(attr):
            msg = [
                '' if Validate.blank(fn) else f"{fn} :",
                attr,
                'must be',
                ', '.join(required),
                type(data).__name__,
                'given.'
            ]
            raise ValueError(', '.join(msg))
        
        return False
    
    @staticmethod
    def ansible(op_name, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.jinja import Jinja
        jinja = Jinja()
        return jinja.test(op_name, *args, *kwargs)
    
    @staticmethod
    def ansible_dynamic(*args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.jinja import Jinja
        jinja = Jinja()
        return jinja.test_dynamic(*args, *kwargs)

    @staticmethod
    def is_file(path):
        import os
        return os.path.isfile(path)
    
    @staticmethod
    def is_file_readable(path: Union[Path, str]) -> bool:
        import os
        path = Path(path)
        if not path.exists() or not path.is_file():
            return False

        return os.access(path, os.R_OK)
    
    @staticmethod
    def is_file_writable(path: Union[Path, str]) -> bool:
        import os
        path = Path(path)
        if not path.exists() or not path.is_file():
            return False
        
        return os.access(path, os.W_OK)
    
    @staticmethod
    def is_dir(path):
        import os
        return os.path.isdir(path)
    
    @staticmethod
    def is_dir_readable(path: Union[Path, str]) -> bool:
        import os
        path = Path(path)
        if not path.exists() or not path.is_dir():
            return False

        return os.access(path, os.R_OK)
    
    @staticmethod
    def is_dir_writable(path: Union[Path, str]) -> bool:
        import os
        path = Path(path)
        if not path.exists() or not path.is_dir():
            return False
        
        return os.access(path, os.W_OK)
    
    @staticmethod
    def path_exists(path):
        import os
        return os.path.exists(path)
    
    @staticmethod
    def file_exists(path, **kwargs):        
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        path = Helper.resolve_path(path, **kwargs)

        return Validate.path_exists(path) and Validate.is_file(path)
    
    @staticmethod
    def dir_exists(path, **kwargs):        
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        path = Helper.resolve_path(path, **kwargs)

        return Validate.path_exists(path) and Validate.is_dir(path)
    
    @staticmethod
    def is_json_string(data, type='any'):
        if not Validate.is_string(data):
            return False

        try:
            parsedData = json.loads(data)
            if type == 'object':
                return Validate.is_dict(parsedData)
            elif type == 'array':
                return Validate.is_iterable(parsedData)
            return True
        except (Exception):
            return False
    
    @staticmethod
    def is_yaml_string(data, type='any'):
        if not Validate.is_string(data):
            return False

        try:
            parsedData = yaml.safe_load(data)
            if type == 'object':
                return Validate.is_dict(parsedData)
            elif type == 'array':
                return Validate.is_iterable(parsedData)
            return Validate.is_dict(parsedData) or Validate.is_iterable(parsedData)
        except (Exception):
            return False
    
    @staticmethod
    def callable_has_args(data):        
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        Validate.require('callable', data, 'callable')
        
        return Helper.callable_args_name(data) != None

    @staticmethod
    def callable_has_kwargs(data):        
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.helper import Helper
        Validate.require('callable', data, 'callable')
        return Helper.callable_kwargs_name(data) != None
    
    @staticmethod
    def str_is_match(haystack, patterns, *args, **kwargs):
        kwargs = dict(kwargs)
        kwargs['prepare'] = True

        return Validate.str_is_regex(haystack, patterns, *args, **kwargs)

    @staticmethod
    def str_is_regex(haystack, patterns, *args, **kwargs):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
        is_cli = kwargs.get('cli', False)
        is_all = kwargs.get('all', False)
        is_escape = kwargs.get('escape', False)
        is_prepare = kwargs.get('prepare', False)

        if is_cli and Validate.is_string(patterns):
            patterns = Str.to_cli(patterns)
        
        if Validate.is_blank(patterns):
            return True

        for pattern in Filter.to_iterable(patterns):
            if is_escape:
                pattern = re.escape(pattern)
            
            if is_prepare:
                pattern = Str.wrap(pattern, '^', '$')
            
            res = re.match(rf"{pattern}", haystack)

            if not is_all and res:
                return True
            elif is_all and not res:
                return False
        
        return is_all
    
    @staticmethod
    def mutable_mappings(a, b):
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        if not (isinstance(a, MutableMapping) and isinstance(b, MutableMapping)):
            myvars = []
            for x in [a, b]:
                try:
                    myvars.append(json.dumps(x))
                except Exception:
                    myvars.append(Filter.to_native(x))
            raise ValueError("failed to combine variables, expected dicts but got a '{0}' and a '{1}': \n{2}\n{3}".format(
                a.__class__.__name__, b.__class__.__name__, myvars[0], myvars[1])
            )
    
    @staticmethod
    def str_is_int(data: str) -> bool:
        return re.match(r"^[-]?[0-9]+$", data) != None
    
    @staticmethod
    def str_is_unsigned_int(data: str) -> bool:
        return re.match(r"^[0-9]+$", data) != None
    
    @staticmethod
    def str_is_numeric(data: str) -> bool:
        return re.match(r"^[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)$", data) != None