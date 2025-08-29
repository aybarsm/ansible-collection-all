from __future__ import annotations
import random, string, math, re
from datetime import datetime, timezone
from ansible_collections.aybarsm.all.plugins.common import validate, jinja, helper

def filter(data, callback, **kwargs):
    validate.require(['dict', 'iterable_of_dicts'], data, 'data', fn = 'data.filter')

    default = get(kwargs, 'default', None)
    first = True if validate.isDict(data) else get(kwargs, 'first', False) == True
    last = False if validate.isDict(data) else get(kwargs, 'last', False) == True
    key = get(kwargs, 'key', False) == True
    # TODO: Implement
    # pluck = kwargs.get('pluck', '')
    
    ret = []
    
    includeIdx = helper.fnReqPosArgCount(callback) > 1
    for idx, item in enumerate(helper.toIterable(data)):
        res = callback(item, idx) if includeIdx else callback(item)
        if res:
            ret.append(idx if key else item)
        
        if res and first:
            break
    
    return default if len(ret) == 0 else (ret[0] if first else (ret[-1] if last else ret))

def has(data, *args, **kwargs):
    validate.require(['dict', 'iterableofdicts'], data, 'data', fn = 'data.has')

    randLen = 32
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond * 1000:09d}Z"

    placeholder = '|'.join([
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.ceil(randLen/2))),
        ts,
        ''.join(random.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits) for _ in range(math.floor(randLen/2)))
    ])

    src = helper.toIterable(data)
    keys = helper.toIterable(args)
    isAll = kwargs.get('all', False) == True

    if isAll:
        callback = lambda item: all([get(item, key, placeholder) != placeholder for key in keys])
    else:
        callback = lambda item: any([get(item, key, placeholder) != placeholder for key in keys])
    
    kwargsCb = {
        'key': True,
        'default': [],
    }

    return len(filter(src, callback, **kwargsCb)) == len(src)

def contains(data, *args, **kwargs):
    validate.require(['iterable'], data, 'data', fn = 'data.contains')

    src = helper.toIterable(data)
    items = list(args)
    isAll = kwargs.get('all', False) == True

    return all([item in src for item in items]) if isAll else any([item in src for item in items])

def get(data, key, default=None, **kwargs):
    if key is None:
        return data
    
    keys = key if isinstance(key, list) else str(key).split('.')
    
    if validate.blank(keys):
        return data

    for i, segment in enumerate(keys):
        if validate.isAnsibleMapping(data):
            if (kwargs.get('debug', False)):
                print('Ansible Mapping: ', segment)
            data = dict(data)
        
        if (kwargs.get('debug', False)):
            print('Start', segment, type(data).__name__)
        
        if (validate.isInt(segment) or validate.isStringDigit(segment)) and validate.isIterable(data):
            if len(data) - 1 > int(segment):
                data = data[int(segment)]
            else:
                data = default
                break
        elif validate.isString(segment) and segment == '*' and (validate.isIterable(data) or validate.isDict(data)):
            data = data.values() if validate.isDict(data) else data
        elif validate.isMapping(data):
            if validate.isDict(data):
                if segment in data:
                    data = data[segment]
                else:
                    data = default
                    break
            
        else:
            data = default
            break

    if validate.isAnsibleMapping(data):
        data = dict(data)
    
    return data
    
def set(data, *args, **kwargs):
    if not validate.jinjaTest('even', len(args)):
        raise ValueError('data.set :: Amount of arguments must be even')
    
    forceDict = kwargs.get('forceDict', False) == True
    
    for i in range(0, len(args), 2):
        key, value = args[i:i+2]
        keys = key if isinstance(key, list) else str(key).split('.')
        current = data

        for i, segment in enumerate(keys):
            if not forceDict and isinstance(segment, str) and segment.isdigit():
                segment = int(segment)
            
            if i == len(keys) - 1:
                if not forceDict and isinstance(current, list) and isinstance(segment, int):
                    while len(current) <= segment:
                        current.append(None)
                    current[segment] = value
                elif isinstance(current, dict):
                    current[segment] = value
            else:
                next_segment = keys[i + 1]
                if not forceDict and isinstance(next_segment, str) and next_segment.isdigit():
                    next_segment = int(next_segment)
                    if segment not in current or not isinstance(current[segment], list):
                        current[segment] = []
                    while len(current[segment]) <= next_segment:
                        current[segment].append(None)
                else:
                    if segment not in current or not isinstance(current[segment], dict):
                        current[segment] = {}
                current = current[segment]

