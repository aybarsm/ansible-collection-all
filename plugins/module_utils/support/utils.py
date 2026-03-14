### BEGIN: Imports
import typing as t
import io
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    is_ansible_env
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
    def architecture(arch: str) -> dict:
        return {
            'base': arch,
            'alt': ('amd64' if arch == 'x86_64' else ('aarch64' if arch == 'arm64' else arch)),
            'apt': ('amd64' if arch == 'x86_64' else ('aarch64' if arch == 'arm64' else 'armhf' if arch == 'armv7l' else arch)),
        }
    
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

            Display.display(buffer.getvalue())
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