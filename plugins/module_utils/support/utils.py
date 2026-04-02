### BEGIN: Imports
import typing as t
import io, pathlib
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    filled, is_ansible_env, sentinel, 
)
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Utils:
    @staticmethod
    def tap_(value: t.Any, callback: t.Callable) -> t.Any:
        callback(value)
        return value
    
    @staticmethod
    def with_(value: t.Any, callback: t.Callable) -> t.Any:
        return callback(value)
    
    @staticmethod
    def value(data: t.Any) -> t.Any:
        return data() if callable(data) else data
    
    @staticmethod
    def raise_if(condition: t.Any, message: str, err: type[Exception] = RuntimeError) -> None:
        if Utils.value(condition):
            raise err(message)
    
    @staticmethod
    def architecture(arch: str) -> dict[str, str]:
        alt_ = arch
        apt_ = arch

        if arch == 'x86_64':
            alt_ = 'amd64'
            apt_ = 'amd64'
        elif arch == 'aarch64':
            alt_ = 'arm64'
            apt_ = 'arm64'
        elif arch == 'armv7l':
            apt_ = 'armhf'

        return {'base': arch, 'alt': alt_, 'apt': apt_,}
    
    def dump(*args, **kwargs) -> None:
        import rich.console, rich.pretty
        is_consolidate = kwargs.pop('consolidate', False) == True
        consolidated = {}

        if is_ansible_env():
            from ansible.utils.display import Display
            buffer = io.StringIO()
            console = rich.console.Console(file=buffer, force_terminal=False)

            for idx, arg in enumerate(args):
                if is_consolidate:
                    consolidated[str(idx)] = arg
                else:
                    console.print(rich.pretty.Pretty(arg, **kwargs))
            
            if is_consolidate:
                console.print(rich.pretty.Pretty(consolidated, **kwargs))

            Display().display(buffer.getvalue())
        else:
            for idx, arg in enumerate(args):
                if is_consolidate:
                    consolidated[str(idx)] = arg
                else:
                    rich.pretty.pprint(arg, **kwargs)
            
            if is_consolidate:
                rich.pretty.pprint(consolidated, **kwargs)
    
    @staticmethod
    def dd(*args, **kwargs) -> None:
        Utils.dump(*args, **kwargs)
        exit(0)
    
    @staticmethod
    def filled_or(*items: t.Any) -> t.Any:
        for data in items:
            data = Utils.value(data)

            if filled(data):
                return data
        
        return data
    
    @staticmethod
    def diag(data: t.Any, *, callables: bool = False) -> dict[str, t.Any]:
        ret = {}

        for name in dir(data):
            attr = getattr(data, name, sentinel().VOID)

            if not callables and callable(attr):
                continue

            ret[name] = attr

        return ret

    @staticmethod
    def fs_read(path: t.Union[pathlib.Path, str], **kwargs) -> str:
        return pathlib.Path(path).read_text(**kwargs)

    @staticmethod
    def fs_write(path: t.Union[pathlib.Path, str], data: t.Union[str, bytes], **kwargs) -> None:
        path = pathlib.Path(path)
        overwrite = kwargs.pop('overwrite', False) == True
        silent = kwargs.pop('silent', False) == True
        
        if path.exists() and not overwrite:
            if silent:
                return
            
            raise ValueError(f'File [{str(path)}] already exists.')
            
        
        if isinstance(data, str):
            path.write_text(str(data), **kwargs)
        else:
            path.write_bytes(data, **kwargs)
    
    @staticmethod
    def fs_ensure_directory_exists(*paths: t.Union[pathlib.Path, str]) -> None:
        for path in paths:
            pathlib.Path(path).mkdir(parents=True, exist_ok=True)