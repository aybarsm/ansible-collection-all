from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import validate, data, helper

class Fluent:
    def __init__(self, attributes = None):
        self._attributes = attributes or {}

    def has(self, key):
        return data.has(self.all(), key)
    
    def empty(self):
        return validate.isBlank(self.all())

    def get(self, key, default=None, **kwargs):
        return data.get(self._attributes, key, default, **kwargs)

    def set(self, *values):
        data.set(self._attributes, *values)
        return self

    def forget(self, *args):
        data.forget(self._attributes, *args)
        return self
    
    def append(self, key, *values):
        data.append(self._attributes, key, *values)
        return self

    def prepend(self, key, *values):
        data.prepend(self._attributes, key, *values)
        return self

    def fill(self, attributes):
        data.fill(self._attributes, attributes)
        return self

    def scope(self, key, default=None):
        return Fluent(self.get(key, default) or {})

    def all(self, raw = True):
        return dict(self._attributes) if raw else self._attributes
    
    def values(self):
        return list(self.all().values())
    
    def keys(self):
        return list(self.all().keys())
    
    def filter(self, callback, raw = True):
        if self.empty():
            return self.all(raw)
        
        return Fluent(data.filter(self.all(), callback)).all(raw)

    def where(self, callback, raw = True):
        return self.filter(callback, raw)
    
    def only(self, attrs, raw = True):
        ret = data.only_with(self.all(), *attrs)
        return ret if raw else Fluent(ret)
    
    def without(self, attrs, raw = True):
        ret = data.all_except(self.all(), *attrs)
        return ret if raw else Fluent(ret)
    
    def copy(self):
        return helper.copyDeep(self)