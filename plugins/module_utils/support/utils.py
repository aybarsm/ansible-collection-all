### BEGIN: Imports
import typing as t
import inspect
from ansible_collections.aybarsm.all.plugins.module_utils._app.constants import Sentinel, CONF
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Utils:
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
    def to_json(data: t.Any, **kwargs) -> str:
        from json import dumps
        return dumps(data, **kwargs)

    @staticmethod
    def from_json(data: t.Any, **kwargs):
        from json import loads
        return loads(data, **kwargs)

    @staticmethod
    def to_yaml(data: t.Any, **kwargs) -> str:
        from yaml import dump
        return dump(data, **kwargs)
    
    @staticmethod
    def from_yaml(data: t.Any):
        from yaml import safe_load
        return safe_load(data)
    
    @staticmethod
    def to_lua(data: t.Any, **kwargs) -> str:
        from luadata import serialize
        return serialize(data, **kwargs)
    
    @staticmethod
    def from_lua(data: t.Any, **kwargs):
        from luadata import unserialize
        return unserialize(data, **kwargs)
    
    @staticmethod
    def to_toml(data: t.Any, **kwargs) -> str:
        from tomlkit import dumps
        return dumps(data, **kwargs)
    
    @staticmethod
    def from_toml(data: t.Any):
        from tomlkit import parse
        return parse(data)
    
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
    
    