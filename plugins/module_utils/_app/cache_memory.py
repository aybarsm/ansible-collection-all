import typing as t
import pickle, struct, multiprocessing, threading
from multiprocessing import shared_memory
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    sentinel, data_get, data_set, data_unset, 
)

class Cache:
    __name: str
    __header_size: int
    __default_size: int
    __shm: shared_memory.SharedMemory
    __lock: threading.Lock
    __creator: bool = False

    def __init__(
        self,
        header_size: int = 8,
        default_size: int = 1024 * 1024, # 1MB
    ):
        self.__header_size = header_size
        self.__default_size = default_size

        self.__name = f'aybarsm_all_cache'
        self.__lock = self._get_lock(self.name)

        try:
            self.__shm = shared_memory.SharedMemory(name=self.name)
        except FileNotFoundError:
            self.__shm = shared_memory.SharedMemory(
                name=self.name,
                create=True,
                size=self.size,
            )
            self.__creator = True
            self.clear()
    
    @property
    def name(self) -> str:
        return self.__name

    @property
    def header_size(self) -> int:
        return self.__header_size
    
    @property
    def default_size(self) -> int:
        return self.__default_size

    @property
    def size(self) -> int:
        return self.default_size

    def _get_lock(self, name: str) -> threading.Lock:
        global _manager, _locks

        try:
            _manager #type: ignore[assignment]
        except NameError:
            _manager = multiprocessing.Manager()
            _locks = _manager.dict()

        if name not in _locks:
            _locks[name] = _manager.Lock()

        return _locks[name]

    def __load(self) -> dict[str, t.Any]:
        buf = self.__shm.buf
        size_bytes = buf[:self.header_size] #type: ignore[assignment]
        data_len = struct.unpack("Q", size_bytes)[0]

        if data_len == 0:
            return {}

        data = bytes(buf[self.header_size : self.header_size + data_len]) #type: ignore[assignment]
        return pickle.loads(data)

    def __save(self, data: dict[str, t.Any]) -> None:
        raw = pickle.dumps(data)
        total_len = len(raw)

        if total_len + self.header_size > self.size:
            raise MemoryError("Shared memory cache is full")

        buf = self.__shm.buf

        buf[:self.header_size] = struct.pack("Q", total_len) #type: ignore[assignment]
        buf[self.header_size : self.header_size + total_len] = raw #type: ignore[assignment]

    def get(self, key: t.Union[str, int], default: t.Any = None) -> t.Any:
        with self.__lock:
            data = self.__load()
            return data_get(data, key, default)

    def set(self, key: t.Union[str, int], value: t.Any) -> None:
        with self.__lock:
            data = self.__load()
            data_set(data, key, value)
            self.__save(data)

    def unset(self, *keys: t.Union[str, int]):
        with self.__lock:
            data = self.__load()
            data_unset(data, *keys)
            self.__save(data)

    def clear(self):
        with self.__lock:
            self.__save({})

    def keys(self):
        with self.__lock:
            return self.__load().keys()
    
    def values(self):
        with self.__lock:
            return self.__load().values()
    
    def items(self):
        with self.__lock:
            return self.__load().items()
    
    def all(self) -> dict[str, t.Any]:
        with self.__lock:
            return self.__load()

    def close(self):
        self.__shm.close()

    def unlink(self):
        self.close()

        if self.__creator:
            self.__shm.unlink()