def forget(data, *args):
    for key in args:
        keys = key if isinstance(key, list) else str(key).split('.')
        current = data

        for i, segment in enumerate(keys):
            if isinstance(segment, str) and segment.isdigit():
                segment = int(segment)
            
            if i == len(keys) - 1:
                if isinstance(current, dict):
                    current.pop(segment, None)
                elif isinstance(current, list) and isinstance(segment, int) and 0 <= segment < len(current):
                    current.pop(segment)
            else:
                if isinstance(current, dict) and segment in current:
                    current = current[segment]
                elif isinstance(current, list) and isinstance(segment, int) and 0 <= segment < len(current):
                    current = current[segment]
                else:
                    return

def dot(data, prepend=''):
    ret = {}
    
    if isinstance(data, list):
        for index, value in enumerate(data):
            new_key = f"{prepend}{index}"
            if isinstance(value, (dict, list)) and value:
                ret.update(dot(value, new_key + '.'))
            else:
                ret[new_key] = value
    elif isinstance(data, dict):
        for key, value in data.items():
            new_key = f"{prepend}{key}"
            if isinstance(value, (dict, list)) and value:
                ret.update(dot(value, new_key + '.'))
            else:
                ret[new_key] = value
    
    return ret

def undot(data):
    ret = {}
    for key, val in data.items():
        set(ret, key, val)
    
    return ret

def append(data, key, *values):
    existing = get(data, key, [])
    
    if not isinstance(existing, list):
        existing = [existing]
    
    for value in values:
        existing.append(value)

    set(data, key, existing)

def prepend(data, key, *values):
    existing = get(data, key, [])

    if not isinstance(existing, list):
        existing = [existing]

    for value in values:
        existing.insert(0, value)

    set(data, key, existing)

def set_ret(data, *args, **kwargs):
    set(data, *args, **kwargs)
    return data

def forget_ret(data, key):
    forget(data, key)
    return data

def append_ret(data, key, *values):
    append(data, key, *values)
    return data

def prepend_ret(data, key, *values):
    prepend(data, key, *values)
    return data

def fill(data, attributes):
    for key, value in attributes.items():
        data[key] = value

def only(data, *args):
    return only_with(data, *args)

def only_with(data, *args):
    if validate.isBlank(data) or validate.isBlank(args):
        return data

    test = args[0] if len(args) == 1 else None
    cPArgs = helper.fnReqPosArgCount(test) if validate.isCallable(test) else 0

    ret = {}

    if cPArgs > 0:
        for attr in data.keys():
            if (test(attr) if cPArgs == 1 else test(attr, data)):
                set(ret, attr, get(data, attr))
    else:
        for attr in args:
            if has(data, attr):
                set(ret, attr, get(data, attr))
    
    return ret

def without(data, *args):
    return all_except(data, *args)

def all_except(data, *args):
    if validate.isBlank(data) or validate.isBlank(args):
        return data
    
    test = args[0] if len(args) == 1 else None
    cPArgs = helper.fnReqPosArgCount(test) if validate.isCallable(test) else 0

    ret = data.copy()

    if cPArgs > 0:
        for attr in data.keys():
            if (test(attr) if cPArgs == 1 else test(attr, data)):
                forget(ret, attr)
    else:
        for attr in args:
            if has(ret, attr) and (not validate.isCallable(test) or (test(ret, attr))):
                forget(ret, attr)
    
    return ret

def order(data):
    return {k: order(v) if isinstance(v, dict) else v for k, v in sorted(data.items())}

def reverse(data):
    return {k: data[k] for k in sorted(data, key=lambda x: list(data.keys()).index(x), reverse=True)}

def combine(*terms, **kwargs):
    return jinja.Jinja().filter('combine', *terms, **kwargs)
    
def combineReverse(*terms, **kwargs):
    terms_reversed = reversed(terms)
    return combine(*terms_reversed, **kwargs)

def increase(data, key, by = 1):
    res = get(data, key, 0)
    res += by
    set(data, key, res)

def reduce(data, key, by = 1):
    res = get(data, key, 0)
    res -= by
    set(data, key, res)

def increase_ret(data, key, by = 1):
    increase(data, key, by)
    return data

def reduce_ret(data, key, by = 1):
    reduce(data, key, by)
    return data

def pop(data, key, *args):
    base = get(data, key, None)
    if not has(data, key) or (has(data, key) and (not validate.isList(base) or validate.isBlank(base))):
        return
    
    if not validate.isBlank(args):
        base.pop(args[0])
    else:
        base.pop()

    set(data, key, base)

def pop_ret(data, key, *args):
    pop(data, key, *args)
    return data

