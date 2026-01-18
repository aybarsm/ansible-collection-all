### BEGIN: Imports
from ansible_collections.aybarsm.all.plugins.module_utils.app import (
    t, pathlib, ipaddress, io, 
    ENUMERATABLE, PositiveInt, 
    App,
)
# from ansible_collections.aybarsm.utils.plugins.module_utils.support.misc import (
#     Separator,
# )
# from ansible_collections.aybarsm.utils.plugins.module_utils.support.net import (
#     IPScope, IPVersion, IP, 
# )
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Utils:
    @staticmethod
    def dump(*args, **kwargs) -> None:
        is_consolidate = kwargs.pop('consolidate', False) == True
        consolidated = {}

        if App.Validate.Ansible.env():
            buffer = io.StringIO()
            console = App.RichConsole.Console(file=buffer, force_terminal=False)

            for idx, arg in enumerate(args):
                if is_consolidate:
                    consolidated[str(idx)] = arg
                else:
                    console.print(App.RichPretty.Pretty(arg, **kwargs))
            
            if is_consolidate:
                console.print(App.RichPretty.Pretty(consolidated, **kwargs))

            Utils.Ansible.display(buffer.getvalue())
        else:
            for idx, arg in enumerate(args):
                if is_consolidate:
                    consolidated[str(idx)] = arg
                else:
                    App.RichPretty.pprint(arg, **kwargs)
            
            if is_consolidate:
                App.RichPretty.pprint(consolidated, **kwargs)

    @staticmethod
    def dd(*args, **kwargs) -> None:
        Utils.dump(*args, **kwargs)
        exit(0)
    
    @staticmethod
    def raise_if(condition: t.Any, message: str, err: type[Exception] = RuntimeError) -> None:
        if App.value(condition):
            raise err(message)
    
    @staticmethod
    def resolve(data: t.Any, default: t.Any = App.Sentinel.UNSET, **kwargs) -> t.Any:
        ret = App.Sentinel.UNSET
        
        if isinstance(data, str):
            for method in ['json', 'yaml', 'lua', 'toml']:
                if getattr(App.Validate.Data, method)(data):
                    ret = getattr(App.Convert.From, method)(data, **kwargs)
        
        if ret != App.Sentinel.UNSET:
            return ret
        
        return default if default != App.Sentinel.UNSET else data

    class Fs:
        @staticmethod
        def read(path: pathlib.Path | str, **kwargs) -> str:
            return pathlib.Path(path).read_text(**kwargs)

        @staticmethod
        def read_bytes(path: pathlib.Path | str, **kwargs) -> bytes:
            return pathlib.Path(path).read_bytes(**kwargs)

        @staticmethod
        def write(path: pathlib.Path | str, data: str | bytes, **kwargs) -> None:
            path = pathlib.Path(path)
            overwrite = kwargs.pop('overwrite', False) == True
            
            if path.exists() and not overwrite:
                raise ValueError(f'File [{str(path)}] already exists.')
            
            if isinstance(data, str):
                path.write_text(str(data), **kwargs)
            else:
                path.write_bytes(data, **kwargs)
        
        class Path:
            @staticmethod
            def join(*args, normalise: bool = True):
                import os
                
                args = list(args)
                for idx in range(0, len(args)):
                    args[idx] = str(args[idx]).strip().rstrip(os.sep).strip()

                ret = os.path.join(*args)
                if normalise:
                    ret = os.path.normpath(ret)

                return str(ret)

            @staticmethod
            def ensure_exists(
                path: pathlib.Path | str, 
                is_dir: bool, 
                mode: t.Optional[PositiveInt] = None
            ) -> None:
                path = pathlib.Path(path)
                
                if path.exists():
                    return None
                
                if is_dir:
                    mode = mode or 511
                    path.mkdir(mode=mode, parents=True, exist_ok=True)
                else:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    mode = mode or 438
                    path.touch(mode=mode, exist_ok=True)
    
        class Load:
            @staticmethod
            def dynamic(path: pathlib.Path | str, **kwargs):
                return Utils.resolve(Utils.Fs.read(path), **kwargs)
            
            @staticmethod
            def json(path: pathlib.Path | str, **kwargs):
                return App.Convert.From.json(Utils.Fs.read(path), **kwargs)
            
            @staticmethod
            def yaml(path: pathlib.Path | str, **kwargs):
                return App.Convert.From.yaml(Utils.Fs.read(path), **kwargs)
            
            @staticmethod
            def lua(path: pathlib.Path | str, **kwargs):
                return App.Convert.From.lua(Utils.Fs.read(path), **kwargs)
            
            @staticmethod
            def toml(path: pathlib.Path | str, **kwargs):
                return App.Convert.From.toml(Utils.Fs.read(path), **kwargs)
        
        class Save:
            @staticmethod
            def __prepare_parsable(data: t.Any, as_: t.Literal['json', 'yaml', 'lua', 'toml'], **kwargs) -> list:
                as_primitive = kwargs.pop('primitive', False) == True
                if as_primitive:
                    data = App.Convert.To.primitive(data)

                kwargs_write = App.Data.pick(kwargs, 'encoding', 'errors', 'newline', pop=True)
                if 'newline' in kwargs_write:
                    del kwargs_write['newline']
                
                data = getattr(App.Convert.To, as_)(data, **kwargs)
                return [data, kwargs_write]
                
            @staticmethod
            def json(data: t.Any, path: pathlib.Path | str, **kwargs) -> None:
                data, kwargs_write = Utils.Fs.Save.__prepare_parsable(data, 'json', **kwargs)
                Utils.Fs.write(path, data, **kwargs_write)
            
            @staticmethod
            def yaml(data: t.Any, path: pathlib.Path | str, **kwargs) -> None:
                data, kwargs_write = Utils.Fs.Save.__prepare_parsable(data, 'yaml', **kwargs)
                Utils.Fs.write(path, data, **kwargs_write)
            
            @staticmethod
            def lua(data: t.Any, path: pathlib.Path | str, **kwargs) -> None:
                data, kwargs_write = Utils.Fs.Save.__prepare_parsable(data, 'lua', **kwargs)
                Utils.Fs.write(path, data, **kwargs_write)
            
            @staticmethod
            def toml(data: t.Any, path: pathlib.Path | str, **kwargs) -> None:
                data, kwargs_write = Utils.Fs.Save.__prepare_parsable(data, 'toml', **kwargs)
                Utils.Fs.write(path, data, **kwargs_write)
    class Net:
        class IP:
            @staticmethod
            def subnets_collapse(
                data: ENUMERATABLE[ipaddress._BaseNetwork | ipaddress._BaseAddress | str], 
                **kwargs
            ) -> list:
                scope = IPScope.make(kwargs.pop('scope', 'any'))
                version = IPVersion.make(kwargs.pop('version', 'any'))
                
                ret = []

                for subnet in data:
                    addr = App.Convert.To.Net.IP.address(subnet)
                    
                    if (only_private and Validate.is_ip_public(addr)) or (only_public and Validate.is_ip_private(addr)):
                        continue

                    if (only_v4 and Validate.is_ip_v6(addr)) or (only_v6 and Validate.is_ip_v4(addr)):
                        continue

                    supernets = list(set(data) - set([subnet]))
                    if not any([App.Validate.Net.IP.subnet_of(subnet, supernet) for supernet in supernets]):
                        ret.append(subnet)

                return list(set(ret))
    
    class Object:
        @staticmethod
        def primary_child(self_: object, parent: type) -> bool | type:
            if self_.__class__ is parent:
                return True

            mros = type(self_).__mro__
            for idx, mro in enumerate(mros):
                if not isinstance(mro, object):
                    break
                
                if mro is parent:
                    return mros[idx - 1]
            
            return False
    
    class Ansible:
        @staticmethod
        def display(*args, **kwargs):
            verbosity = int(kwargs.pop('verbosity', 0))
            return App.AnsibleDisplay(verbosity).display(*args, **kwargs)
