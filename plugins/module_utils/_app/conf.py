### BEGIN: Imports
import typing as t
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

CONF: dict[str, t.Any] = {
    'modules': {
        'ansible_collections.aybarsm.utils.plugins': {
            'module_utils': {

            },
        },
    },
    'params': {
        'Factory': {
            'Play': {
                'meta': {
                    'base': [('defaults', {}),],
                    'cache': [('cache_make', False, 'make')],

                }
            },
        },
    },
    'ansible': {
        'entrypoints': [
            'ansible.cli.adhoc',
            'ansible_builder.cli',
            'ansible_collections.ansible_community',
            'ansible.cli.config',
            'ansible.cli.console',
            'ansible.cli.doc',
            'ansible.cli.galaxy',
            'ansible.cli.inventory',
            'ansiblelint.__main__',
            'ansible.cli.playbook',
            'ansible.cli.pull',
            'ansible_test._util.target.cli.ansible_test_cli_stub',
            'ansible.cli.vault',
        ],
        'prefixes': {
            'a.b.': "ansible.builtin.",
            'a.u.': "ansible.utils.",
            'c.g.': "community.general.",
            'ayb.a.': 'aybarsm.all.',
            'ayb.u.': 'aybarsm.utils.',
        },
        'blanks': [
            ['ansible._internal._templating._jinja_common', 'UndefinedMarker'],
            ['ansible.template', 'AnsibleUndefined'],
            ['ansible._internal._templating._utils', '_OmitType']
        ],
    },
    'validate': {
        'aliases': {
            '==': 'eq',
            'equalto': 'eq',
            'ne': 'neq',
            '!=': 'neq',
            '>': 'gt',
            "greaterthan": 'gt',
            '>=': 'ge',
            '<': 'lt',
            'lessthan': 'lt',
            '<=': 'le',
        },
    },
    'regex': {
        'data': {
            'query': {
                'parentheses': r'\\(\\s*([a-z][a-z0-9_.]*\\s+[a-z][a-z0-9_.]*(?:\\s+(?:\\?|\\:[a-z][a-z0-9_]*))?)\\s*\\)',
                'named_bindings': r'[\(+|\s]?:+([A-Za-z0-9_]+)[\)+|\s]?',
            }
        },
        'net': {
            'ip': {
                'v4': r'^([01]?\d\d?|2[0-4]\d|25[0-5])(?:\.(?:[01]?\d\d?|2[0-4]\d|25[0-5])){3}(?:\/[1-9]|\/[0-2]\d|\/3[0-2])?$',
                'v4_address': r'^([01]?\d\d?|2[0-4]\d|25[0-5])(?:\.(?:[01]?\d\d?|2[0-4]\d|25[0-5])){3}$',
                'v4_network': r'^([01]?\d\d?|2[0-4]\d|25[0-5])(?:\.(?:[01]?\d\d?|2[0-4]\d|25[0-5])){3}\/(?:[1-9]|[0-2]\d|3[0-2])$',
                'v6': r'^(([0-9a-fA-F]{1,4}:){7,7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|:((:[0-9a-fA-F]{1,4}){1,7}|:)|fe80:(:[0-9a-fA-F]{0,4}){0,4}%[0-9a-zA-Z]{1,}|::(ffff(:0{1,4}){0,1}:){0,1}((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])|([0-9a-fA-F]{1,4}:){1,4}:((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9]))(?:\/[1-9]|\/[1-9][1-9]|\/1[0-2][0-8])?$',
                'v6_address': r'^(([0-9a-fA-F]{1,4}:){7,7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|:((:[0-9a-fA-F]{1,4}){1,7}|:)|fe80:(:[0-9a-fA-F]{0,4}){0,4}%[0-9a-zA-Z]{1,}|::(ffff(:0{1,4}){0,1}:){0,1}((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])|([0-9a-fA-F]{1,4}:){1,4}:((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9]))$',
                'v6_network': r'^(([0-9a-fA-F]{1,4}:){7,7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|:((:[0-9a-fA-F]{1,4}){1,7}|:)|fe80:(:[0-9a-fA-F]{0,4}){0,4}%[0-9a-zA-Z]{1,}|::(ffff(:0{1,4}){0,1}:){0,1}((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])|([0-9a-fA-F]{1,4}:){1,4}:((25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9])\.){3,3}(25[0-5]|(2[0-4]|1{0,1}[0-9]){0,1}[0-9]))\/(?:[1-9]|[1-9][1-9]|1[0-2][0-8])$',
            },
            'mac_address': r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$',
        },
        'md5': r'^[0-9a-f]{32}$',
    },
    'data_filter': {
        'defaults': {
            'bindings': {
                'named': {
                    'true_': True,
                    'false_': False,
                    'none_': None,
                },
            },
        },
        'test': {
            'prefixes': {
                'a.b.': "ansible.builtin.",
                'a.u.': "ansible.utils.",
                'c.g.': "community.general.",
                'ayb.a.': 'aybarsm.all.',
                'ayb.u.': 'aybarsm.utils.',
            },
        },
        'test_map': {

        },
    },
    'fs': {
        'lvm': {
            'sections': ['config', 'devices', 'allocation', 'backup', 'global', 'activation', 'metadata', 'report', 'dmeventd', 'tags'],
        },
    },
    'podman': {
        'rootless': {
            'paths': {
                'local.systemd': '.local/share/systemd/user',
                'local.containers.base': '.local/share/containers',
                'config.systemd': '.config/systemd/user/default.target.wants',
                'config.containers.base': '.config/containers',
            },
            'files': {
                'config.containers.registries': 'registries.conf',
                'config.containers.storage': 'storage.conf',
            },
        },
    },
}