def defined(data, key):
    return has(data, key)

def undefined(data, key):
    return not defined(data, key)

def query(data, query, *args, **kwargs):
    argsFn = list(args)
    kwargsFn = kwargs.copy()
    def tokenize(query):
        nonlocal argsFn, kwargsFn
        bindIdx = 0
        query = query.strip().replace('((', '( (').replace('))', ') )').replace('?)', '? )')
        query = re.sub(r"\(([A-Za-z0-9])", "( \\1", query)
        query = re.sub(r"([A-Za-z0-9])\)", "\\1 )", query)
        segments = query.split()

        if segments[0] != '(' and segments.count('(') == segments.count(')'):
            segments.insert(0, '(')
            segments.append(')')
        
        for idx, segment in enumerate(segments):
            if segment == '?':
                segments[idx] = argsFn[bindIdx]
                bindIdx += 1
            elif segment.startswith(':') and segment in kwargsFn:
                segments[idx] = kwargsFn[segment]

        return segments

    def evaluate_condition(item, *argsCond):
        argsTest = list(argsCond)
        if argsTest[1] in ['is', 'not']:
            isNegate = argsTest[1] == 'not'
            
            if argsTest[2] in ['defined', 'undefined']:
                res = defined(item, argsTest[0]) if argsTest[2] == 'defined' else undefined(item, argsTest[0])
            else:
                argsTest[0] = get(item, argsTest[0])
                del argsTest[1]
                if len(argsTest) >= 3:
                    argsTest[0] = type(argsTest[2])(argsTest[0])
                res = validate.jinjaTestDynamic(*argsTest)

            if isNegate:
                res = not res
            
            return res
        else:
            argsTest[0] = get(item, argsTest[0])
            if len(argsTest) >= 3:
                argsTest[0] = type(argsTest[2])(argsTest[0])
            return validate.jinjaTestDynamic(*argsTest)

    def parse_expression(tokens):
        def evaluate(item, tokens, start_index=0):
            stack = []
            i = start_index
            current_result = None
            current_op = None
            
            while i < len(tokens):
                token = tokens[i]
                
                if token == '(':
                    sub_result, i = evaluate(item, tokens, i + 1)
                    
                    if current_result is None:
                        current_result = sub_result
                    elif current_op in ['and', '&&']:
                        current_result = current_result and sub_result
                    elif current_op in ['or', '||']:
                        current_result = current_result or sub_result
                    
                    current_op = None
                
                elif token == ')':
                    return current_result, i
                
                elif token in ['and', '&&', 'or', '||']:
                    current_op = token
                
                else:
                    condition_tokens = []
                    while i < len(tokens) and tokens[i] not in ['and', '&&', 'or', '||', '(', ')']:
                        condition_tokens.append(tokens[i])
                        i += 1
                    i -= 1
                    
                    if condition_tokens:
                        condition_result = evaluate_condition(item, *condition_tokens)
                        
                        if current_result is None:
                            current_result = condition_result
                        elif current_op in ['and', '&&']:
                            current_result = current_result and condition_result
                        elif current_op in ['or', '||']:
                            current_result = current_result or condition_result
                        
                        current_op = None
                
                i += 1
            
            return current_result, i

        def match_item(item):
            result, _ = evaluate(item, tokens)
            return result

        return match_item
    
    tokens = tokenize(query)
    
    matcher = parse_expression(tokens)
    
    default = kwargsFn.get('default', [])
    first = kwargsFn.get('first', False) == True
    pluck = kwargsFn.get('pluck', [])
    key = kwargsFn.get('key', False) == True

    if validate.isFilled(pluck):
        pluck = helper.toIterable(pluck)

    ret = []

    for idx, item in enumerate(helper.toIterable(data)):
        if matcher(item):
            if not key and not validate.blank(pluck):
                ret.append(only_with(item, *pluck))
            else:
                ret.append(idx if key else item)
        
        if first and len(ret) > 0:
            break

    return default if len(ret) == 0 else (ret[0] if first else ret)

def walk_recursive(data, callback, path=None):
    if path is None:
        path = []

    if isinstance(data, dict):
        for key, value in data.items():
            walk_recursive(value, callback, path + [key])
    elif isinstance(data, list):
        for idx, item in enumerate(data):
            walk_recursive(item, callback, path + [idx])
    else:
        callback(path, data)

def manipulate(data, callback):
    validate.required(['dict', 'list_of_dicts'], data, 'data')
    rtrDict = validate.isDict(data)
    
    ret = helper.collect(helper.toIterable(data)).map(callback).all()
    
    return ret[0] if rtrDict else ret