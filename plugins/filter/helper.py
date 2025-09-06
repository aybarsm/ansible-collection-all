from __future__ import annotations
from itertools import product
from ansible_collections.aybarsm.all.plugins.common import validate, helper, jinja, data as dot
import os, re, datetime

def to_nv(data, *args):
    ret = helper.collect(data.copy())
    merge = helper.collect([])

    for i in range(0, len(args), 2):
        name, value = args[i:i+2]

        if validate.blank(name) or validate.blank(value):
            continue
    
        if validate.isString(name) and validate.isIterable(value):
            merge.extend(helper.to_list_dicts({'value': value}, {'name': name}))
        elif validate.isString(value) and validate.isIterable(name):
            merge.extend(helper.to_list_dicts({'name': name}, {'value': value}))
        elif validate.isIterable(name) and validate.isIterable(value) and len(name) == len(value):
            merge.extend(helper.to_list_dicts({'name': name, 'value': value}))

    if not merge.empty():
        if ret.empty():
            ret.extend(merge.all())
        else:
            for item in merge.all():
                if not ret.query('name eq ? and value eq ?', *[item['name'], item['value']], default = None, first = True):
                    ret.push(item)
    
    return ret.all()

def to_fs_resolved(data, pfhost, fs_vt, fs_vf):
    ret = {'template': [], 'copy': []}

    for entry in data:
        dest = re.sub(f"^{re.escape(pfhost)}", "", entry['path'])
        trg = 'template' if entry['path'].endswith('.j2') else 'copy'
        base = {'src': os.path.realpath(entry['path']), 'dest': re.sub(r'\.j2$', '', dest)}

        # Get default data from _vt and _vf, then combine with base
        vt_data = fs_vt[base['dest']] if base['dest'] in fs_vt else {}
        vf_data = fs_vf[base['dest']] if base['dest'] in fs_vf else {}

        combined_data = {**vt_data, **vf_data, **base}
        ret[trg].append(combined_data)

    return ret

def to_fs_defaults(path, fs_vt, fs_vf, is_dir = False):
    ret = {'vtd': is_dir, 'vtp': False, 'vfd': is_dir, 'vfp': False}

    for segment, entries in {'vt': fs_vt, 'vf': fs_vf}.items():
        if validate.blank(entries):
            continue

        for entry in entries:
            pattern = ('' if entry['_p'].startswith('^') else '^') + entry['_p'] + ('' if entry['_p'].endswith('$') else '$')
            if not is_dir and not ret[segment + 'd'] and re.match(fr"{pattern}", os.path.dirname(path)):
                ret[segment + 'd'] = entry
            
            if not ret[segment + 'p'] and re.match(fr"{pattern}", path):
                ret[segment + 'p'] = entry

            if ret[segment + 'd'] and ret[segment + 'p']:
                break
    
    for retKey in ['vtd', 'vtp', 'vfd', 'vfp']:
        if not validate.isDict(ret[retKey]):
            ret[retKey] = {}

    return dot.combine(*ret.values())

def to_querystring(data, keyAttr, valAttr=None, assignChar='=', joinChar='&', recurse=None, recurseIndentSteps=0, recurseIndentChar=' ', repeatJoinCharOnMainLevels=False):
    if isinstance(data, dict):
        data = [data]

    result = []

    def _to_querystring(innerData, level = 0):
        indent = recurseIndentChar * (level * recurseIndentSteps)
        for item in innerData:
            if keyAttr in item:
                if repeatJoinCharOnMainLevels and level == 0:
                    result.append('')
                if valAttr and valAttr in item:
                    result.append(f"{indent}{item[keyAttr]}{assignChar}{item[valAttr]}")
                else:
                    result.append(f"{indent}{item[keyAttr]}")

                if recurse and recurse in item and item[recurse]:
                    _to_querystring(item[recurse], level + 1)

    _to_querystring(data)

    return joinChar.join(result).strip(joinChar)

def to_quote_mysql(data):
    if not validate.isString(data):
        return data

    if validate.isBlank(data):
        return "''"

    if validate.strIsNumeric(data):
        return data.strip("'").strip('"')
            
    return "'" + data.strip("'").strip('"') + "'"

def add_time(dt, **kwargs):
    return dt + datetime.timedelta(**kwargs)

def subtract_time(dt, **kwargs):
    return dt - datetime.timedelta(**kwargs)

def wo_meta(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.all_except(item, lambda attr: validate.strStartsWith(attr, '_') or attr in args))

def only_meta(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.only_with(item, lambda attr: validate.strStartsWith(attr, '_') or attr in args))

def wo_ansible(data, *args):
    return dot.manipulate(data, lambda item, idx: dot.all_except(item, lambda attr: validate.strStartsWith(attr, 'ansible_') or attr in args))

# def _wo_omitted(data):
#     ret = {}

#     for dataKey, dataVal in dot.dot(data).items():
#         if not validate.isOmitted(dataVal):
#             ret[dataKey] = dataVal
    
#     return dot.undot(ret)

def _wo_omitted(data):
    paths_to_remove = []

    # Collect all paths that need removal
    def collect(path, value):
        if validate.isOmitted(value):
            paths_to_remove.append(path)

    dot.walk_recursive(data, collect)

    # Remove the values from the original data structure
    for path in paths_to_remove:
        parent = data
        for p in path[:-1]:
            parent = parent[p]
        key = path[-1]
        if isinstance(parent, dict):
            parent.pop(key, None)
        elif isinstance(parent, list) and isinstance(key, int) and key < len(parent):
            parent[key] = None  # Optionally remove or set to None

    return data