# ### BEGIN: FS
    



#     @staticmethod
#     def fs_ensure_directory_exists(path: pathlib.Path|str)-> None:
#         pathlib.Path(path).mkdir(parents=True, exist_ok=True)



#     @staticmethod
#     def fs_top_level_dirs(paths: str|t.Sequence[str], *args: str)-> list[str]:
#         import os

#         paths = list(paths)
#         if Validate.filled(args):
#             paths.extend(args)
        
#         paths = list(set(paths))

#         if Validate.blank(paths):
#             return []

#         ret = []

#         norm_paths = sorted(set(os.path.normpath(p) for p in paths), key=lambda p: p.count(os.sep), reverse=True)
#         for path in norm_paths:
#             if not any(os.path.commonpath([path, existing]) == path for existing in ret):
#                 ret.append(path)

#         return ret
# ### END: FS

# ### BEGIN: Net
    
# ### END: Net

# ### BEGIN: Date Time
#     @staticmethod
#     def ensure_utc_timezone(timestamp: datetime.datetime) -> datetime.datetime:
#             if timestamp.tzinfo is datetime.timezone.utc:
#                 return timestamp
#             if timestamp.tzinfo is None:
#                 return timestamp.replace(tzinfo=datetime.timezone.utc)
#             return timestamp.astimezone(datetime.timezone.utc)

#     @staticmethod
#     def remove_timezone(timestamp: datetime.datetime) -> datetime.datetime:
#             # Convert to native datetime object
#             if timestamp.tzinfo is None:
#                 return timestamp
#             if timestamp.tzinfo is not datetime.timezone.utc:
#                 timestamp = timestamp.astimezone(datetime.timezone.utc)
#             return timestamp.replace(tzinfo=None)

