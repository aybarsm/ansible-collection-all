### BEGIN: Imports
import typing as t
import re, inspect
import copy, pydash, xxhash
from ansible_collections.aybarsm.all.plugins.module_utils._app.types import (
    PositiveInt
)
from ansible_collections.aybarsm.all.plugins.module_utils._app.constants import Sentinel, CONF
from ansible_collections.aybarsm.all.plugins.module_utils._enum.mode import ModeEnumeratableMerge
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Utils:
    @staticmethod
    def data_combine_by(
        data: t.Sequence[t.Mapping[t.Any, t.Any]],
        by: str | t.Sequence[str], 
        **kwargs
    ) -> list[t.Mapping[t.Any, t.Any]]:
        hash_ = {}

        for item in data:
            item_hash = Utils.data_hash_by(item, by)

            if item_hash not in hash_:
                hash_[item_hash] = []
            
            hash_[item_hash].append(item)
        
        return [items_[0] if len(items_) == 1 else Utils.data_combine(*items_, **kwargs) for items_ in hash_.values()]
    
    @staticmethod
    def to_xxhash(data: t.Any) -> str:
        return xxhash.xxh128_hexdigest(Utils.to_text(data))
    
    @staticmethod
    def data_hash_by(data: t.Mapping, by: str | t.Sequence[str]) -> str:
        by = Utils.to_enumeratable(by)
        hash_ = {}
        
        for attr in list(set(list(by))):
            hash_[attr] = Utils.to_text(pydash.get(data, attr, Sentinel.UNSET))
        
        hash_ = '&'.join([f'{key_}:{val_}' for key_, val_ in dict(sorted(hash_.items())).items()])

        return Utils.to_xxhash(hash_)
    
    @staticmethod
    def data_uniq_by(
        data: t.Sequence[t.Mapping[t.Any, t.Any]],
        by: str | t.Sequence[str],
    ) -> list[t.Mapping[t.Any, t.Any]]:
        ret = {}

        for item in data:
            item_hash = Utils.data_hash_by(item, by)

            if item_hash not in ret:
                ret[item_hash] = item
        
        return list(ret.values())
    
    @staticmethod
    def data_flatten(data: t.Any, levels: t.Optional[PositiveInt] = None, skip_nulls: bool = False) -> list[t.Any]:
        ret = pydash.flatten_deep(data) if not levels else pydash.flatten_depth(data, levels)
        
        if skip_nulls:
            ret = [_ for _ in ret if _ not in (None, 'None', 'null', 'Null')]

        return ret
    
    @staticmethod
    def data_combine(
        *args,
        recursive: bool = False,
        list_merge: ModeEnumeratableMerge | str = ModeEnumeratableMerge.REPLACE,
        reverse: bool = False,
    ):
        if len(args) == 0:
            return {}

        args = list(args)
        if reverse:
            args.reverse()

        dicts = Utils.data_flatten(args, levels=1, skip_nulls=True)

        if len(dicts) == 1:
            return dicts[0]

        dicts = reversed(dicts)
        result = next(dicts)
        for dictionary in dicts:
            result = Utils.data_merge_hash(dictionary, result, recursive, list_merge)

        return result
    
    @staticmethod
    def data_merge_hash(
        x: t.Any, 
        y: t.Any,
        recursive: bool = False, 
        list_merge: ModeEnumeratableMerge | str = ModeEnumeratableMerge.REPLACE,
    ):
        list_merge = ModeEnumeratableMerge.make(list_merge)

        errors_ = {}
        classes_ = {
            'x': x.__class__.__name__, 
            'y': y.__class__.__name__,
        }

        try:
            x = Utils.to_mutable_mapping(x)
        except Exception:
            errors_['x'] = Utils.to_text(x)
            pass
        
        try:
            y = Utils.to_mutable_mapping(y)
        except Exception:
            errors_['y'] = Utils.to_text(y)
            pass
        
        if len(errors_.keys()) > 0:
            raise ValueError(
                "Failed to combine variables, expected dicts but got a '{0}' and a '{1}': \n{2}\n{3}"
                    .format(classes_['x'], classes_['y'], errors_.get('x', Utils.to_text(x)), errors_.get('y', Utils.to_text(y)))
            )
        
        if x == {} or x == y:
            return y.copy()
        if y == {}:
            return x

        x = x.copy()

        if not recursive and list_merge == ModeEnumeratableMerge.REPLACE:
            x.update(y)
            return x

        for key, y_value in y.items():
            if key not in x:
                x[key] = y_value
                continue

            x_value = x[key]

            if isinstance(x_value, t.MutableMapping) and isinstance(y_value, t.MutableMapping):
                if recursive:
                    x[key] = Utils.data_merge_hash(x_value, y_value, recursive, list_merge)
                else:
                    x[key] = y_value
                continue

            if isinstance(x_value, t.MutableSequence) and isinstance(y_value, t.MutableSequence):
                if list_merge == ModeEnumeratableMerge.REPLACE:
                    x[key] = y_value
                elif list_merge == ModeEnumeratableMerge.APPEND:
                    x[key] = x_value + y_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.PREPEND:
                    x[key] = y_value + x_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.APPEND_RP:
                    x[key] = [z for z in x_value if z not in y_value] + y_value #type: ignore
                elif list_merge == ModeEnumeratableMerge.PREPEND_RP:
                    x[key] = y_value + [z for z in x_value if z not in y_value] #type: ignore
                continue

            x[key] = y_value

        return x
    
    @staticmethod
    def to_copied(data: t.Any) -> t.Any:
        try:
            return copy.deepcopy(data)
        except Exception:
            pass
        
        try:
            return copy.copy(data)
        except Exception:
            pass
        
        return data
    
    @staticmethod
    def data_path_segments(*args: str | int) -> list[str]:
        ret = []
        base = '.'.join([re.sub(r'\.+', '.', re.sub(r'\.\[', '[', str(arg))).strip('.').strip('\\').strip() for arg in args])
        
        for segment in base.split('.'):
            if re.match(r"^[-]?[0-9]+$", segment):
                if len(ret) > 0:
                    ret[-1] = f'{ret[-1]}[{segment}]'
                    continue
                else:
                    segment = f'[{segment}]'
            elif len(ret) > 0 and ret[-1].endswith('\\'):
                ret[-1] = f'{ret[-1]}.{segment}'
                continue
            
            ret.append(segment)
        
        return ret

    @staticmethod
    def data_path(*args: str | int) -> str:
        return '.'.join(Utils.data_path_segments(*args))
     
    @staticmethod
    def is_broken_repr(data: t.Any) -> bool:
        try:
            repr(data)
            return False
        except Exception:
            return True
            
    @staticmethod
    def truthy(data: t.Any) -> bool:
        return Utils.to_text(data).lower() in ('y', 'yes', 'on', 'true', '1', '1.0', 'enabled')
    
    @staticmethod
    def falsy(data: t.Any) -> bool:
        return Utils.to_text(data).lower() in ('n', 'no', 'off', 'false', '0', '0.0', 'disabled')
    
    @staticmethod
    def blank(data: t.Any) -> bool:
        if data == None:
            return True
        elif data in [inspect._empty, inspect.Parameter.empty]:
            return True
        elif data == Sentinel.UNSET:
            return True
        elif isinstance(data, str) and data.strip() == '':
            return True
        elif isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)) and len(data) == 0:
            return True
        elif isinstance(data, t.Mapping) and len(data.keys()) == 0:
            return True
        elif Utils.is_ansible_blank(data):
            return True
        
        return False
    
    @staticmethod
    def filled(data: t.Any) -> bool:
        return not Utils.blank(data)
    
    @staticmethod
    def raise_if(condition: t.Any, message: str, err: type[Exception] = RuntimeError) -> None:
        if Utils.value(condition):
            raise err(message)
    
    @staticmethod
    def value(data: t.Any) -> t.Any:
        if callable(data):
            return data()
        
        return data
    
    @staticmethod
    def to_text(
        data: t.Any, 
        encoding: str = 'utf-8', 
        errors: str | None = None,
        /,
        strip_quotes: bool = False,
    ) -> str:
        from ansible.module_utils.common.text.converters import to_text
        
        ret = to_text(data, encoding, errors)
        
        if strip_quotes:
            ret = str(ret).strip().strip("'").strip().strip('"').strip()
        
        return ret
    
    @staticmethod
    def to_bytes(
        data: t.Any, 
        encoding: str = 'utf-8', 
        errors: str | None = None, 
        nonstring: t.Any = None,
    ) -> bytes:
        from ansible.module_utils.common.text.converters import to_bytes
        if nonstring != None:
            return to_bytes(data, encoding, errors, nonstring) 

        return to_bytes(data, encoding, errors)
    
    @staticmethod
    def to_enumeratable(*data: t.Any) -> list:
        ret = []

        for item in data:
            if isinstance(item, t.Mapping):
                ret.append(list(dict(item).values()))
            elif not isinstance(item, (str, bytes)) and isinstance(item, t.Sequence):
                ret.append(list(item))
            else:
                ret.append([item])
            
        return ret[0] if len(data) == 1 else ret

    
    @staticmethod
    def to_primitive(data: t.Any, **kwargs) -> t.Any:
        as_dict = kwargs.pop('as_dict', False) == True
        as_list = kwargs.pop('as_list', False) == True
        ensure_iterable = kwargs.pop('ensure_iterable', False) == True

        if as_dict and as_list:
            raise ValueError('Cannot force to convert as dict and list at the same.')
        
        if not isinstance(data, (t.Mapping, set, tuple, list)):
            data = Utils.from_yaml(Utils.to_text(data, **kwargs))
        
        if ensure_iterable and not isinstance(data, t.Iterable):
            raise ValueError(
                "Failed to convert data to primitive, expected iterable but got a '{0}': \n{1}"
                    .format(data.__class__.__name__, Utils.to_text(data))
            )

        if as_dict:
            return dict(data)
        elif as_list:
            return list(data)
        else:
            return data

    @staticmethod
    def is_parsable(
        data: t.Any, 
        of: t.Literal['json', 'yaml', 'lua', 'toml']
    ) -> bool:
        if not isinstance(data, str) or data.strip() == '':
            return False
        
        parsed = Sentinel.VOID
        try:
            if of == 'json':
                parsed = Utils.from_json(data)
            elif of == 'yaml':
                parsed = Utils.from_yaml(data)
            elif of == 'lua':
                parsed = Utils.from_lua(data)
            elif of == 'toml':
                parsed = Utils.from_toml(data)
        except (Exception):
            pass
        
        return isinstance(parsed, t.Mapping) or (not isinstance(parsed, (str, bytes)) and isinstance(parsed, t.Sequence))

    @staticmethod
    def to_json(data: t.Any, **kwargs) -> str:
        from json import dumps
        return dumps(data, **kwargs)

    @staticmethod
    def from_json(data: t.Any, **kwargs):
        from json import loads
        return loads(data, **kwargs)
    
    @staticmethod
    def is_json(
        data: t.Any, 
    ) -> bool:
        return Utils.is_parsable(data, 'json')

    @staticmethod
    def to_yaml(data: t.Any, **kwargs) -> str:
        from yaml import dump
        return dump(data, **kwargs)
    
    @staticmethod
    def from_yaml(data: t.Any):
        from yaml import safe_load
        return safe_load(data)
    
    @staticmethod
    def is_yaml(
        data: t.Any, 
    ) -> bool:
        return Utils.is_parsable(data, 'yaml')
    
    @staticmethod
    def to_lua(data: t.Any, **kwargs) -> str:
        from luadata import serialize
        return serialize(data, **kwargs)
    
    @staticmethod
    def from_lua(data: t.Any, **kwargs):
        from luadata import unserialize
        return unserialize(data, **kwargs)
    
    @staticmethod
    def is_lua(
        data: t.Any, 
    ) -> bool:
        return Utils.is_parsable(data, 'lua')
    
    @staticmethod
    def to_toml(data: t.Any, **kwargs) -> str:
        from tomlkit import dumps
        return dumps(data, **kwargs)
    
    @staticmethod
    def from_toml(data: t.Any):
        from tomlkit import parse
        return parse(data)
    
    @staticmethod
    def is_toml(
        data: t.Any, 
    ) -> bool:
        return Utils.is_parsable(data, 'toml')
    
    @staticmethod
    def to_base64(data: t.Any, **kwargs)-> str|bytes:
        from base64 import b64encode
        decode_as = kwargs.pop('decode', 'utf-8')
        encode_as = kwargs.pop('encode', 'utf-8')
        
        data = Utils.to_text(data)
        if isinstance(encode_as, str) and encode_as.strip() != '':
            data = str(data).encode(encode_as)
        
        ret = b64encode(data, **kwargs)

        if isinstance(decode_as, str) and decode_as.strip() != '':
            return ret.decode(decode_as)

        return ret
    
    @staticmethod
    def from_base64(data: t.Any, **kwargs) -> str | bytes:
        from base64 import b64decode
        decode_as = kwargs.pop('decode', 'utf-8')

        ret = b64decode(Utils.to_text(data), **kwargs)

        if isinstance(decode_as, str) and decode_as.strip() != '':
            return ret.decode(decode_as)
        
        return ret

    @staticmethod
    def is_base64(data: t.Any) -> bool:
        if not isinstance(data, str) or data.strip() == '':
            return False
        
        from base64 import b64decode, b64encode
        try:
            bytes_ = data.encode('ascii')
            decoded = b64decode(bytes_, validate=True)
            re_encoded = b64encode(decoded)
            return re_encoded == bytes_
        except Exception:
            return False
    
    @staticmethod
    def is_ansible_blank(data: t.Any) -> bool:
        if not isinstance(data, (str, object, type)):
            return False

        if isinstance(data, str):
            return data.startswith('__omit_place_holder__') or data == '<<Omit>>'
        
        if not isinstance(data, type):
            data = type(data)
        
        for entry in CONF['ansible']['blanks']:
            if data.__module__ == entry[0] and data.__name__ == entry[1]:
                return True

        return False
    
    @staticmethod
    def is_ansible_trusted_template(*args, **kwargs) -> t.Any:
        from ansible.template import is_trusted_as_template
        return is_trusted_as_template(*args, **kwargs)
    
    @staticmethod
    def to_ansible_trusted_template(*args, **kwargs) -> t.Any:
        from ansible.template import trust_as_template
        return trust_as_template(*args, **kwargs)
    
    @staticmethod
    def is_ansible_intermediate_mapping(data: t.Any) -> bool:
        from ansible.module_utils._internal import is_intermediate_mapping
        return is_intermediate_mapping(data)
                
    @staticmethod
    def is_ansible_intermediate_iterable(data: t.Any) -> bool:
        from ansible.module_utils._internal import is_intermediate_iterable
        return is_intermediate_iterable(data)
    
    @staticmethod
    def __ansible_template(
        templar, 
        data: t.Any, 
        path: t.Sequence[str | int], 
        omitted: list[str], 
        **kwargs
    ) -> t.Any:
        if Utils.is_ansible_blank(data):
            path = Utils.data_path(*path)
            omitted.append(path)
            return data

        if isinstance(data, str) and Utils.is_ansible_trusted_template(data):
            data = Utils.to_ansible_trusted_template(data)
        
        data = templar.template(data, **kwargs)
        
        if isinstance(data, t.Mapping):
            return dict(data)
        elif not isinstance(data, (str, bytes)) and isinstance(data, t.Sequence):
            return list(data)
        else:
            return data

    @staticmethod
    def from_ansible_template(templar, data, **kwargs)-> t.Any:
        extra_vars = kwargs.pop('extra_vars', {})
        remove_extra_vars = kwargs.pop('remove_extra_vars', True) != False
        
        for var_key, var_value in extra_vars.items():
            templar.available_variables[var_key] = var_value
        
        is_iterable = isinstance(data, t.Iterable)
        
        if not is_iterable:
            data = [data]

        omitted = []
        pydash.map_values_deep(
            data, 
            lambda value_, path: Utils.__ansible_template(templar, value_, path, omitted, **kwargs)
        )

        if Utils.filled(omitted):
            for omit in sorted(omitted, reverse=True):
                pydash.unset(data, omit) #type: ignore[assignment]

        if not is_iterable:
            data = data[0] #type: ignore[assignment]
        
        if remove_extra_vars:
            for var_key, var_value in extra_vars.items():
                del templar.available_variables[var_key]
        
        if isinstance(data, t.Mapping):
            return dict(data)
        elif isinstance(data, (set, list, tuple)):
            return Utils.to_enumeratable(data)
        else:
            return data
    
    @staticmethod
    def object_primary_child(self_: object, parent: type) -> bool | type:
        if self_.__class__ is parent:
            return True

        mros = type(self_).__mro__
        for idx, mro in enumerate(mros):
            if not isinstance(mro, object):
                break
            
            if mro is parent:
                return mros[idx - 1]
        
        return False
    
    @staticmethod
    def to_mutable_mapping(data: t.Any) -> dict:
        if isinstance(data, t.MutableMapping):
            return dict(data)
        
        return Utils.to_primitive(data, as_dict=True)
    
    @staticmethod
    def has_method(data: t.Any, method: str) -> bool:
        return Utils.filled(data) and Utils.filled(method) and hasattr(data, method) and callable(getattr(data, method))
    
    @staticmethod
    def __to_ansible_storage(data: t.Any) -> t.Any:
        if Utils.is_ansible_intermediate_mapping(data) and not isinstance(data, dict):
            if Utils.has_method(data, 'to_dict'):
                return data.to_dict() #type: ignore[assignment]
            else:
                return dict(data)
        elif Utils.is_ansible_intermediate_iterable(data) and not isinstance(data, list):
            if Utils.has_method(data, 'to_list'):
                return data.to_list() #type: ignore[assignment]
            else:
                return list(data)
        else:
            return data
    
    @staticmethod
    def to_ansible_storage(data: t.Any) -> t.Any:
        pydash.map_values_deep(data, Utils.__to_ansible_storage)
        return data
    
    @staticmethod
    def is_type_name(data: t.Any, of: str) -> bool:
        if not isinstance(data, type):
            data = type(data)
        
        return data.__name__ == of
    
    @staticmethod
    def is_type_module(data: t.Any, of: str) -> bool:
        if not isinstance(data, type):
            data = type(data)
        
        return data.__module__ == of
    
    @staticmethod
    def is_ansible_hostvars(data: t.Any)-> bool:
        return isinstance(data, object) and Utils.is_type_module(data, 'ansible.vars.hostvars') and Utils.is_type_name(data, 'HostVars')

    @staticmethod
    def is_ansible_hostvarsvars(data: t.Any)-> bool:
        return isinstance(data, object) and Utils.is_type_module(data, 'ansible.vars.hostvars') and Utils.is_type_name(data, 'HostVarsVars')
    
    @staticmethod
    def is_ansible_lazy_container_module(data: t.Any)-> bool:
        return isinstance(data, object) and Utils.is_type_module(data, 'ansible._internal._templating._lazy_containers')
    
    @staticmethod
    def is_ansible_lazy_template(data: t.Any, of: t.Literal['dict', 'list', 'tuple'])-> bool:
        return Utils.is_ansible_lazy_container_module(data) and Utils.is_type_name(data, f'_AnsibleLazyTemplate{of.title()}')
    
    @staticmethod
    def is_ansible_mapping(data: t.Any)-> bool:
        return Utils.is_ansible_hostvars(data) or Utils.is_ansible_hostvarsvars(data) or Utils.is_ansible_lazy_template(data, 'dict')
    
    @staticmethod
    def to_jsonable(data) -> t.Any:
        if isinstance(data, bytes):
            return Utils.to_jsonable(Utils.to_text(data))
        elif isinstance(data, str) and Utils.is_json(data):
            return Utils.to_jsonable(Utils.from_json(data))
        elif isinstance(data, str) and Utils.is_yaml(data):
            return Utils.to_jsonable(Utils.from_yaml(data))
        elif isinstance(data, (str, int, float, bool)) or data is None:
            return data
        elif Utils.is_ansible_mapping(data):
            return Utils.to_jsonable(Utils.to_text(data))
        elif isinstance(data, dict):
            return {str(k): Utils.to_jsonable(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [Utils.to_jsonable(item) for item in data]
        elif hasattr(data, '__str__'):
            try:
                return str(data)
            except Exception:
                return "<unserializable object>"

        # Fallback
        return f"<unsupported type: {type(data)}>"