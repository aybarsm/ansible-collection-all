def main():
    from ansible.module_utils.basic import AnsibleModule
    from ansible_collections.aybarsm.all.plugins.module_utils.tools.swagger import Swagger

    module = AnsibleModule(argument_spec = {'test_me': {'type': 'str', 'required': True}})
    # module.exit_json(**{'response': {'loaded': jinja.loaded(), 'errors': jinja.errors()}})
    # module.exit_json(**{'response': test_undefined(testme)})
    module.exit_json(**{'response': {'ok': 'ok'}})

if __name__ == '__main__':
    main()
