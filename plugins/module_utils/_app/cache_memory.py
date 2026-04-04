import typing as t
import pickle, os, atexit, struct, multiprocessing, threading
from multiprocessing import shared_memory
from ansible_collections.aybarsm.all.plugins.module_utils._app.methods import (
    sentinel, data_get, data_set, data_unset, 
)

class CacheMemory:        
    __name: str
    __size: int
    __shm: shared_memory.SharedMemory
    __is_creator: bool = False

    def __init__(self, size: int = 128 * 1024 * 1024):
        self.__name = f"cache_memory_{sentinel().id}"
        self.__size = size

        try:
            self.__shm = shared_memory.SharedMemory(create=True, size=self.size, name=self.name)
            self.__is_creator = True
            self._write({})
        except FileExistsError:
            self.__shm = shared_memory.SharedMemory(name=self.name)
        
        atexit.register(self.cleanup)
    
    @property
    def name(self) -> str:
        return self.__name

    @property
    def size(self) -> int:
        return self.__size
    
    @property
    def is_creator(self) -> bool:
        return self.__is_creator
    
    def cleanup(self) -> None:
        if self.__is_creator:
            try:
                self.__shm.unlink()
                self.__shm.close()
            except Exception:
                pass

    def _write(self, data: dict[str, t.Any]) -> None:
        serialized = pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL)
        data_len = len(serialized)
        
        if data_len > self.size - 8:
            raise MemoryError(f"Data too large for shared memory. Size: {data_len} bytes")
        
        self._shm.buf[:8] = data_len.to_bytes(8, byteorder='big') #type: ignore[assignment]
        self._shm.buf[8:8 + data_len] = serialized #type: ignore[assignment]
    
    def _read(self) -> dict[str, t.Any]:
        length_bytes = bytes(self._shm.buf[:8]) #type: ignore[assignment]
        data_len = int.from_bytes(length_bytes, byteorder='big')
        
        if data_len == 0:
            return {}
        
        serialized = bytes(self._shm.buf[8:8 + data_len]) #type: ignore[assignment]
        return pickle.loads(serialized)
    
    # def get(self, key: str, default: t.Any = None) -> t.Any:
    #     """Get value by key."""
    #     data = self._read_dict()
    #     return data.get(key, default)
    
    # def set(self, key: str, value: t.Any) -> None:
    #     """Set or update a key-value pair."""
    #     data = self._read_dict()
    #     data[key] = value
    #     self._write_dict(data)
    
    # def update(self, update_dict: dict[str, t.Any]) -> None:
    #     """Update multiple key-value pairs at once."""
    #     data = self._read_dict()
    #     data.update(update_dict)
    #     self._write_dict(data)
    
    # def delete(self, key: str) -> bool:
    #     """Delete a key. Returns True if key existed."""
    #     data = self._read_dict()
    #     if key in data:
    #         del data[key]
    #         self._write_dict(data)
    #         return True
    #     return False
    
    # def clear(self) -> None:
    #     """Clear all items in the cache."""
    #     self._write_dict({})
    
    # def keys(self) -> list:
    #     """Return list of keys."""
    #     return list(self._read_dict().keys())
    
    # def values(self) -> list:
    #     """Return list of values."""
    #     return list(self._read_dict().values())
    
    # def items(self) -> list:
    #     """Return list of (key, value) pairs."""
    #     return list(self._read_dict().items())
    
    # def __contains__(self, key: str) -> bool:
    #     """Support 'key in cache' syntax."""
    #     return key in self._read_dict()
    
    # def __getitem__(self, key: str) -> t.Any:
    #     """Support cache[key] syntax."""
    #     data = self._read_dict()
    #     if key not in data:
    #         raise KeyError(key)
    #     return data[key]
    
    # def __setitem__(self, key: str, value: t.Any) -> None:
    #     """Support cache[key] = value syntax."""
    #     self.set(key, value)
    
    # def __delitem__(self, key: str) -> None:
    #     """Support del cache[key] syntax."""
    #     if not self.delete(key):
    #         raise KeyError(key)
    
    # def __len__(self) -> int:
    #     """Support len(cache) syntax."""
    #     return len(self._read_dict())
    
    # def __repr__(self) -> str:
    #     return f"CacheMemory(name={self.name}, size={len(self._read_dict())} items)"
    
    


