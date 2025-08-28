from __future__ import annotations
from ansible_collections.aybarsm.all.plugins.common import helper, validate, jinja, data as dot
import re
def str_parse(data):
    ret = {}

    segments = data.split('&')
    for segment in segments:
        base_key = helper.strBefore(segment, '=')
        isList = validate.strEndsWith(base_key, '[]')
        key = helper.strBeforeLast(base_key, '[]') if isList else base_key
        
        if isList and key not in ret:
            ret[key] = []

        val = helper.strAfter(segment, base_key + '=')
        if validate.strStartsWith(val, '[') and validate.strEndsWith(val, ']'):
            val = helper.strBeforeLast(helper.strAfter(val, '['), ']').split(',')
        
        if isList:
            ret[key].append(val)
        else:
            dot.set(ret, key, val)
    
    return ret

def to_lua(data):
    if validate.isIterable(data):
        jinja_object = jinja.Jinja()
        ret = jinja_object.filter('to_json', data, separators=[", ","="])
        ret = '{' + ret[1:-1] + '}'
    elif validate.isDict(data):
        ret = []
        for key, value in data.items():
            ret.append(key + '=' + (helper.str_wrap(value, "'") if validate.isString(value) else str(value)))
        
        ret = '{' + ', '.join(ret) + '}'

    return ret

class FilterModule(object):
    def filters(self):
        return {
            'str_before': helper.strBefore,
            'str_before_last': helper.strBeforeLast,
            'str_after': helper.strAfter,
            'str_after_last': helper.strAfterLast,
            'str_between': helper.strBetween,
            'str_count': helper.strCount,
            'str_replace': helper.strReplace,
            'str_parse': str_parse,
            'str_wrap': helper.str_wrap,
            'str_cli': helper.str_cli,
            'str_start': helper.str_start,
            'str_finish': helper.str_finish,
            'str_wrap': helper.str_wrap,
            'to_lua': to_lua,
        }