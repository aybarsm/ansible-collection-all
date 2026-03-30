### BEGIN: Imports
import typing as t
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

CONF: dict[str, t.Any] = {
    'vars': {
        'config': {
            'type': 'dict',
            'combine_kwargs': {
                'recursive': True
            },
            'default': {
                'getent': {
                    'user': {
                        'database': 'passwd',
                    },
                    'group': {
                        'database': 'group',
                    },
                },
            },
        },
        'authorized_key': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'user',
            'filter': True
        },
        'group': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'known_hosts': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'ssh_config': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'host',
            'filter': True
        },
        'sudoers': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'user': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'getent_force': {
            'type': 'bool',
            'default': False
        }
    }
}