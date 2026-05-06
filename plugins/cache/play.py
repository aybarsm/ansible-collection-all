### BEGIN: Imports
from __future__ import annotations
from ansible.plugins.cache import BaseCacheModule
from ansible_collections.aybarsm.all.plugins.module_utils._app.cache_file import Cache
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

DOCUMENTATION = """
    name: play
    short_description: JSON file backed, non persistent
    description:
        - JSON file backed, non persistent
    version_added: 0.0.1
    author: Murat Aybars (@aybarsm)
"""

class CacheModule(BaseCacheModule):
    __cache: Cache
    
    def __init__(self, *args, **kwargs):
        self.__cache = Cache()

    def get(self, key):
        return self.__cache.get(key)

    def set(self, key, value):
        self.__cache.set(key, value)

    def keys(self):
        return self.__cache.keys()

    def contains(self, key):
        return self.__cache.contains(key)

    def delete(self, key):
        self.__cache.delete(key)

    def flush(self):
        self.__cache.flush()