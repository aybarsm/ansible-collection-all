class Validate:
    @staticmethod
    def is_string(data):
        return isinstance(data, str)

    @staticmethod
    def is_list(data):
        return isinstance(data, list)
    
    @staticmethod
    def is_tuple(data):
        return isinstance(data, tuple)
    @staticmethod
    def is_iterable(data):
        return Validate.is_list(data) or Validate.is_tuple(data)
    @staticmethod
    def is_dict(data):
        return isinstance(data, dict)
    @staticmethod
    def is_omitted(data):
        return Validate.is_string(data) and data.startswith('__omit_place_holder__')

    # def is_ansible_defined(data):
    #     from ansible.plugins.test.core import test_defined
    #     return test_defined(data)

    # def is_ansible_undefined(data):
    #     from ansible.plugins.test.core import test_undefined
    #     return test_undefined(data)

    @staticmethod
    def is_blank(data):
        if Validate.is_string(data) and data.strip() == '':
            return True
        elif Validate.is_iterable(data) and len(data) == 0:
            return True
        elif Validate.is_dict(data) and len(data.keys()) == 0:
            return True
        elif data is None:
            return True
        # elif is_ansible_undefined(data):
        #     return True
        elif Validate.is_omitted(data):
            return True
        
        return False
    @staticmethod
    def is_filled(data):
        return not Validate.is_blank(data)
    @staticmethod
    def blank(data):
        return Validate.is_blank(data)
    @staticmethod
    def filled(data):
        return Validate.is_filled(data)