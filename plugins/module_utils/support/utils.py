### BEGIN: Imports
import typing as t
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