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
                'sudoers': {
                    'src': 'templates/sudoers.j2',
                    'dest': '/etc/sudoers.d/99-blrm',
                },
                'ssh_config': {
                    'src': 'templates/ssh_config.j2',
                    'dest': '/etc/ssh/ssh_config.d/99-blrm.conf',
                },
                'sshd_config': {
                    'src': 'templates/sshd_config.j2',
                    'dest': '/etc/ssh/sshd_config.d/99-blrm.conf',
                },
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