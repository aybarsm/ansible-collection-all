### BEGIN: Imports
import typing as t
import collections, re
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

class MutableContainer(collections.UserDict[t.Any, t.Any]):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({super().__repr__()})'
    
    def has(self, *keys: t.Any, mod: t.Literal['any', 'all'] = 'any') -> bool:
        for key in keys:
            result = key in self

            if result == True and mod == 'any':
                return True
            elif result == False and mod == 'all':
                return False

        return True if mod == 'all' else False
    
    def set(self, key: t.Any, value: t.Any) -> None:
        self.__setitem__(key, value)

    @staticmethod
    def data_path(path: str) -> str:
        return re.sub(r'\.+', '.', path).strip('.').strip()

class ImmutableContainer(collections.UserDict[t.Any, t.Any]):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def __repr__(self) -> str:
        return f'{self.__class__.__name__}({super().__repr__()})'
    
    def has(self, *keys: t.Any, mod: t.Literal['any', 'all'] = 'any') -> bool:
        for key in keys:
            result = key in self

            if result == True and mod == 'any':
                return True
            elif result == False and mod == 'all':
                return False

        return True if mod == 'all' else False
    
    def set(self, key: t.Any, value: t.Any) -> None:
        self.__setitem__(key, value)

    @staticmethod
    def data_path(path: str) -> str:
        return re.sub(r'\.+', '.', path).strip('.').strip()