from __future__ import annotations
from ansible_collections.aybarsm.helper.plugins.common import helper, validate, jinja, data as dot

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

def str_wrap(data, char):
    if not validate.strStartsWith(data, char):
        data = char + data
    
    if not validate.strEndsWith(data, char):
        data = data + char
    
    return data

def str_cli(data, *args, **kwargs):
    if not validate.isString(data):
        return data
    
    stripped = data.strip().strip('\'"')
    if (validate.strStartsWith(stripped, '[') and validate.strEndsWith(stripped, ']')) or (validate.strStartsWith(stripped, '{') and validate.strEndsWith(stripped, '}')):
        jinjaObj = jinja.Jinja()
        if validate.strIsJson(stripped):
            return jinjaObj.filter('from_json', stripped)
        else:
            return jinjaObj.filter('from_yaml', stripped)
    
    if kwargs.get('iterable', False):
        return helper.toIterable(stripped)

    return data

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
            'str_wrap': str_wrap,
            'str_cli': str_cli,
            'str_start': helper.str_start,
            'str_finish': helper.str_finish,
            'str_wrap': helper.str_wrap,
        }