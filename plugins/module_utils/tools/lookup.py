import os, tempfile, json
from datetime import datetime, timezone
from ansible_collections.aybarsm.all.plugins.module_utils.tools.filter import Filter
from ansible_collections.aybarsm.all.plugins.module_utils.tools.validate import Validate
from ansible_collections.aybarsm.all.plugins.module_utils.tools.data import Data
from ansible_collections.aybarsm.all.plugins.module_utils.tools.str import Str

class Lookup:
    def __init__(self, data = {}, play_hash = ''):
        self._vars = {}
        self._meta = {}
        if Validate.filled(play_hash):
            self._load(play_hash)
        else:
            self._prepare(**data)
            self._save_cache()

    def _load(self, play_hash):
        cache_file = self._resolve_cache_file_path(play_hash)
        cache = json.loads((lambda f: f.read())(open(cache_file)))
        self._vars = cache['vars']
        self._meta = cache['meta']

    def _prepare(self, variables, terms = [], kwargs = {}):
        self._vars = Filter.to_safe_json(variables)
        self._meta = {}
        self._set_meta('terms', list(terms))
        self._set_meta('kwargs', dict(kwargs))
        self._set_meta('play.hash_parts', self._resolve_play_hash_parts())
        self._set_meta('play.hash', Str.to_md5('|'.join(self.meta('play.hash_parts'))))
        self._set_meta('cache.path', self._resolve_cache_file_path(self.meta('play.hash')))

    def _get_value(self, container, key = '', default = None):
        return Data.get(container, key, default) if Validate.filled(key) else container
    
    def vars(self, key = '', default = None):
        return self._get_value(self._vars, key, default)

    def meta(self, key = '', default = None):
        return self._get_value(self._meta, key, default)
    
    def cache_path(self):
        return str(self.meta('cache.path'))
    
    def play_hash(self):
        return str(self.meta('play.hash'))

    def _set_meta(self, key, value):
        Data.dot().set_(self._meta, key, value)
    
    def _resolve_play_hash_parts(self):
        return [
            self.vars('ansible_play_name'),
            (','.join(self.vars('ansible_play_batch'))),
            datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S.%f')
        ]
    
    @staticmethod
    def _resolve_cache_file_path(play_hash):
        return os.path.join(tempfile.gettempdir(), f"lookup_cache_{play_hash}.json")
    
    def _save_cache(self):        
        with open(self.cache_path(), "w") as f:
            json.dump({'vars': self._vars, 'meta': self._meta}, f)