from typing import Any, overload, Union
from pathlib import Path

class Helper:
    @staticmethod
    def callable_signature(callback):
        import inspect
        return inspect.signature(callback)
    
    @staticmethod
    def positional_argument_count(callback):
        import inspect
        sig = inspect.signature(callback)
        return int(sum(
            1 for param in sig.parameters.values()
            if param.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ))
    
    @staticmethod
    def required_positional_argument_count(callback):
        import inspect
        sig = inspect.signature(callback)
        return int(sum(
            1 for param in sig.parameters.values()
            if param.default == inspect.Parameter.empty and
            param.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        ))
        
    @staticmethod
    def callable_args_name(data):
        import inspect
        
        sig = inspect.signature(data)
        for name, param in sig.parameters.items():
            if param.kind == inspect.Parameter.VAR_POSITIONAL:
                return name
        
        return None

    @staticmethod
    def callable_kwargs_name(data):
        import inspect
        
        sig = inspect.signature(data)
        for name, param in sig.parameters.items():
            if param.kind == inspect.Parameter.VAR_KEYWORD:
                return name
        
        return None
    
    @staticmethod
    def callback(callback, *args, **kwargs):
        if Helper.callable_args_name(callback) == None:
            take = int(min([len(list(args)), Helper.positional_argument_count(callback)]))
            args = list(list(args)[:take])

        return callback(*args, **kwargs) if Helper.callable_kwargs_name(callback) != None else callback(*args)
    
    @staticmethod
    def join_paths(*args, **kwargs):
        import os

        normalize = kwargs.pop('normalize', True)
        
        args = list(args)
        for idx in range(0, len(args)):
            args[idx] = str(args[idx]).strip().rstrip(os.sep).strip()

        ret = os.path.join(*args)
        if normalize:
            ret = os.path.normpath(ret)

        return str(ret)
    
    @staticmethod
    def realpath(path):
        import os
        return os.path.realpath(path)
    
    @staticmethod
    def resolve_path(path, **kwargs):
        if kwargs.get('realpath', False):
            path = Helper.realpath(path)
        return path
    
    @staticmethod
    def dump(*args, **kwargs):
        from ansible.utils.display import Display
        from rich.console import Console
        from rich.pretty import Pretty
        import io
        buffer = io.StringIO()
        console = Console(file=buffer, force_terminal=False)
        for arg in args:
            console.print(Pretty(arg, **kwargs))

        display = Display()
        display.display(buffer.getvalue())
    
    @staticmethod
    def ts(**kwargs):
        from datetime import datetime, timezone
        ts = datetime.now(timezone.utc)
        mod = kwargs.get('mod', '')
        
        if mod in ['str', 'string']:
            return str(ts.strftime("%Y-%m-%dT%H:%M:%SZ"))
        elif mod == 'safe':
            return str(ts.strftime("%Y%m%dT%H%M%SZ"))
        elif mod == 'long':
            return str(ts.strftime("%Y-%m-%dT%H:%M:%S") + f".{ts.microsecond * 1000:09d}Z")
        elif mod == 'long_safe':
            return str(ts.strftime("%Y%m%dT%H%M%S") + f".{ts.microsecond * 1000:09d}Z")
        else:
            return ts
    
    @staticmethod
    def placeholder(randLen = 32, **kwargs):
        import string, random, math
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str
        now = Helper.ts()

        ret = str('|'.join([
            ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.ceil(randLen/2))),
            now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond * 1000:09d}Z", #type: ignore
            ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.floor(randLen/2)))
        ]))

        mod = kwargs.get('mod', '')
        
        if mod in ['hash', 'hashed']:
            return Str.to_md5(ret)
        else:
            return ret
    
    @staticmethod
    def uuid(**kwargs):
        import uuid
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate

        ver = kwargs.get('ver', 4)
        if ver not in [1, 3, 4, 5]:
            raise ValueError(f'Invalid uuid version [{ver}]')
        
        namespace = kwargs.get('namespace', '')
        name = kwargs.get('name', '')
        if ver in [3, 5] and (Validate.blank(namespace) or Validate.blank(name)):
            raise ValueError(f'uuid version [{ver}] requires namespace and name')
        
        raw = kwargs.get('raw', False)
        
        if ver == 1:
            ret = uuid.uuid1()
        elif ver == 3:
            ret = uuid.uuid3(namespace, name)
        elif ver == 4:
            ret = uuid.uuid4()
        elif ver == 5:
            ret = uuid.uuid5(namespace, name)
        
        return ret if raw == True else str(ret)
    
    @staticmethod
    def ensure_directory_exists(path: Union[Path, str]) -> None:
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
    
    @staticmethod
    def path_tmp(path:str, *args, **kwargs) -> str:
        import tempfile
        from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
        is_dir = kwargs.pop('dir', False)
        args = list(args)
        ensure_directory_exists = is_dir or len(args) > 0
        args = [tempfile.gettempdir(), path] + args
        ret = Helper.join_paths(*args)
        
        if ensure_directory_exists:
            path_dir = ret if is_dir else Filter.dirname(ret)
            Helper.ensure_directory_exists(path_dir)
        
        return ret
    
    # @staticmethod
    # def load_json_from_path(path: Union[Path, str]) -> str:
    #     import tempfile
    #     from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
    #     is_dir = kwargs.pop('dir', False)
    #     args = list(args)
    #     ensure_directory_exists = is_dir or len(args) > 0
    #     args = [tempfile.gettempdir(), path] + args
    #     ret = Helper.join_paths(*args)
        
    #     if ensure_directory_exists:
    #         path_dir = ret if is_dir else Filter.dirname(ret)
    #         Helper.ensure_directory_exists(path_dir)
        
    #     return ret