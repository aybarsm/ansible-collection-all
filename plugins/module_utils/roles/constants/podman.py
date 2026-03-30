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
                'recursive': True,
            },
            'default': {
                'containers': {
                    'src': 'templates/containers.conf.j2',
                    'dest': '/etc/containers/containers.conf',
                    'content': None,
                },
                'storage': {
                    'src': 'templates/storage.conf.j2',
                    'dest': '/etc/containers/storage.conf',
                    'content': None,
                },
                'registries': {
                    'src': 'templates/registries.conf.j2',
                    'dest': '/etc/containers/registries.conf',
                    'content': {
                        'unqualified-search-registries': ['docker.io', 'quay.io', 'registry.fedoraproject.org', 'ghcr.io'],
                    },
                },
                'mounts': {
                    'src': 'templates/mounts.conf.j2',
                    'dest': '/etc/containers/mounts.conf',
                    'content': None,
                },
                'seccomp': {
                    'src': 'templates/seccomp.conf.j2',
                    'dest': '/etc/containers/seccomp.conf',
                    'content': None,
                },
                'policy': {
                    'src': 'templates/policy.json.j2',
                    'dest': '/etc/containers/policy.json',
                    'content': None,
                },
            },
        },
        'rootless': {
            'type': 'dict',
            'combine_kwargs': {
                'recursive': True
            },
            'default': {
                'users': {},
                'zfs': {
                    'users': [],
                    'pool': {
                        'name': None
                    },
                    'zone': {
                        'name': 'users',
                        'config': {
                            'mountpoint': 'none',
                            'zoned': 'on'
                        },
                        'service': {
                            'name': 'podman_zfs_zone.service',
                            'src': 'templates/zfs_zone.service.j2'
                        },
                        'sudoers': {
                            'dest': '/etc/sudoers.d/podman',
                            'src': 'templates/zfs_sudoers.j2'
                        }
                    },
                    'dataset': {
                        'name': 'containers',
                        'config': {
                            'mountpoint': 'none',
                            'atime': 'off',
                            'compression': 'lz4',
                            'xattr': 'sa',
                            'sync': 'standard',
                            'redundant_metadata': 'all',
                            'dnodesize': 'auto',
                            'com.sun:auto-snapshot': False
                        },
                        'permissions': ['create', 'destroy', 'mount', 'snapshot']
                    },
                },
            },
        },
        'container_copy': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'container_exec': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'container_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'container': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'containers': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'export': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'generate_systemd': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'image_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'image': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'import': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'load': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'login': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'logout': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'network_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'network': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'play': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'pod_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'pod': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'prune': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'runlabel': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'save': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'search': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'secret_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'secret': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'system_connection_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'system_connection': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'tag': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'volume_info': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        },
        'volume': {
            'type': 'list_of_dicts',
            'exclude': ['cli'],
            'unique_by': 'name',
            'filter': True
        }
    },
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
}