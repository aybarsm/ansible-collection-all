from __future__ import annotations
import re, copy
from ansible.errors import AnsiblePluginError
from ansible_collections.aybarsm.helper.plugins.common import validate, data, helper

class Collection:
    def __init__(self, items = []):
        self._items = []
        if validate.isIterable(items) and not validate.isBlank(items):
            self.extend(*items)

    def get(self, idx):
        return self.all()[idx]

    def all(self, raw = True):
        return list(self._items) if raw else self._items
    
    def _get_positional(self, getFirst = True, **kwargs):
        fnArgs = kwargs.copy()
        default = data.get(fnArgs, 'default', None)

        if self.empty():
            return default
        
        callback = data.get(fnArgs, 'callback', None)
        if not validate.isCallable(callback):
            raw = data.get(fnArgs, 'raw', True)
            return self.all(raw)[0 if getFirst else -1]
        else:
            del fnArgs['callback']
            if getFirst:
                fnArgs['first'] = True
                return self.filter(callback, **fnArgs)
            else:
                fnArgs['last'] = True
                return self.filter(callback, **fnArgs)

    def first(self, **kwargs):
        return self._get_positional(True, **kwargs)
    
    def last(self, **kwargs):
        return self._get_positional(False, **kwargs)
    
    def pluck(self, *args):
        ret = []
        self.each(lambda item, idx, this: ret.append(data.only_with(item, args)))

        return ret
    
    def prepend(self, item):
        self._items.insert(0, item)

        return self

    def append(self, item):
        self._items.append(item)

        return self
    
    def add(self, item):
        return self.append(item)
    
    def push(self, item):
        return self.append(item)
    
    def extend(self, *args):
        for item in args[0] if len(args) == 1 and validate.isIterable(args[0]) else args:
            self.append(item)
        
        return self
    
    def set(self, key, value):
        self._items[key] = value
        
        return self
    
    def reverse(self):
        self._items = list(reversed(self._items))

        return self

    def filter(self, callback, **kwargs):
        raw = data.get(kwargs, 'raw', True)
        ret = data.filter(self.all(), callback, **kwargs)

        return ret if raw else Collection(ret)
    
    def where(self, callback, **kwargs):
        fArgs = kwargs.copy()
        fArgs['first'] = False
        fArgs['key'] = False

        return self.filter(callback, **fArgs)
    
    def whereFirst(self, callback, **kwargs):
        fArgs = kwargs.copy()
        fArgs['first'] = True
        fArgs['key'] = False

        return self.filter(callback, **fArgs)
    
    def search(self, callback, **kwargs):
        fArgs = kwargs.copy()
        fArgs['key'] = True
        fArgs['default'] = data.get(kwargs, 'default', -1)

        return self.filter(callback, **fArgs)
    
    def replace(self, value, callback, **kwargs):
        kwargsFn = kwargs.copy()
        kwargsFn['first'] = True
        kwargsFn['default'] = -1

        replaceKey = self.search(callback, **kwargsFn)
        if replaceKey > -1:
            self.set(replaceKey, value)

        return self
    
    def has(self, callback, **kwargs):
        fArgs = kwargs.copy()
        fArgs['first'] = True

        return int(self.search(callback, **fArgs)) != -1
            
    def map(self, callback):
        cPArgs = helper.fnReqPosArgCount(callback)
        for idx, item in enumerate(self.all()):
            self._items[idx] = callback(item) if cPArgs == 1 else callback(item, idx)
        
        return self
    
    def each(self, callback):
        cPArgs = helper.fnReqPosArgCount(callback)
        for idx, item in enumerate(self.all()):
            if (callback(item) if cPArgs == 1 else (callback(item, idx) if cPArgs == 2 else callback(item, idx, self))) == False:
                break
    
    def len(self, callback = None):
        return len(self.all()) if not validate.isCallable(callback) else len(self.search(callback, raw = True, default = []))
    
    def count(self, callback = None):
        return self.len(callback)
    
    def empty(self):
        return self.len() == 0
    
    def copy(self):
        return copy.deepcopy(self)
    
    def query(self, *args, **kwargs):
        kwargsFn = kwargs.copy()
        raw = kwargsFn.get('raw', True)

        if 'raw' in kwargsFn:
            del kwargsFn['raw']

        ret = data.query(self.all(), *args, **kwargsFn)

        return ret if raw else Collection(ret)
    
    def queryFirst(self, *args, **kwargs):
        kwargsFn = kwargs.copy()
        raw = kwargsFn.get('raw', True)

        if 'raw' in kwargsFn:
            del kwargsFn['raw']

        kwargsFn['first'] = True

        ret = data.query(self.all(), *args, **kwargsFn)

        return ret if raw else Collection(ret)

    def querySearch(self, *args, **kwargs):
        kwargsFn = kwargs.copy()
        kwargsFn['key'] = True

        return data.query(self.all(), *args, **kwargsFn)