#     @staticmethod
#     def datetime_add_or_remove_timezone(
#         timestamp: datetime.datetime, *, with_timezone: bool
#     ) -> datetime.datetime:
#         return (
#             Utils.ensure_utc_timezone(timestamp) if with_timezone else Utils.remove_timezone(timestamp)
#         )
# ### END: Date Time

# ### BEGIN: Crypto
#     @staticmethod
#     def crypto_convert_relative_to_datetime(
#         relative_time_string: str,
#         *,
#         with_timezone: bool = False,
#         now: datetime.datetime | None = None,
#     ) -> datetime.datetime | None:
#         import re
#         parsed_result = re.match(
#             r"^(?P<prefix>[+-])((?P<weeks>\d+)[wW])?((?P<days>\d+)[dD])?((?P<hours>\d+)[hH])?((?P<minutes>\d+)[mM])?((?P<seconds>\d+)[sS]?)?$",
#             relative_time_string,
#         )

#         if parsed_result is None or len(relative_time_string) == 1:
#             # not matched or only a single "+" or "-"
#             return None

#         offset = datetime.timedelta(0)
#         if parsed_result.group("weeks") is not None:
#             offset += datetime.timedelta(weeks=int(parsed_result.group("weeks")))
#         if parsed_result.group("days") is not None:
#             offset += datetime.timedelta(days=int(parsed_result.group("days")))
#         if parsed_result.group("hours") is not None:
#             offset += datetime.timedelta(hours=int(parsed_result.group("hours")))
#         if parsed_result.group("minutes") is not None:
#             offset += datetime.timedelta(minutes=int(parsed_result.group("minutes")))
#         if parsed_result.group("seconds") is not None:
#             offset += datetime.timedelta(seconds=int(parsed_result.group("seconds")))

#         if now is None:
#             now = Factory.ts() #type: ignore
#         else:
#             now = Utils.datetime_add_or_remove_timezone(now, with_timezone=with_timezone)

#         if parsed_result.group("prefix") == "+":
#             return now + offset #type: ignore
#         return now - offset #type: ignore

#     @staticmethod
#     def crypto_get_relative_time_option(
#         input_string: str,
#         *,
#         input_name: str,
#         with_timezone: bool = False,
#         now: datetime.datetime | None = None,
#     ) -> datetime.datetime:
#         """
#         Return an absolute timespec if a relative timespec or an ASN1 formatted
#         string is provided.

#         The return value will be a datetime object.
#         """
#         result = Convert.to_text(input_string)
#         if result is None:
#             raise ValueError(
#                 f'The timespec "{input_string}" for {input_name} is not valid'
#             )
#         # Relative time
#         if result.startswith("+") or result.startswith("-"):
#             res = Utils.crypto_convert_relative_to_datetime(result, with_timezone=with_timezone, now=now)
#             if res is None:
#                 raise ValueError(
#                     f'The timespec "{input_string}" for {input_name} is invalid'
#                 )
#             return res
#         # Absolute time
#         for date_fmt, length in [
#             (
#                 "%Y%m%d%H%M%SZ",
#                 15,
#             ),  # this also parses '202401020304Z', but as datetime(2024, 1, 2, 3, 0, 4)
#             ("%Y%m%d%H%MZ", 13),
#             (
#                 "%Y%m%d%H%M%S%z",
#                 14 + 5,
#             ),  # this also parses '202401020304+0000', but as datetime(2024, 1, 2, 3, 0, 4, tzinfo=...)
#             ("%Y%m%d%H%M%z", 12 + 5),
#         ]:
#             if len(result) != length:
#                 continue
#             try:
#                 res = datetime.datetime.strptime(result, date_fmt)
#             except ValueError:
#                 pass
#             else:
#                 return Utils.datetime_add_or_remove_timezone(res, with_timezone=with_timezone)

#         raise ValueError(
#             f'The time spec "{input_string}" for {input_name} is invalid'
#         )
# ### END: Crypto

# ### BEGIN: Generic
#     @staticmethod
#     def class_get_mro(self_: object):
#         return 

#     @staticmethod
#     def class_get_primary_child(self_: object, parent: type) -> bool | object:
#         if self_.__class__ is parent:
#             return True

#         mros = type(self_).__mro__
#         for idx, mro in enumerate(mros):
#             if not Validate.is_object(mro):
#                 break
            
#             if mro is parent:
#                 return mros[idx - 1]
        
#         return False
        
#     @staticmethod
#     def when(condition: t.Any, context: t.Any, default: t.Any = None):
#         if callable(condition):
#             condition = condition()

#         if condition:
#             return Convert.to_value(context, condition)
#         else:
#             return Convert.to_value(default, condition)
# ### END: Generic