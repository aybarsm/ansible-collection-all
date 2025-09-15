from ansible.module_utils.basic import AnsibleModule, _load_params
from ansible_collections.aybarsm.all.plugins.module_utils.powerdns_api import powerdns_api

def main():
    api = powerdns_api({
        'default_params': {
            'request_path': '/servers/{server_id}/zones/{zone_id}',
            'request_method': 'PATCH',
        }
    })
    
    module = AnsibleModule(**api.arguments())
    query = powerdns_api({
        'default_params': {
            'request_path': '/servers/{server_id}/zones/{zone_id}',
            'request_method': 'PATCH',
        }
    })

    module.exit_json(**{'response': api.make_result(module)})

if __name__ == '__main__':
    main()