def wo_omitted(data):
    if validate.isDict(data):
        # return dot.walk_recursive(data, lambda path, dataElem: printmeee(path, dataElem))
        return _wo_omitted(data)
    
    ret = []

    for dataEntry in data:
        if not validate.isOmitted(dataEntry):
            ret.append(_wo_omitted(dataEntry))
    
    return ret

def printmeee(path, data):
    print(path)
    return data

def items2dict(data, key_name):
    ret = {}

    for item in data:
        ret[item[key_name]] = item
    
    return ret

def dict2items(data):
    ret = []

    for dataKey, item in data.items():
        ret.append({'key': dataKey, 'value': helper.to_json_safe(item)})

    return ret

def to_python(data):
    import pprint
    return pprint.pformat(data)

def walk_test(data, test_name, *args, **kwargs):
    validate.required(['list'], data, 'data')
    validate.required(['string'], test_name, 'testName')
    jinja_object = jinja.Jinja()
    
    meta_kwargs = dot.only_with(kwargs, lambda attr: validate.strStartsWith(attr, '_'))
    test_kwargs = dot.only_with(kwargs, meta_kwargs.keys()) if validate.filled(meta_kwargs) else kwargs    
    wants_first = meta_kwargs.get('_first', False)

    ret = []
    for item in helper.toIterable(data):
        test_args = list(args)
        test_args.insert(0, item)
        test_result = jinja_object.test(test_name, *test_args, **test_kwargs)
        
        if (test_result and wants_first):
            return item
        
        ret.append(item)
    
    return ret

def walk_filter(data, filter_name, *args, **kwargs):
    validate.required(['list'], data, 'data')
    validate.required(['string'], filter_name, 'filterName')
    jinja_object = jinja.Jinja()

    meta_kwargs = dot.only_with(kwargs, lambda attr: validate.strStartsWith(attr, '_'))
    filter_kwargs = dot.only_with(kwargs, meta_kwargs.keys()) if validate.filled(meta_kwargs) else kwargs    
    wants_append = meta_kwargs.get('_append', False)

    ret = []
    for idx, item in enumerate(helper.toIterable(data)):
        filter_args = list(args)
        filter_args.insert(0, item)
        if wants_append:
            ret.append(jinja_object.filter(filter_name, *filter_args, **filter_kwargs))
        else:
            ret[idx]=jinja_object.filter(filter_name, *filter_args, **filter_kwargs)

    return ret

def walk_combine(data, *args, **kwargs):
    validate.required(['list'], data, 'data')
    jinjaObj = jinja.Jinja()

    ret = []

    for idx, item in enumerate(helper.toIterable(data)):
        terms = [item]
        for comb_item in args:
            terms.append(comb_item[idx])
        
        ret.append(jinjaObj.filter('combine', *terms, **kwargs))

    return ret

def unique(data):
    if validate.isIterableOfDicts(data):
        seen = set()
        unique = []
        for d in data:
            h = helper.dict_hash(d)
            if h not in seen:
                seen.add(h)
                unique.append(d)
        return unique

    return data

def to_module(data):
    if validate.isIterableOfDicts(data):
        seen = set()
        unique = []
        for d in data:
            h = helper.dict_hash(d)
            if h not in seen:
                seen.add(h)
                unique.append(d)
        return unique

    return data

def combine_match(data, items, attribute, *args, **kwargs):
    is_prepare = kwargs.get('prepare', False)
    kwargs_filter = dot.all_except(kwargs, 'prepare')

    ret = {}
    for item in items:
        pattern = item.get(attribute)
        if not pattern:
            continue
            
        if is_prepare:
            pattern = helper.str_wrap(pattern, '^', '$')
            
        if re.match(rf"{pattern}", data):
            ret = dot.combine(ret, item, **kwargs_filter)
        
    return ret

def switch_query(data, query, *args, **kwargs):
    results = kwargs.get('results', [])
    default = kwargs.get('default', None)
    placeholder = helper.placeholder()

    fnKwargs = dot.all_except(kwargs, ['results'])
    fnKwargs['first'] = True
    fnKwargs['default'] = placeholder

    ret = default
    for idx, bindings in enumerate(helper.toIterable(args)):
        if dot.query(data, query, *bindings, **fnKwargs) != placeholder:
            return results[idx]

    return ret

class FilterModule(object):
    def filters(self):
        return {
            'to_lofs': helper.to_list_dicts,
            'to_nv': to_nv,
            'to_iterable': helper.toIterable,
            'to_fs_resolved': to_fs_resolved,
            'to_fs_defaults': to_fs_defaults,
            'chk_type': lambda data: type(data),
            'to_querystring': to_querystring,
            'to_quote_mysql': to_quote_mysql,
            'add_time': add_time,
            'subtract_time': subtract_time,
            'wo_meta': wo_meta,
            'items2dict': items2dict,
            'dict2items': dict2items,
            'to_python': to_python,
            'wo_omitted': wo_omitted,
            'walk_test': walk_test,
            'walk_filter': walk_filter,
            'walk_combine': walk_combine,
            'wo_ansible': wo_ansible,
            'req_dirs': helper.required_dirs,
            'unique': unique,
            'to_json_safe': helper.to_json_safe,
            'only_meta': only_meta,
            'to_module': to_module,
            'combine_match': combine_match,
            'switch_query': switch_query,
        }