# Example usage:
# if __name__ == "__main__":
#     from multiprocessing import Process
    
#     cache = CacheMemory(size=64 * 1024 * 1024)  # 64 MB
    
#     def worker():
#         # Child process can read/write to the same cache
#         cache.set("worker_key", "Hello from child process!")
#         cache["shared_number"] = 42
#         print("Worker:", cache.get("worker_key"))
    
#     p = Process(target=worker)
#     p.start()
#     p.join()
    
#     print("Parent after worker:", cache.get("shared_number"))
#     print("All keys:", cache.keys())
    
#     cache.cleanup()

# class Cache:
#     __name: str
#     __header_size: int
#     __default_size: int
#     __shm: shared_memory.SharedMemory
#     __lock: threading.Lock
#     __creator: bool = False

#     def __init__(
#         self,
#         header_size: int = 8,
#         default_size: int = 1024 * 1024, # 1MB
#     ):
#         self.__header_size = header_size
#         self.__default_size = default_size

#         self.__name = f'aybarsm_all_cache'
#         self.__lock = self._get_lock(self.name)

#         try:
#             self.__shm = shared_memory.SharedMemory(name=self.name)
#         except FileNotFoundError:
#             self.__shm = shared_memory.SharedMemory(
#                 name=self.name,
#                 create=True,
#                 size=self.size,
#             )
#             self.__creator = True
#             self.clear()
    
#     @property
#     def name(self) -> str:
#         return self.__name

#     @property
#     def header_size(self) -> int:
#         return self.__header_size
    
#     @property
#     def default_size(self) -> int:
#         return self.__default_size

#     @property
#     def size(self) -> int:
#         return self.default_size

#     def _get_lock(self, name: str) -> threading.Lock:
#         global _manager, _locks

#         try:
#             _manager #type: ignore[assignment]
#         except NameError:
#             _manager = multiprocessing.Manager()
#             _locks = _manager.dict()

#         if name not in _locks:
#             _locks[name] = _manager.Lock()

#         return _locks[name]

    # def __load(self) -> dict[str, t.Any]:
    #     buf = self.__shm.buf
    #     size_bytes = buf[:self.header_size] #type: ignore[assignment]
    #     data_len = struct.unpack("Q", size_bytes)[0]

    #     if data_len == 0:
    #         return {}

    #     data = bytes(buf[self.header_size : self.header_size + data_len]) #type: ignore[assignment]
    #     return pickle.loads(data)

    # def __save(self, data: dict[str, t.Any]) -> None:
    #     raw = pickle.dumps(data)
    #     total_len = len(raw)

    #     if total_len + self.header_size > self.size:
    #         raise MemoryError("Shared memory cache is full")

    #     buf = self.__shm.buf

    #     buf[:self.header_size] = struct.pack("Q", total_len) #type: ignore[assignment]
    #     buf[self.header_size : self.header_size + total_len] = raw #type: ignore[assignment]

    # def get(self, key: t.Union[str, int], default: t.Any = None) -> t.Any:
    #     with self.__lock:
    #         data = self.__load()
    #         return data_get(data, key, default)

    # def set(self, key: t.Union[str, int], value: t.Any) -> None:
    #     with self.__lock:
    #         data = self.__load()
    #         data_set(data, key, value)
    #         self.__save(data)

    # def unset(self, *keys: t.Union[str, int]):
    #     with self.__lock:
    #         data = self.__load()
    #         data_unset(data, *keys)
    #         self.__save(data)

    # def clear(self):
    #     with self.__lock:
    #         self.__save({})

    # def keys(self):
    #     with self.__lock:
    #         return self.__load().keys()
    
    # def values(self):
    #     with self.__lock:
    #         return self.__load().values()
    
    # def items(self):
    #     with self.__lock:
    #         return self.__load().items()
    
    # def all(self) -> dict[str, t.Any]:
    #     with self.__lock:
    #         return self.__load()

    # def close(self):
    #     self.__shm.close()

    # def unlink(self):
    #     self.close()

    #     if self.__creator:
    #         self.__shm.unlink()