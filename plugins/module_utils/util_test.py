from ansible.plugins.test.core import test_undefined

def is_ansible_undefined(data):
    return test_undefined(data)
