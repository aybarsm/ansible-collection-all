from __future__ import annotations
import ansible_collections.aybarsm.helper.plugins.common.data as dot

def data_set(data, *args):    
    return dot.manipulate(data, lambda item, idx: dot.set_ret(item, *args))

def data_forget(data, *args):    
    return dot.manipulate(data, lambda item, idx: dot.forget_ret(item, *args))

def data_append(data, *args):    
    return dot.manipulate(data, lambda item, idx: dot.append_ret(item, *args))

def data_prepend(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.prepend_ret(item, *args))

def only_with(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.only_with(item, *args))

def all_except(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.all_except(item, *args))

class FilterModule(object):
    def filters(self):
        return {
            'data_get': dot.get,
            'dg': dot.get,
            'data_set': data_set,
            'data_forget': data_forget,
            'data_append': data_append,
            'data_prepend': data_prepend,
            'only_with': only_with,
            'only': only_with,
            'all_except': all_except,
            'without': all_except,
            'data_query': dot.query,
            'dq': dot.query,
            'combine_reverse': dot.combineReverse,
        }