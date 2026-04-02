### BEGIN: Imports
from __future__ import annotations
# from ansible.plugins.cache.memory import CacheModule as AnsibleCacheMemory
from ansible.plugins.cache import BaseCacheModule
##### END: Imports
### BEGIN: ImportManager
##### END: ImportManager

DOCUMENTATION = """
    name: app
    short_description: RAM backed, non persistent
    description:
        - RAM backed cache that is not persistent.
        - This is the default used if no other plugin is specified.
        - There are no options to configure.
    version_added: historical
    author: core team (@ansible-core)
"""

class CacheModule(BaseCacheModule):
    _persistent = True  # prevent unnecessary JSON serialization and key munging

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self._cache = {}

    def get(self, key):
        return self._cache[key]

    def set(self, key, value):
        self._cache[key] = value

    def keys(self):
        return self._cache.keys()

    def contains(self, key):
        return key in self._cache

    def delete(self, key):
        del self._cache[key]

    def flush(self):
        self._cache = {}