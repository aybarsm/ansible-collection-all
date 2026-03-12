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