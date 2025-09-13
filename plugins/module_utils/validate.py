def is_string(data):
    return isinstance(data, str)

def is_list(data):
    return isinstance(data, list)

def is_tuple(data):
    return isinstance(data, tuple)

def is_iterable(data):
    return is_list(data) or is_tuple(data)

def is_dict(data):
    return isinstance(data, dict)

def is_omitted(data):
    return is_string(data) and data.startswith('__omit_place_holder__')

def is_blank(data):
    from ansible.template import AnsibleUndefined
    
    if is_string(data) and data.strip() == '':
        return True
    elif is_iterable(data) and len(data) == 0:
        return True
    elif is_dict(data) and len(data.keys()) == 0:
        return True
    elif data is None:
        return True
    elif isinstance(data, AnsibleUndefined):
        return True
    elif is_omitted(data):
        return True
    
    return False

def is_filled(data):
    return not is_blank(data)

def blank(data):
    return is_blank(data)

def filled(data):
    return is_filled(data)