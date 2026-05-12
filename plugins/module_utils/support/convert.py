### BEGIN: Imports
import typing as t
import datetime, re, copy
from ansible_collections.aybarsm.all.plugins.module_utils._app.sentinel import Sentinel
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, filled, data_get, data_set, data_has, data_combine, data_keys, is_enumeratable, 
    _str, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Convert:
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
    def to_text(data: t.Any, /, **kwargs) -> str:
        from ansible.module_utils.common.text.converters import to_text
        strip = kwargs.pop('strip', False) == True
        strip_quotes = kwargs.pop('strip_quotes', False) == True

        ret = to_text(data, **kwargs)
        
        if strip:
            ret = str(ret).strip()
        
        if strip_quotes:
            ret = str(ret).strip().strip("'").strip().strip('"').strip()

        return ret
    
    @staticmethod
    def to_bytes(data: t.Any, **kwargs) -> bytes:
        from ansible.module_utils.common.text.converters import to_bytes
        return to_bytes(data, **kwargs)

    @staticmethod
    def from_getent(
        data: t.Mapping, 
        /,
        select: t.Sequence[str] = [], 
        only: t.Sequence[str] = [],
        src: t.Literal['user', 'group'] = 'user',
    ) -> dict:
        ret = {}
        if src == 'user':
            keys_ = ['pwd', 'uid', 'gid', 'gecos', 'home', 'shell']
        else:
            keys_ = ['scope', 'gid', 'members']
        
        for item, ent in data.items():
            if len(select) > 0 and not item in select:
                continue
            
            ret[item] = {
                'name': item,
                '_has': {},
                '_is': {},
            }

            for idx, prop in enumerate(keys_):
                if len(only) > 0 and not prop in only:
                    continue
                if src == 'group' and prop == 'members':
                    members = str(ent[idx])
                    if members.strip() != '':
                        ret[item][prop] = [member.strip() for member in members.split(',')]
                    else:
                        ret[item][prop] = []
                else:
                    ret[item][prop] = ent[idx]
                
                if prop == keys_[-1]:
                    if src == 'user':
                        ret[item]['_has']['home'] = None if not 'home' in ret[item] else ret[item]['home'] != '/nonexistent'
                        ret[item]['_has']['shell'] = None if not 'shell' in ret[item] else ret[item]['shell'] != '/usr/sbin/nologin'
                        ret[item]['_is']['system'] = None if not 'uid' in ret[item] else int(ret[item]['uid']) < 1000
                    else:
                        ret[item]['_is']['system'] = None if not 'gid' in ret[item] else int(ret[item]['gid']) < 1000
        
        return ret

    @staticmethod
    def to_lofs(
        data: t.Mapping[str, t.Sequence[t.Any]], 
        defaults: t.Mapping = {},
        combines: t.Sequence | t.Mapping = [],
        combine_args: t.Mapping = {},
    ) -> list[dict]:
        data = dict(data)
        defaults = dict(defaults)
        combine_args = dict(combine_args)
        
        keys_ = data_keys(data)
        ret = []

        for item in range(0, len(data[keys_[0]])):
            new_item = defaults.copy()

            if len(combines) > 0 and data_has(combines, str(item)):
                new_item = data_combine(new_item, data_get(combines, str(item)), **combine_args)

            for key_ in keys_:
                data_set(new_item, key_, data[key_][item])

            ret.append(new_item)

        return ret

    # @staticmethod
    # def to_lofs_mapping(
    #     data: t.Mapping[str, t.Sequence[t.Any]], 
    #     defaults: t.Mapping = {},
    #     combines: t.Sequence | t.Mapping = [],
    #     combine_args: t.Mapping = {},
    # ) -> list[dict]:
    #     data = dict(data)
    #     defaults = dict(defaults)
    #     combine_args = dict(combine_args)
        
    #     keys_ = data_keys(data)
    #     ret = []

    #     for item in range(0, len(data[keys_[0]])):
    #         new_item = defaults.copy()

    #         if len(combines) > 0 and data_has(combines, str(item)):
    #             new_item = data_combine(new_item, data_get(combines, str(item)), **combine_args)

    #         for key_ in keys_:
    #             data_set(new_item, key_, data[key_][item])

    #         ret.append(new_item)

    #     return ret
    
    # @staticmethod
    # def to_lofs_sequence(
    #     data: t.Sequence[t.Sequence], 
    #     defaults: t.Mapping = {},
    #     combines: t.Sequence | t.Mapping = [],
    #     combine_args: t.Mapping = {},
    # ) -> list[dict]:
    #     defaults = dict(defaults)
    #     combine_args = dict(combine_args)
        
    #     keys_ = data_keys(data)
    #     ret = []

    #     for item in data:
    #         new_item = defaults.copy()

    #         if len(combines) > 0 and data_has(combines, str(item)):
    #             new_item = data_combine(new_item, data_get(combines, str(item)), **combine_args)

    #         new_item[item[0]] = item[1]

    #         ret.append(new_item)

    #     return ret
    
    # @staticmethod
    # def to_lofs(
    #     data: t.Union[t.Mapping[str, t.Sequence[t.Any]], t.Sequence[t.Sequence]],
    #     defaults: t.Mapping = {},
    #     combines: t.Sequence | t.Mapping = [],
    #     combine_args: t.Mapping = {},
    # ) -> list[dict]:
    #     from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
               
    #     if Validate.mapping_of(data, lambda _: is_enumeratable(_)):
    #         return Convert.to_lofs_mapping(data, defaults, combines, combine_args) #type: ignore[assignment]
    #     elif Validate.enumeratable_of(data, lambda _: is_enumeratable(_)):
    #         return Convert.to_lofs_sequence(data, defaults, combines, combine_args) #type: ignore[assignment]
        
    #     raise ValueError(f'Invalid data type for to_lofs')
    
    @staticmethod
    def from_ts(
        ts: t.Optional[datetime.datetime] = None, 
        mod: t.Optional[t.Literal['raw', 'string', 'long', 'safe', 'long_safe', 'timestamp', 'asn1']] = None,
        /,
    ) -> t.Union[datetime.datetime, float, str]:
        ts = ts if ts else datetime.datetime.now(datetime.timezone.utc)
        
        if not mod:
            return ts
        
        as_ = str(mod).lower()
        match as_:
            case 'string':
                return str(ts.strftime("%Y-%m-%dT%H:%M:%SZ"))
            case 'long':
                return str(ts.strftime("%Y-%m-%dT%H:%M:%S.%fZ"))
            case 'safe':
                return str(ts.strftime("%Y%m%dT%H%M%SZ"))
            case 'long_safe':
                return str(ts.strftime("%Y%m%dT%H%M%S.%fZ"))
            case 'timestamp':
                return float(ts.timestamp())
            case 'asn1':
                return str(ts.strftime('%Y%m%d%H%M%SZ'))
            case _:
                return ts
    
    @staticmethod
    def to_path_segments(
        separator: str, 
        *args: t.Union[str, int], 
        **kwargs
    ) -> list[str]:
        is_no_blank = kwargs.pop('no_blank', None) == True
        
        ret = []

        for item in args:
            parts = str(item).split(separator)
            
            if is_no_blank:
                parts = [part for part in parts if part.strip() != '']
            
            ret.extend(parts)

        return ret

    @staticmethod
    def to_data_path_segments(*args: t.Union[str, int], **kwargs) -> list[str]:
        kwargs['no_blank'] = True
        return Convert.to_path_segments('.', *args, **kwargs)

    @staticmethod
    def to_data_path(*args: t.Union[str, int], **kwargs) -> str:
        kwargs['no_blank'] = True
        return '.'.join(Convert.to_data_path_segments(*args, **kwargs))
    
    @staticmethod
    def to_fs_path_segments(*args: t.Union[str, int], **kwargs) -> list[str]:
        return Convert.to_path_segments('/', *args, **kwargs)
    
    @staticmethod
    def to_fs_path(*args: t.Union[str, int], **kwargs) -> str:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.str import Str
        dir_sep = str(kwargs.pop('dirsep', '/'))
        return Str.start(dir_sep.join(Convert.to_fs_path_segments(*args, **kwargs)), dir_sep)
    
    @staticmethod
    def to_ansible_trusted_template(*args, **kwargs) -> t.Any:
        from ansible.template import trust_as_template
        return trust_as_template(*args, **kwargs)
    
    @staticmethod
    def __template(
        templar, 
        data: t.Any, path: t.Sequence[str | int], 
        omitted: list[str], 
        /,
        **kwargs
    ) -> t.Any:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if Validate.ansible_omitted(data):
            path = Convert.to_data_path(*path)
            omitted.append(path)
            return data

        if isinstance(data, str) and not Validate.ansible_trusted_template(data):
            data = Convert.to_ansible_trusted_template(data)
        
        data = templar.template(data, **kwargs)
        
        if isinstance(data, t.Mapping):
            return dict(data)
        elif not isinstance(data, (str, bytes)) and isinstance(data, t.Sequence):
            return list(data)
        else:
            return data

    @staticmethod
    def from_template(
        templar, 
        data, 
        /,
        **kwargs
    )-> t.Any:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data
        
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
            lambda value_, path: Convert.__template(templar, value_, path, omitted, **kwargs)
        )

        if filled(omitted):
            Data.unset(data, *sorted(omitted, reverse=True))

        if not is_iterable:
            data = data[0] #type: ignore[assignment]
        
        if remove_extra_vars:
            for var_key, var_value in extra_vars.items():
                del templar.available_variables[var_key]
        
        if isinstance(data, t.Iterable):
            if isinstance(data, t.Mapping):
                return dict(data)
            else:
                return list(data)
        
        return data
    
    @staticmethod
    def to_list(data: t.Any, **kwargs) -> list[t.Any]:
        if isinstance(data, t.Sequence) and not isinstance(data, (str, bytes, bytearray)):
            return list(data)
        
        return [data]
    
    @staticmethod
    def to_enumeratable(*data: t.Any) -> list[t.Any]:
        ret = []

        for item in data:
            if isinstance(item, t.Mapping):
                ret.append(list(dict(item).values()))
            elif isinstance(item, t.Sequence) and not isinstance(data, (str, bytes, bytearray)):
                ret.append(list(item))
            else:
                ret.append([item])
            
        return ret[0] if len(data) == 1 else ret
    
    @staticmethod
    def from_json(data: t.Any, **kwargs):
        from json import loads
        return loads(data, **kwargs)
    
    @staticmethod
    def to_json(data: t.Any, **kwargs) -> str:
        from json import dumps
        return dumps(data, **kwargs)

    @staticmethod
    def from_yaml(data: t.Any, **kwargs):
        from yaml import safe_load
        return safe_load(data, **kwargs)

    @staticmethod
    def to_yaml(data: t.Any, **kwargs) -> str:
        from yaml import dump
        return dump(data, **kwargs)

    @staticmethod
    def from_lua(data: t.Any, **kwargs):
        from luadata import unserialize
        return unserialize(data, **kwargs)
    
    @staticmethod
    def to_lua(data: t.Any, **kwargs) -> str:
        from luadata import serialize
        return serialize(data, **kwargs)

    @staticmethod
    def from_toml(data: t.Any, **kwargs):
        from tomlkit import parse
        return parse(data, **kwargs)
    
    @staticmethod
    def to_toml(data: t.Any, **kwargs) -> str:
        from tomlkit import dumps
        return dumps(data, **kwargs)
    
    @staticmethod
    def from_base64(data: t.Any, **kwargs) -> str | bytes:
        from base64 import b64decode
        decode_as = kwargs.pop('decode', 'utf-8')

        ret = b64decode(Convert.to_text(data), **kwargs)

        if isinstance(decode_as, str) and decode_as.strip() != '':
            return ret.decode(decode_as)
        
        return ret
    
    @staticmethod
    def to_base64(data: t.Any, **kwargs)-> t.Union[str, bytes]:
        from base64 import b64encode
        decode_as = kwargs.pop('decode', 'utf-8')
        encode_as = kwargs.pop('encode', 'utf-8')
        
        data = Convert.to_text(data)
        if isinstance(encode_as, str) and encode_as.strip() != '':
            data = str(data).encode(encode_as)
        
        ret = b64encode(data, **kwargs)

        if isinstance(decode_as, str) and decode_as.strip() != '':
            return ret.decode(decode_as)

        return ret
    
    @staticmethod
    def __map_primitive_value(data) -> t.Any:
        if isinstance(data, t.Mapping):
            return dict(data)
        elif is_enumeratable(data):
            return list(data)
        else:
            return data
    
    @staticmethod
    def to_mapped_primitive(data: t.Any) -> t.Any:
        return Convert.__map_primitive_value(pydash.map_values_deep(data, lambda item: Convert.__map_primitive_value(item)))

    @staticmethod
    def to_primitive_iterable(data) -> t.Any:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        
        if isinstance(data, bytes):
            return Convert.to_primitive_iterable(Convert.to_text(data))
        elif isinstance(data, str) and Validate.json(data):
            return Convert.to_primitive_iterable(Convert.from_json(data))
        elif isinstance(data, str) and Validate.yaml(data):
            return Convert.to_primitive_iterable(Convert.from_yaml(data))
        elif isinstance(data, str) and Validate.lua(data):
            return Convert.to_primitive_iterable(Convert.from_lua(data))
        elif isinstance(data, str) and Validate.toml(data):
            return Convert.to_primitive_iterable(Convert.from_toml(data))
        elif isinstance(data, (str, int, float, bool)) or data is None:
            return data
        elif Validate.ansible_hostvars(data) or Validate.ansible_hostvarsvars(data):
            return Convert.to_primitive_iterable(Convert.to_text(data))
        elif isinstance(data, dict):
            return {str(k): Convert.to_primitive_iterable(v) for k, v in data.items()}
        elif isinstance(data, (list, tuple)):
            return [Convert.to_primitive_iterable(item) for item in data]
        elif hasattr(data, '__str__'):
            try:
                return str(data)
            except Exception:
                return "<unserializable object>"

        # Fallback
        return f"<unsupported type: {type(data)}>"

    @staticmethod
    def to_xxhash(data: t.Any) -> str:
        import xxhash
        return xxhash.xxh128_hexdigest(Convert.to_text(data))

    @staticmethod
    def to_mapping_hash(data: t.Mapping, by: t.Union[str, t.Sequence[str]]) -> str:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.data import Data

        by = pydash.uniq(Convert.to_list(by))
        hash_ = {}
        
        for attr in by:
            hash_[attr] = Convert.to_text(Data.get(data, attr, Sentinel.UNSET))

        return Convert.to_xxhash('&'.join([f'{key_}:{val_}' for key_, val_ in dict(sorted(hash_.items())).items()]))

    @staticmethod
    def from_parsable(
        data: t.Any, 
        /,
        **kwargs
    ) -> t.Any:
        from ansible_collections.aybarsm.all.plugins.module_utils.support.validate import Validate
        default = kwargs.pop('default', Sentinel.UNSET)
        excluded = Convert.to_list(kwargs.pop('exclude', []))
        data = Convert.to_text(data)

        if not 'json' in excluded and Validate.json(data):
            return Convert.from_json(data, **kwargs)
        elif not 'yaml' in excluded and not 'yml' in excluded and Validate.yaml(data):
            return Convert.from_yaml(data, **kwargs)
        elif not 'lua' in excluded and Validate.lua(data):
            return Convert.from_lua(data, **kwargs)
        elif not 'toml' in excluded and Validate.toml(data):
            return Convert.from_toml(data, **kwargs)
        elif not 'base64' in excluded and not 'b64' in excluded and Validate.base64(data):
            return Convert.from_base64(data, **kwargs)
        
        if default != Sentinel.UNSET:
            return default
        
        raise ValueError(f'Data [{Convert.to_text(data)}] is not parsable.')

    @staticmethod
    def from_cli(data: t.Any, /, **kwargs) -> t.Any:
        split_ = kwargs.pop('split', False) == True
        separator_ = kwargs.pop('separator', ',')
        split_filled_ = kwargs.pop('split_filled', False) == True
        maxsplit_ = kwargs.pop('maxsplit', None)
        strip_ = kwargs.pop('strip', False) == True
        strip_quotes_ = kwargs.pop('strip_quotes', False) == True
        as_list_ = kwargs.pop('as_list', False) == True
        data = Convert.to_text(data, strip=strip_, strip_quotes=strip_quotes_)

        ret = Convert.from_parsable(data, default=Sentinel.DUMMY)
        if ret != Sentinel.DUMMY:
            return ret
        
        if split_ and separator_ in data:
            ret = str(data).split(separator_, maxsplit=maxsplit_)
            
            if split_filled_:
                ret = [item for item in ret if filled(item)]
            
            return ret
        
        return Convert.to_list(data) if as_list_ else data
    
    @staticmethod
    def to_ansible_storage(data: t.Any) -> t.Any:
        if isinstance(data, object):
            for method in ['to_ansible', 'to_iterable', 'to_mapping', 'to_enumeratable', 'to_sequence', 'to_dict', 'to_list']:
                if hasattr(data, method) and callable(getattr(data, method)):
                    return getattr(data, method)()
        
        return data

    @staticmethod
    def to_type_module(data: t.Any) -> str:
        return data.__module__ if isinstance(data, type) else type(data).__module__
    
    @staticmethod
    def to_type_name(data: t.Any) -> str:
        return data.__name__ if isinstance(data, type) else type(data).__name__

    @staticmethod
    def to_mysql_my_cnf_line(key: str, val: t.Any) -> str:
        key = str(key).strip()

        if val == True:
            return f'{key} = ON'
        elif val == False:
            return f'{key} = OFF'
        elif val == None:
            return key
        elif isinstance(val, str) and ',' in val:
            val = _str().wrap(str(val), '"', '"')
        elif not isinstance(val, int):
            val = str(val)
        
        return f'{key} = {val}'

    @staticmethod
    def to_mysql_my_cnf(data: t.Mapping) -> dict:
        ret: dict[str, list[str]] = {}

        for section, entries in data.items():
            section = str(section).strip().lower()
            ret[section] = []

            for key, val in entries.items():
                ret[section].append(Convert.to_mysql_my_cnf_line(key, val))
        
        return ret