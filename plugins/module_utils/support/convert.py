### BEGIN: Imports
import urllib.parse
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, tt, dt, uuid, hashlib, re, ipaddress, netaddr, inspect, os, pathlib, copy, 
    PositiveInt, ENUMERATABLE, 
    App,
)
from ansible_collections.aybarsm.all.plugins.module_utils._enum.callable import CallableParameterKind
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Convert:
    class To:
        @staticmethod
        def default(data: t.Any, not_expected: t.Any, default: t.Any) -> t.Any:
            data, not_expected, default = Convert.To.value(data), Convert.To.value(not_expected), Convert.To.value(default)
            return default if data == not_expected else data

        @staticmethod
        def value(data: t.Any, *args, **kwargs) -> t.Any:
            if not callable(data):
                return data
            
            if len(args) == 0 and len(kwargs.keys()) == 0:
                return data()
            else:
                return App.Caller.call(data, {'args': args, 'kwargs': kwargs})
        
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
            return '.'.join(Convert.To.data_path_segments(*args))

        @staticmethod
        def text(
            data: t.Any, 
            encoding: str = 'utf-8', 
            errors: str | None = None,
        ) -> str:
            return App.AnsibleTextConverters.to_text(data, encoding, errors)
        
        @staticmethod
        def bytes(
            data: t.Any, 
            encoding: str = 'utf-8', 
            errors: str | None = None, 
            nonstring: t.Any = App.Sentinel.UNSET,
        ) -> bytes:
            if nonstring != App.Sentinel.UNSET:
                return App.AnsibleTextConverters.to_bytes(data, encoding, errors, nonstring)
        
            return App.AnsibleTextConverters.to_bytes(data, encoding, errors)
        
        @staticmethod
        def regex(args: str | t.Sequence[str], every: t.Literal['even', 'odd'] = 'odd') -> str:
            ret = []
            for idx, arg in enumerate(App.to_enumeratable(args)):
                is_even = idx % 2 == 0
                is_odd = not is_even
                if (is_even and every == 'even') or (is_odd and every == 'odd'):
                    ret.append(re.escape(arg))
                else:
                    ret.append(arg)
            
            return ''.join(ret)

        @staticmethod
        def hash_by(data: t.Mapping, by: str | t.Sequence[str], no_dot: bool = False) -> str:
            by = App.to_enumeratable(by)
            hash_ = {}
            
            for attr in list(set(list(by))):
                hash_[attr] = App.to_text(App.Data.get(data, attr, App.Sentinel.UNSET))
            
            hash_ = '&'.join([f'{key_}:{val_}' for key_, val_ in dict(sorted(hash_.items())).items()])

            return Convert.To.xxhash(hash_)

        @staticmethod
        def list_of_dicts(data, defaults={}, *args, **kwargs):
            no_dot = kwargs.get('no_dot', False)
            combines = kwargs.pop('combine', [])
            combine_args = kwargs.pop('combine_args', {})
            data_keys = list(data.keys())
            ret = []

            for idx_item in range(0, len(data[data_keys[0]])):
                new_item = defaults.copy()

                if len(combines) > 0 and App.Data.filled(combines, str(idx_item)):
                    new_item = App.Data.combine(new_item, App.Data.get(combines, str(idx_item)), **combine_args)

                for data_key in data_keys:
                    if no_dot:
                        new_item[data_key] = data[data_key][idx_item]
                    else:
                        App.Data.set(new_item, data_key, data[data_key][idx_item])

                ret.append(new_item)

            return ret
        @staticmethod

        def mutable_mapping(data: t.Any) -> dict:
            if isinstance(data, t.MutableMapping):
                return dict(data)
            
            return Convert.To.primitive(data, as_dict=True)

        @staticmethod
        def primitive(data: t.Any, **kwargs) -> t.Any:
            as_dict = kwargs.pop('as_dict', False) == True
            as_list = kwargs.pop('as_list', False) == True
            ensure_iterable = kwargs.pop('ensure_iterable', False) == True

            if as_dict and as_list:
                raise ValueError('Cannot force to convert as dict and list at the same.')
            
            if not isinstance(data, (t.Mapping, set, tuple, list)):
                data = Convert.From.yaml(App.to_text(data, **kwargs))
            
            # data = Convert.From.yaml(to_text(data, **kwargs))
            
            if ensure_iterable and not isinstance(data, t.Iterable):
                raise ValueError(
                    "Failed to convert data to primitive, expected iterable but got a '{0}': \n{1}"
                        .format(data.__class__.__name__, App.to_text(data))
                )

            if as_dict:
                return dict(data)
            elif as_list:
                return list(data)
            else:
                return data

        @staticmethod
        def non_native_types(data: t.Union[t.Any, ENUMERATABLE[t.Any]]) -> tuple[t.Any, ...]:
            return tuple([item for item in App.to_enumeratable(data) if not App.Validate.Data.python_native(item)])
        
        @staticmethod
        def json(data: t.Any, **kwargs) -> str:
            from json import dumps
            return dumps(data, **kwargs)
        
        @staticmethod
        def yaml(data: t.Any, **kwargs) -> str:
            from yaml import dump
            return dump(data, **kwargs)
        
        @staticmethod
        def lua(data: t.Any, **kwargs) -> str:
            from luadata import serialize
            return serialize(data, **kwargs)
        
        @staticmethod
        def toml(data: t.Any, **kwargs) -> str:
            from tomlkit import dumps
            return dumps(data, **kwargs)
        
        @staticmethod
        def base64(data: t.Any, **kwargs)-> str|bytes:
            from base64 import b64encode
            decode_as = kwargs.pop('decode', 'utf-8')
            encode_as = kwargs.pop('encode', 'utf-8')
            
            data = App.to_text(data)
            if isinstance(encode_as, str) and encode_as.strip() != '':
                data = str(data).encode(encode_as)
            
            ret = b64encode(data, **kwargs)

            if isinstance(decode_as, str) and decode_as.strip() != '':
                return ret.decode(decode_as)

            return ret
        
        @staticmethod
        def iterator(data: t.Any, reverse: bool = False):
            ret = App.Pydash.helpers.iterator(data) #type: ignore[assignment]

            if reverse:
                ret = reversed(tuple(ret))
            
            return ret

        @staticmethod
        def items_(
            data: t.Any,
            key_name: str = 'key',
            value_name: str = 'value',
            /,
            key_cast: t.Literal['raw', 'str', 'int'] = 'raw',
            reverse: bool = False,
        ) -> list[dict[str, t.Any]]:
            ret = []
            for key_, val_ in Convert.To.iterator(data, reverse):
                if key_cast == 'str':
                    key_ = str(key_)
                elif key_cast == 'int':
                    key_ = int(key_)
                
                ret.append({key_name: key_, value_name: val_})
            
            return ret
        
        @staticmethod
        def id_(
            data: t.Any, 
            prefix: str = '', 
            suffix: str = '', 
            use_ts: bool = True, 
            as_hash: bool = True,
            random_string: t.Optional[PositiveInt] = None,
        ) -> str:
            ret = [str(id(data))]
            
            if use_ts:
                ret.append(str(App.Factory.ts('long')))
            
            if random_string:
                ret.append(App.Factory.Rand.string(random_string))
            
            ret = f'{prefix}{'_'.join(ret)}{suffix}'

            if as_hash:
                return Convert.To.xxhash(ret)
            else:
                return ret
        
        @staticmethod
        def md5(data: t.Any) -> str:
            return hashlib.md5(App.to_text(data).encode()).hexdigest()
        
        @staticmethod
        def xxhash(data: t.Any) -> str:
            return App.Xxhash.xxh128_hexdigest(App.to_text(data))

        @staticmethod
        def enumeratable(*data: t.Any) -> list:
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
        def copied(data: t.Any) -> t.Any:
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
        def json_safe(data) -> t.Any:
            if isinstance(data, bytes):
                return Convert.To.json_safe(App.to_text(data))
            elif isinstance(data, str) and App.Validate.Data.json(data):
                return Convert.To.json_safe(Convert.From.json(data))
            elif isinstance(data, str) and App.Validate.Data.yaml(data):
                return Convert.To.json_safe(Convert.From.yaml(data))
            elif isinstance(data, (str, int, float, bool)) or data is None:
                return data
            elif App.Validate.Ansible.mapping(data):
                return Convert.To.json_safe(App.to_text(data))
            elif isinstance(data, dict):
                return {str(k): Convert.To.json_safe(v) for k, v in data.items()}
            elif isinstance(data, (list, tuple)):
                return [Convert.To.json_safe(item) for item in data]
            elif hasattr(data, '__str__'):
                try:
                    return str(data)
                except Exception:
                    return "<unserializable object>"

            # Fallback
            return f"<unsupported type: {type(data)}>"
        
        @staticmethod
        def url_encoded(data: t.Mapping[str, t.Any], **kwargs) -> str:
            bools_lcase = kwargs.pop('bools_lcase', None) == True
            is_unquote = kwargs.pop('unquote', False) == True

            data = dict(data)
            if bools_lcase:
                for key in list(data.keys()):
                    if data[key] in [True, False]:
                        data[key] = 'true' if data[key] == True else 'false'
            
            ret = App.Caller.call(urllib.parse.urlencode, {'args': [data], 'kwargs': kwargs})
            
            if is_unquote:
                ret = App.Caller.call(urllib.parse.unquote, {'args': [ret], 'kwargs': kwargs})

            return ret
        
        @staticmethod
        def url_unquote(data: str, encoding: str = 'utf-8', errors: str = 'replace') -> str:
            return urllib.parse.unquote(data, encoding, errors)
        
        @staticmethod
        def querystring(data, keyAttr, valAttr=None, assignChar='=', joinChar='&', recurse=None, recurseIndentSteps=0, recurseIndentChar=' ', repeatJoinCharOnMainLevels=False):
            data = App.to_enumeratable(data)

            result = []

            def _to_querystring(innerData, level = 0):
                indent = recurseIndentChar * (level * recurseIndentSteps)
                for item in innerData:
                    if keyAttr in item:
                        if repeatJoinCharOnMainLevels and level == 0:
                            result.append('')
                        if valAttr and valAttr in item:
                            result.append(f"{indent}{item[keyAttr]}{assignChar}{item[valAttr]}")
                        else:
                            result.append(f"{indent}{item[keyAttr]}")

                        if recurse and recurse in item and item[recurse]:
                            _to_querystring(item[recurse], level + 1)

            _to_querystring(data)

            return joinChar.join(result).strip(joinChar)
        
        @staticmethod
        def enumeratable_of_mappings(data, defaults={}, *args, **kwargs):
            no_dot = kwargs.get('no_dot', False)
            combines = kwargs.pop('combine', [])
            combine_args = kwargs.pop('combine_args', {})
            data_keys = list(data.keys())
            ret = []

            for idx_item in range(0, len(data[data_keys[0]])):
                new_item = defaults.copy()

                if len(combines) > 0 and App.Data.filled(combines, str(idx_item)):
                    new_item = App.Data.combine(new_item, App.Data.get(combines, str(idx_item)), **combine_args)

                for data_key in data_keys:
                    if no_dot:
                        new_item[data_key] = data[data_key][idx_item]
                    else:
                        App.Data.set(new_item, data_key, data[data_key][idx_item])

                ret.append(new_item)

            return ret
        
        @staticmethod
        def hashed(
            key: int,
            value: t.Any, 
            by: t.Optional[t.Union[t.Literal[True], str, t.Sequence[str], t.Callable]] = None,
        ) -> str:
            if isinstance(by, t.Callable):
                return str(App.Caller.call(by, {'args': [value, key]}))

            if by == True or App.blank(by):
                if App.Validate.Data.hashable(value):
                    return str(hash(value))
                else:
                    raise RuntimeError(f'Unhashable item type [{type(value).__name__}]')
            
            by = App.to_enumeratable(by)

            if isinstance(value, t.Mapping) or isinstance(value, object):
                return Convert.To.xxhash('|'.join([App.to_text(App.Pydash.get(value, key_, App.Sentinel.UNSET)) for key_ in by]))
            
            raise RuntimeError(f'Unhashable condition for item type [{type(value).__name__}]')
        
        @staticmethod
        def hash_scrypt(data: str, **kwargs) -> str:
            from passlib.hash import scrypt
            return scrypt.hash(data, **kwargs)
        
        @staticmethod
        def uuid(data: t.Any) -> uuid.UUID:
            return uuid.UUID(hex=App.to_text(data))
        
        class Type:
            @staticmethod
            def name(data: t.Any) -> str:
                return type(data).__name__

            @staticmethod
            def module(data: t.Any) -> str:
                return type(data).__module__
            
            @staticmethod
            def fqn(data: t.Any) -> str:
                data = type(data)
                return f'{data.__module__}.{data.__qualname__}'
            
            @staticmethod
            def module_map(data: t.Union[t.Any, ENUMERATABLE[t.Any]]) -> list[t.Any]:
                
                ret = []

                for item in App.to_enumeratable(data):
                    ret_item = {
                        'item': item,
                        'module': None,
                        'src_file': None,
                        'validate': App.Validate.Data.python_native(item),
                    }
                    
                    try:
                        ret_item['module'] = item.__module__
                    except Exception:
                        pass

                    try:
                        ret_item['src_file'] = inspect.getsourcefile(item)
                    except TypeError:
                        pass

                    ret.append(ret_item)

                return ret
        
        class Callable:
            @staticmethod
            def from_mapping(data: t.Mapping[str, t.Any], **kwargs)-> t.Callable:
                no_dot = kwargs.pop('no_dot', False)
                
                if no_dot:
                    return lambda entry: all([key in entry and entry[key] == val for key, val in data.items()])
                else:
                    return lambda entry: all([App.Pydash.has(entry, key) and App.Pydash.get(entry, key) == val for key, val in data.items()])
                
            @staticmethod
            def signature(callback: t.Callable) -> inspect.Signature:
                return inspect.signature(callback)
            
            @staticmethod
            def sig(callback: t.Callable) -> inspect.Signature:
                return Convert.To.Callable.signature(callback)
            
            @staticmethod
            def caller_config(
                self_: t.Optional[object] = None, 
                with_: ENUMERATABLE[t.Any] = [], 
                *args, 
                **kwargs,
            ):
                if not self_ and len(with_) == 0:
                    return [args, kwargs]
                
                args = list(args or [])
                kwargs = dict(kwargs or {})

                annotation = App.Pydash.get(kwargs, '__caller.bind.annotation', {})
                annotations = App.Pydash.get(kwargs, '__caller.bind.annotations', [])
                
                if self_:
                    annotations.append(self_)
                    if 'context' not in kwargs:
                        try:
                            context = getattr(self_, 'context', App.Sentinel.UNSET)
                        except Exception:
                            context = App.Sentinel.UNSET
                            pass

                        if context != App.Sentinel.UNSET:
                            if context not in args:
                                args.append(context)
                            
                            if not type(context) in annotation and not context in annotations:
                                annotations.append(context)
                
                if len(with_) > 0:
                    annotations.extend(list(with_))
                
                annotations = list(set(annotations))
                kwargs = App.Pydash.set_(kwargs, '__caller.bind.annotation', annotation)
                kwargs = App.Pydash.set_(kwargs, '__caller.bind.annotations', annotations)
                
                return [args, kwargs]
            
            @staticmethod
            def parameters(callback: t.Callable, *kinds: t.Any) -> tt.MappingProxyType[str, inspect.Parameter]:
                ret = Convert.To.Callable.signature(callback).parameters
                
                if len(kinds) > 0:
                    only = set([CallableParameterKind.make(_) for _ in set(kinds)])
                    ret = {name: param for name, param in ret.items() if CallableParameterKind.make(param.kind) in only}

                return tt.MappingProxyType(ret)
            
            @staticmethod
            def params(callback: t.Callable, *args: t.Any) -> tt.MappingProxyType[str, inspect.Parameter]:
                return Convert.To.Callable.parameters(callback, *args)

            @staticmethod
            def segments(callback: t.Callable) -> tt.MappingProxyType[str, t.Any]:
                
                sig = Convert.To.Callable.signature(callback)
                is_named = callback.__name__ != '<lambda>'
                ret = {
                    'name': callback.__name__ if is_named else None,
                    'is': {
                        'named': is_named,
                        'anonymous': not is_named,
                    },
                    'has': {
                        'params': {
                            'pos': 0,
                            'key': 0,
                            'any': 0,
                            'args': 0,
                            'kwargs': 0,
                            'empty': 0,
                        },
                    },
                    'params': [],
                }
                
                for pos, name in enumerate(sig.parameters.keys()):
                    param = sig.parameters[name]
                    type_ = CallableParameterKind.make(param.kind)
                    
                    has_default = App.Validate.Callable.parameter_has(param, 'default')
                    has_annotation = App.Validate.Callable.parameter_has(param, 'annotation')
                    ret['params'].append({
                        'pos': pos,
                        'type': type_,
                        'name': name,
                        'annotation': param.annotation,
                        'default': param.default if has_default else None,
                        'item': param,
                        'kind': param.kind,
                        'has': {
                            'default': has_default,
                            'annotation': has_annotation,
                        },
                    }) 

                    ret['has']['params'][type_] += 1

                return tt.MappingProxyType(ret)
            
            @staticmethod
            def caller_frame_owner(origin: str, max_level: t.Optional[PositiveInt] = None, max_origin: t.Optional[PositiveInt] = 1) -> t.Optional[tt.FrameType]:
                import sys
                
                counter_level = 0
                counter_origin = 0
                level_exec = None
                while True:
                    counter_level += 1
                    try:
                        frame = sys._getframe(counter_level)
                        if frame.f_code.co_name == origin:
                            level_exec = counter_level + 1
                            counter_origin += 1
                            if max_origin and counter_origin == max_origin:
                                break
                    except Exception:
                        break

                    if max_level and max_level == counter_level:
                        break
                
                if level_exec == None:
                    return None
                
                try:
                    return sys._getframe(level_exec)
                except Exception:
                    return None

            @staticmethod
            def caller_segments(container: object) -> tt.MappingProxyType[str, t.Any]:
                import sys
                ret = {
                    'mros': Convert.To.non_native_types(type(container).__mro__),
                    'items': [],
                }

                level = 0
                while True:
                    level += 1
                    if level >= 3:
                        break
                    try:
                        frame = sys._getframe(level)
                        item = {
                            'level': level,
                            'self': frame.f_locals.get('self'),
                            'class': frame.f_locals.get('self').__class__,
                            'caller_code': frame.f_code,
                            'caller_name': frame.f_code.co_name,
                            'indirects': [],
                        }

                        for cls in ret['mros']:
                            indirect = cls.__dict__.get(item['caller_name'])
                            if indirect:
                                item['indirects'].append({'class': indirect.__class__, 'code': getattr(indirect, '__code__', None)})
                            
                        ret['items'].append(tt.MappingProxyType(item))
                    except Exception:
                        break
                
                return tt.MappingProxyType(ret)
        
        class Net:
            class IP:
                @staticmethod
                def safe(
                    data: t.Any
                ) -> t.Optional[netaddr.IPNetwork]:
                    if isinstance(data, netaddr.IPNetwork):
                        return data

                    try:
                        return netaddr.IPNetwork(App.to_text(data))
                    except Exception:
                        pass

                    return None
                
                @staticmethod
                def raw_safe(
                    data: t.Any
                ) -> t.Optional[ipaddress.IPv4Interface | ipaddress.IPv6Interface | ipaddress.IPv4Network | ipaddress.IPv6Network]:
                    if isinstance(data, (ipaddress.IPv4Network, ipaddress.IPv6Network, ipaddress.IPv4Interface | ipaddress.IPv6Interface)):
                        return data
                    
                    data = App.to_text(data)
                    try:
                        return ipaddress.ip_interface(data)
                    except Exception:
                        pass
                    
                    try:
                        return ipaddress.ip_network(data)
                    except Exception:
                        pass

                    return None
                
                @staticmethod
                def address(data: t.Any) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
                    if isinstance(data, (ipaddress.IPv4Address, ipaddress.IPv6Address)):
                        return data
                    
                    return ipaddress.ip_address(App.to_text(data))
                
                @staticmethod
                def interface(data: t.Any) -> ipaddress.IPv4Interface | ipaddress.IPv6Interface:
                    if isinstance(data, (ipaddress.IPv4Interface, ipaddress.IPv6Interface)):
                        return data
                    
                    return ipaddress.ip_interface(App.to_text(data))
                
                @staticmethod
                def network(data: t.Any) -> ipaddress.IPv4Network | ipaddress.IPv6Network:
                    if isinstance(data, (ipaddress.IPv4Network, ipaddress.IPv6Network)):
                        return data
                    
                    return ipaddress.ip_network(App.to_text(data))

        class Ansible:
            @staticmethod
            def __storage(data: t.Any) -> t.Any:
                if App.Validate.Ansible.intermediate_mapping(data) and not isinstance(data, dict):
                    if App.Validate.Data.has_method(data, 'to_dict'):
                        return data.to_dict()
                    else:
                        return dict(data)
                elif App.Validate.Ansible.intermediate_iterable(data) and not isinstance(data, list):
                    if App.Validate.Data.has_method(data, 'to_list'):
                        return data.to_list() #type: ignore[assignment]
                    else:
                        return list(data)
                else:
                    return data
                
            @staticmethod
            def storage(data: t.Any) -> t.Any:
                App.Data.walk_values_deep(data, Convert.To.Ansible.__storage)
                return data
            
            @staticmethod
            def trusted_template(*args, **kwargs) -> t.Any:
                return App.AnsibleTemplate.trust_as_template(*args, **kwargs)
            
            @staticmethod
            def ipaddr(value, query: str = ''):
                return App.resolve('ansible_collections.ansible.utils.plugins.plugin_utils.base.ipaddr_utils.ipaddr')(value, query)
        
        class Model:
            @staticmethod
            def field_params(
                *, 
                default: t.Any = dt.MISSING,
                default_factory: t.Any = dt.MISSING,
                init: bool = True, 
                repr: bool = True,
                hash: t.Any = None,
                compare: bool = True,
                metadata: t.Optional[t.Mapping[t.Any, t.Any]] = None, 
                kw_only: bool = False, 
                **kwargs,
            ) -> dict[str, t.Any]:
                
                locals_ = locals()
                params = {}
                for key_ in ['default', 'default_factory', 'init', 'repr', 'hash', 'compare', 'metadata', 'kw_only']:
                    params[key_] = locals_[key_]
                
                if not isinstance(params['metadata'], t.Mapping):
                    params['metadata'] = {}

                params['metadata'] = dict(params['metadata'])
                for key_, val_ in (kwargs['kwargs'] if 'kwargs' in kwargs else kwargs).items():
                    params['metadata'][key_] = val_

                if params['metadata'].get('hidden', False) == True:
                    params['repr'] = False
                
                return params
    
        class Fs:
            class Path:
                @staticmethod
                def joined(*args, **kwargs) -> str:
                    normalize = kwargs.pop('normalize', True)
                    
                    args = list(args)
                    for idx in range(0, len(args)):
                        args[idx] = str(args[idx]).strip().rstrip(os.sep).strip()

                    ret = os.path.join(*args)
                    if normalize:
                        ret = os.path.normpath(ret)

                    return str(ret)
            
                @staticmethod
                def parent(path: pathlib.Path | str) -> str:
                    return str(pathlib.Path(path).parent)
        
        class Process:
            @staticmethod
            def concurrent_sh(temp_path: str, commands: ENUMERATABLE[str]) -> str:
                base = {
                    'cmd': '{cmd} >{out} 2>{err} & {v_pid}=$!',
                    'wait': 'wait "${{{v_pid}}}"; {v_rc}=$?',
                    'json': '{\\"idx\\":%s,\\"cmd\\":\\"%s\\",\\"pid\\":%s,\\"rc\\":%s,\\"out\\":\\"%s\\",\\"err\\":\\"%s\\"}',
                    'vars': '"{idx}" "{cmd_b64}" "${{{v_pid}}}" "${{{v_rc}}}" "$(cat "{out}" | base64 -w 0)" "$(cat "{err}" | base64 -w 0)"',
                    'output': 'printf "[{json}]" {vars}'
                }

                ret = {
                    'cmd': [],
                    'wait': [],
                    'vars': [],
                }

                for idx, cmd in enumerate(commands):
                    idx = str(idx)
                    formatter = {
                        'cmd': str(cmd).strip(),
                        'cmd_b64': App.Convert.To.base64(str(cmd).strip()),
                        'idx': idx,
                        'tmp': temp_path,
                        'out': App.Utils.Fs.Path.join(temp_path, f'{idx}.out'),
                        'err': App.Utils.Fs.Path.join(temp_path, f'{idx}.err'),
                        'v_pid': f'pid{idx}',
                        'v_rc': f'rc{idx}',
                    }
                    
                    ret['cmd'].append(base['cmd'].format(**formatter))
                    ret['wait'].append(base['wait'].format(**formatter))
                    ret['vars'].append(base['vars'].format(**formatter))
                
                lines = [
                    '#!/usr/bin/env bash',
                    '',
                    'set -euo pipefail',
                    '',
                    '('
                ]

                lines.extend(ret['cmd'])
                lines.append('')
                lines.extend(ret['wait'])
                lines.append('')
                lines.append(base['output'].format(**{
                    'json': ','.join([base['json']] * len(ret['vars'])),
                    'vars': ' '.join(ret['vars']),
                }))
                lines.append(')')
                
                return "\n".join(lines)

    class From:
        @staticmethod
        def type_(a: t.Any, b: t.Any) -> t.Any:
            return type(a)(b)
        
        @staticmethod
        def json(data: t.Any, **kwargs):
            from json import loads
            return loads(data, **kwargs)

        @staticmethod
        def yaml(data: t.Any):
            from yaml import safe_load
            return safe_load(data)

        @staticmethod
        def lua(data: t.Any, **kwargs):
            from luadata import unserialize
            return unserialize(data, **kwargs)

        @staticmethod
        def toml(data: t.Any):
            from tomlkit import parse
            return parse(data)
        
        @staticmethod
        def base64(data: t.Any, **kwargs) -> str | bytes:
            from base64 import b64decode
            decode_as = kwargs.pop('decode', 'utf-8')

            ret = b64decode(App.to_text(data), **kwargs)

            if isinstance(decode_as, str) and decode_as.strip() != '':
                return ret.decode(decode_as)
            
            return ret
        
        @staticmethod
        def items_(
            data: t.Sequence[t.Mapping[str, t.Any]],
            key_name: str = 'key',
            value_name: str = 'value',
            **kwargs,
        ) -> dict[str, t.Any]:
            default_key_prefix = kwargs.pop('default_key_prefix', 'unknown')
            default_value = kwargs.pop('default_value')
            default_key = f'{default_key_prefix}_{App.Sentinel.UNSET}'
            
            ret = {}
            for item in data:
                App.Pydash.set_(ret, App.Pydash.get(item, key_name, default_key), App.Pydash.get(item, value_name, default_value))

            return ret
        
        @staticmethod
        def querystring(data: str, **kwargs) -> dict:
            return urllib.parse.parse_qs(data, **kwargs)
        
        @staticmethod
        def cli(data: t.Any, **kwargs) -> t.Any:
            
            as_iterable = kwargs.get('iterable', False) == True
            as_stripped = kwargs.get('stripped', False) == True
            data = App.to_text(data)
            stripped = data.strip().strip('\'"')
            ret = str(stripped if as_stripped else data)

            if App.Validate.Data.json(data):
                return Convert.From.json(data)
            elif App.Validate.Data.yaml(data):
                return Convert.From.yaml(data)
            elif as_iterable and ',' in data:
                return [x for x in ret.split(',') if x.strip() != '']
            elif as_iterable:
                return App.to_enumeratable(ret)
            
            return ret

        @staticmethod
        def __template(
            templar, 
            data: t.Any, 
            path: t.Sequence[str | int], 
            omitted: list[str], 
            **kwargs
        ) -> t.Any:
            if App.Validate.Ansible.omitted(data):
                path = App.data_path(*path)
                omitted.append(path)
                return data

            if isinstance(data, str) and App.Validate.Ansible.trusted_template(data):
                data = Convert.To.Ansible.trusted_template(data)
            
            data = templar.template(data, **kwargs)
            
            if isinstance(data, t.Mapping):
                return dict(data)
            elif not isinstance(data, (str, bytes)) and isinstance(data, t.Sequence):
                return list(data)
            else:
                return data

        @staticmethod
        def template(templar, data, **kwargs)-> t.Any:
            extra_vars = kwargs.pop('extra_vars', {})
            remove_extra_vars = kwargs.pop('remove_extra_vars', True) != False
            
            for var_key, var_value in extra_vars.items():
                templar.available_variables[var_key] = var_value
            
            is_iterable = isinstance(data, t.Iterable)
            
            if not is_iterable:
                data = [data]

            omitted = []
            App.Pydash.map_values_deep(
                data, 
                lambda value_, path: Convert.From.__template(templar, value_, path, omitted, **kwargs)
            )

            if App.filled(omitted):
                App.Data.unset(data, *sorted(omitted, reverse=True))

            if not is_iterable:
                data = data[0] #type: ignore[assignment]
            
            if remove_extra_vars:
                for var_key, var_value in extra_vars.items():
                    del templar.available_variables[var_key]
            
            if isinstance(data, t.Mapping):
                return dict(data)
            elif isinstance(data, (set, list, tuple)):
                return App.to_enumeratable(data)
            else:
                return data
            
    ### BEGIN: Net

        




    # @staticmethod
    # def as_ip_segments(data: str)-> dict:
    #     type_ = Ansible.utils_ipaddr(data, 'type')
    #     type_ = 'addr' if type_ == 'address' else ('net' if type_ == 'network' else None)
        
    #     net = Ansible.utils_ipaddr(data, 'network/prefix')
    #     if net and data == net:
    #         cidr = net
    #         addr = Str.before(cidr, '/')
    #         addr_net = addr
    #     else:
    #         cidr = Ansible.utils_ipaddr(data, 'address/prefix')
    #         addr = Ansible.utils_ipaddr(data, 'address')
    #         addr_net = Ansible.utils_ipaddr(net, 'address') if net else None

    #     v4 = Ansible.utils_ipaddr(data, 'ipv4')
    #     v6 = Ansible.utils_ipaddr(data, 'ipv6')
    #     proto = 'v6' if v6 in [data, cidr, addr] else ('v4' if v4 in [data, cidr, addr] else None)

    #     pub = Ansible.utils_ipaddr(addr, 'public') if addr else None
    #     pri = Ansible.utils_ipaddr(addr, 'private') if addr else None

    #     size_net = Ansible.utils_ipaddr(net, 'size') if net else None
    #     host_cidr = Ansible.utils_ipaddr(data, 'host/prefix')
    #     return {
    #         'raw': data,
    #         'type': type_,
    #         'addr': addr,
    #         'cidr': cidr,
    #         'prefix': Ansible.utils_ipaddr(data, 'prefix'),
    #         'proto': proto,
    #         'ctrl': {
    #             'v4': proto == 'v4',
    #             'v6': proto == 'v6',
    #             'pub': pub in [data, cidr, addr],
    #             'pri': pri in [data, cidr, addr],
    #             'valid': Validate.filled(type_) and Validate.filled(proto),
    #         },
    #         'net': {
    #             'addr': addr_net,
    #             'cidr': net,
    #             # 'subnet': Ansible.utils_ipaddr(net, 'subnet') if net else None,
    #             'size': size_net,
    #             'mask': Ansible.utils_ipaddr(net, 'netmask') if net else None,
    #             'broadcast': Ansible.utils_ipaddr(net, 'broadcast') if net else None,
    #         },
    #         'host': {
    #             'addr': Ansible.utils_ipaddr(host_cidr, 'address') if host_cidr else None,
    #             'cidr': host_cidr,
    #         },
    #         'wrap': {
    #             'addr': Ansible.utils_ipaddr(addr, 'wrap') if addr else None,
    #             'cidr': Ansible.utils_ipaddr(cidr, 'wrap') if cidr else None,
    #         },
    #         'first': {
    #             'addr': Ansible.utils_ipaddr(Ansible.utils_ipaddr(net, '1'), 'address') if net else None,
    #             'cidr': Ansible.utils_ipaddr(net, '1') if net else None,
    #             'usable': Ansible.utils_ipaddr(net, 'first_usable') if net else None,
    #         },
    #         'last': {
    #             'addr': Ansible.utils_ipaddr(Ansible.utils_ipaddr(net, '-1'), 'address') if net else None,
    #             'cidr': Ansible.utils_ipaddr(net, '-1') if net else None,
    #             'usable': Ansible.utils_ipaddr(net, 'last_usable') if net else None,
    #         },
    #         'range': {
    #             'usable': str(Ansible.utils_ipaddr(net, 'range_usable')).split('-', 2) if net and size_net and size_net > 1 else None,
    #         }
    #     }

    # @staticmethod
    # def as_ip_segments_validated(data, on_invalid: t.Optional[t.Callable] = None, **kwargs)-> list:
    #     ret = Data.map(Convert.to_iterable(data), lambda ip_: Convert.as_ip_segments(ip_))

    #     if Validate.filled(ret) and Validate.filled(on_invalid):
    #         for idx, item in enumerate(ret):
    #             if Data.get(item, 'ctrl.valid') == True:
    #                 continue
                
    #             if on_invalid:
    #                 e = Utils.call(on_invalid, item, idx)
    #                 if Validate.is_exception(e):
    #                     raise e
            
    #     return list(ret)

    # @staticmethod
    # def as_ip_merged_cidrs(value, action="merge"):
    #     if not hasattr(value, "__iter__"):
    #         raise ValueError("cidr_merge: expected iterable, got " + repr(value))

    #     if action == "merge":
    #         try:
    #             return [str(ip) for ip in netaddr.cidr_merge(value)]
    #         except Exception as e:
    #             raise ValueError("cidr_merge: error in netaddr:\n%s" % e)

    #     elif action == "span":
    #         # spanning_cidr needs at least two values
    #         if len(value) == 0:
    #             return None
    #         elif len(value) == 1:
    #             try:
    #                 return str(netaddr.IPNetwork(value[0]))
    #             except Exception as e:
    #                 raise ValueError("cidr_merge: error in netaddr:\n%s" % e)
    #         else:
    #             try:
    #                 return str(netaddr.spanning_cidr(value))
    #             except Exception as e:
    #                 raise ValueError("cidr_merge: error in netaddr:\n%s" % e)
    #     elif action == "collapse":
    #         networks = list(set([netaddr.IPNetwork(ip) for ip in value]))
    #         ret = [
    #             net for net in networks
    #             if not any(
    #                 (net != other) and (net.first >= other.first and net.last <= other.last)
    #                 for other in networks
    #             )
    #         ]

    #         return [str(net_) for net_ in ret]

    #     else:
    #         raise ValueError("cidr_merge: invalid action '%s'" % action)
    # ### END: Net

    # ### BEGIN: Roles
    #     @staticmethod
    #     def from_file_known_hosts(file_content: str)-> list[dict[str,str]]:
    #         import re
    #         ret = []

    #         for line in iter(str(file_content).splitlines()):
    #             normalised = re.sub(r'\s+', ' ', str(line).strip())
    #             segments = list(normalised.split(maxsplit=2))
    #             hash_ = str(Data.get(segments, '0', ''))
    #             type_ = str(Data.get(segments, '1', ''))
    #             key_ = str(Data.get(segments, '2', ''))

    #             if Validate.blank(hash_) or Validate.blank(type_) or Validate.blank(key_) or not type_.startswith('ssh-'):
    #                 ret.append({'raw': line})
    #                 continue

    #             if hash_.startswith('|1|'):
    #                 hash_segments = list(Str.chop_start(hash_, '|1|').split(sep='|', maxsplit=2))
    #                 hmac_key = str(Data.get(hash_segments, '0', ''))
    #                 hmac_hash = str(Data.get(hash_segments, '1', ''))
    #                 if Validate.blank(hmac_key) or Validate.blank(hmac_hash):
    #                     raise ValueError(f'Unable to resolve known_hosts hash [{hash_}]')

    #                 item = {
    #                     'hmac_key': hmac_key,
    #                     'hash': hmac_hash,
    #                 }
    #             else:
    #                 item = {
    #                     'host': hash_
    #                 }
                
    #             item['type'] = type_
    #             item['key'] = key_
    #             ret.append(item)
            
    #         return ret
    ### END: Roles

    ### BEGIN: Callable
        
    ### END: Callable