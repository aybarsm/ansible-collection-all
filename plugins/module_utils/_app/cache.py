import typing as t
import threading, os, json, pathlib, tempfile, datetime
from filelock import FileLock, BaseFileLock
from ansible.module_utils.common.file import S_IRWU_RG_RO
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    pydash, sentinel, data_get, data_set, data_unset, data_has, data_combine, dp, _str, blank,
    dp_segments, data_blank, data_filled, data_push, data_unshift, 
)

class Cache(t.MutableMapping[str, t.Any]):
    __path: pathlib.Path
    __lock: BaseFileLock
    __data: dict[str, t.Any]
    __retrieved: t.Optional[float] = None
    __key_prefix: t.Optional[str]
    
    def __init__(self, /, key_prefix: t.Optional[str] = None):
        self.__path = pathlib.Path(sentinel().cache_path)
        self.__lock = FileLock(f'{self.path.absolute()}.lock')
        self.__key_prefix = dp(key_prefix) if key_prefix else None
        self.__data = {}
        self.__retrieve()
    
    @property
    def path(self) -> pathlib.Path:
        return self.__path
    
    @property
    def key_prefix(self) -> t.Optional[str]:
        return self.__key_prefix
    
    @property
    def data(self) -> dict[str, t.Any]:
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()

            return self.__data
    
    @staticmethod
    def ts() -> float:
        return datetime.datetime.now(datetime.timezone.utc).timestamp()
    
    def requires_retrieval(self) -> bool:
        if not self.path.exists():
            return False
        
        if not self.__retrieved:
            return True
        
        return self.path.stat().st_ctime > self.__retrieved

    def __src(self, path: t.Optional[t.Union[str, pathlib.Path]] = None) -> pathlib.Path:
        return pathlib.Path(path) if path else self.path
    
    def __load(self, path: t.Optional[t.Union[str, pathlib.Path]] = None) -> dict[str, t.Any]:
        return json.loads(self.__src(path).read_text())

    def __dump(self, data: dict[str, t.Any], path: t.Optional[t.Union[str, pathlib.Path]] = None) -> None:
        self.__src(path).write_text(json.dumps(data))

    def __retrieve(self) -> None:
        if self.path.exists():
            try:
                self.__data = self.__load()
            except Exception as e:
                raise e
        else:
            self.__data = {}

        self.__retrieved = self.ts()

    def __save(self, data: dict[str, t.Any]) -> None:
        tmp_handle, tmp_path = tempfile.mkstemp(dir=str(self.path.parent))
        try:
            try:
                self.__dump(data, tmp_path)
            except OSError as ex:
                ex.add_note(f'Failed to write temp cache to {tmp_path} for {str(self.path.absolute())}')
                raise ex
            try:
                os.close(tmp_handle)
                os.rename(tmp_path, str(self.path.absolute()))
                os.chmod(str(self.path.absolute()), mode=S_IRWU_RG_RO)
            except OSError as ex:
                ex.add_note(f'Failed to move temp cache from {tmp_path} to {str(self.path.absolute())}')
                raise ex
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def __getitem__(self, key: t.Union[str, int]) -> t.Any:
        return self.get(key)

    def __setitem__(self, key: t.Union[str, int], value: t.Any) -> None:
        self.set(key, value)

    def __delitem__(self, key: t.Union[str, int]) -> None:
        self.unset(key)

    def __iter__(self) -> t.Iterator[str]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    def __repr__(self) -> str:
        return f"Cache({self.data})"
    
    def keys(self):
        return self.data.keys()
    
    def values(self):
        return self.data.values()
    
    def items(self):
        return self.data.items()
    
    def delete(self, key) -> None:
        self.unset(key)
    
    def contains(self, key) -> bool:
        return self.has(key)
    
    def key(self, key: t.Union[str, int]) -> str:
        key = str(key)
        
        if self.key_prefix:
            if blank(key):
                return self.key_prefix
            
            strip_ = ['.'] + pydash.intersperse(dp_segments(self.key_prefix), '.') + ['.']
            key = _str().strip(key, None, *strip_)
            key = _str().start(key, f'{self.key_prefix}.')
        
        return dp(key)

    def get(self, key: t.Union[str, int], default: t.Any = None) -> t.Any:
        with self.__lock:
            return data_get(self.__data, self.key(key), default)

    def set(self, key: t.Union[str, int], value: t.Any) -> None:
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            data_set(self.__data, self.key(key), value)
            self.__save(self.__data)

    def unset(self, *keys: t.Union[str, int]):
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            data_unset(self.__data, *[self.key(key_) for key_ in keys])
            self.__save(self.__data)
    
    def has(self, *keys: t.Union[str, int], mode = 'ANY') -> bool:
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            return data_has(self.__data, *[self.key(key_) for key_ in keys], mode)
    
    def combine(self, key: t.Union[str, int], *values: t.Mapping, **kwargs) -> None:
        if len(values) == 0:
            return
        
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            current = data_get(self.__data, self.key(key), {})
            current = data_combine(current, *values, **kwargs)
            data_set(self.__data, self.key(key), current)
            self.__save(self.__data)
    
    def flush(self):
        self.clear()

    def clear(self) -> None:
        with self.__lock:
            self.__save({})
            self.__data = {}
    
    def blank(self, *keys, match = 'ANY') -> bool:
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            return data_blank(self.__data, *[self.key(key_) for key_ in keys], match)
    
    def filled(self, *keys, match = 'ALL') -> bool:
        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            return data_filled(self.__data, *[self.key(key_) for key_ in keys], match)
    
    def __push_unshift(self, action: t.Literal['push', 'unshift'], key, *items) -> None:
        if blank(items):
            return

        with self.__lock:
            if self.requires_retrieval():
                self.__retrieve()
            current = data_get(self.__data, self.key(key), [])
            if action == 'push':
                pydash.push(current, *items)
            elif action == 'unshift':
                pydash.unshift(current, *items)
            data_set(self.__data, self.key(key), current)
            self.__save(self.__data) 
    
    def push(self, key, *items) -> None:
        self.__push_unshift('push', key, *items)
    
    def unshift(self, key, *items) -> None:
        self.__push_unshift('unshift', key, *items)
            