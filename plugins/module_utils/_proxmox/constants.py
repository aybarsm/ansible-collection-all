CONF = {
    'role_cfg_vars': [
        'proxmox__common',
        'proxmox__node',
        'proxmox__pve',
        'proxmox__pve_cluster',
    ],
    'markers': {
        'sshd_config': 'Proxmox SSH Daemon Configuration (managed by ansible)',
        'secure_sshd': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
        'pve': {
            'cluster': {
                'hosts_file_adjusted': 'Proxmox PVE Adjusted Hosts File Configuration (managed by ansible)',
                'hosts_file_cluster': 'Proxmox PVE Cluster Hosts File Configuration (managed by ansible)',
                'ssh_config': 'Proxmox PVE Cluster SSH Client Configuration (managed by ansible)',
                'sshd_config': 'Proxmox PVE Cluster SSH Daemon Configuration (managed by ansible)',
                'known_hosts': 'Proxmox PVE Cluster Known Hosts File Configuration (managed by ansible)'
            }
        },
    },
    'role_cfg_types': {
        'node_roles': 'iterable',
        'node_sshd_config_extra_lines': 'iterable',
        'node_ssh_port': 'int',
        'enterprise': 'truthy',
    },
    # 'role_cfg_defaults': [
    #     'node_ssh_port', 
    #     'node_sshd_config_extra_lines',
    #     'node_path_sshd_config', 
    #     'node_sshd_config_insert_before',
    #     'node_sshd_config_insert_after'
    #     'enterprise',
    #     'pve_cluster',
    # ],
    'tags': [
        'deploy', 
        'pve::cluster::deploy', 
        'pve::deploy'
    ],
    'tasks': {
        'result_role_data': 'proxmox__data.result',
        'result_host_data': 'proxmox__host_data.result',
        'pve_c': {
            'ssh_key': 'proxmox__exec_cluster_root_user.ssh_public_key',
            'stat_ssh_key': 'proxmox__stat_cluster_root_user_ssh_public_key.stat.exists',
            'content_ssh_key': 'proxmox__get_cluster_root_user_ssh_public_key.content',
            'content_known_hosts': 'proxmox__get_cluster_root_user_ssh_known_hosts.content',
            'content_host_key': 'proxmox__get_cluster_host_public_key_file.content',
            'content_hosts': 'proxmox__get_cluster_hosts_file.content',
        }
    },
    'regex': {
        'pvecm': {
            'cluster_missing': '^Error:.*is this node part of a cluster?$'
        }
    }
}

VALIDATION_COMMON = {
    'ignore_none_values': False,
    'mandatory_validations': tuple([
        'nullable', 
        'filled_when', 
        'filled_unless', 
        'blank_when', 
        'blank_unless',
    ]),
    'priority_validations': tuple([
        'nullable', 
        'readonly',
        'type',
        'filled_when', 
        'filled_unless',
        'blank_when', 
        'blank_unless',
        'empty',
    ]),
    'schema': {
        'node': {
            'sshd_config': [
                {
                'sshd_config_insert_before': {
                        'required': True,
                        'empty': False,
                    },
                'sshd_config_insert_after': {
                        'required': False,
                        'nullable': True,
                        'default': None,
                        'allowed': [None],
                    },
                },
                {
                'sshd_config_insert_before': {
                        'required': False,
                        'nullable': True,
                        'default': None,
                        'allowed': [None],
                    },
                'sshd_config_insert_after': {
                        'required': True,
                        'empty': False,
                    },
                }
            ]
        },
        'pve': {
            'cert': {
                'filled_unless': {
                    'certificate_chain': None,
                    'certificate_key': None,
                },
            },
            'cluster': {
                'filled_unless': {
                    'cluster_inventory': None,
                    'cluster_name': None,
                    'cluster_initatitor': None,
                    'cluster_link_primary': None,
                    'cluster_links': [],
                },
            },
        },
    },
}

VALIDATION_SCHEMAS = {
    'node': {
        'hostname': {
            'type': 'string',
            'required': True,
            'empty': False,
        },
        'domain': {
            'type': 'string',
            'required': False,
            'regex': '^([a-z0-9-]{2,63}|(?:[a-z0-9-]+\\.)+[a-z0-9-]{2,63})$'
        },
        'ssh_port': {
            'type': 'integer',
            'required': True,
            'empty': False,
            'min': 1,
            'max': 65535,
        },
        'roles': {
            'type': 'list',
            'required': True,
            'empty': False,
            'allowed': ['pve', 'ceph', 'pbs', 'pmg'],
            'schema': {
                'type': 'string',
            },
        },
        'path_sshd_config': {
            'type': 'string',
            'required': True,
            'empty': False,
        },
        'sshd_config_insert_before': {
            'type': 'string',
            'oneof_schema': VALIDATION_COMMON['schema']['node']['sshd_config'],
        },
        'sshd_config_insert_after': {
            'type': 'string',
            'oneof_schema': VALIDATION_COMMON['schema']['node']['sshd_config'],
        },
    },
    'pve': {
        'repositories': {
            'type': 'list',
            'required': False,
            'default': [],
            'allowed': [],
            'schema': {
                'type': 'string',
            },
        },
        'certificate_chain': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cert']['filled_unless'],
        },
        'certificate_key': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cert']['filled_unless'],
        },
        'certificate_key_passphrase': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
        },
        'cluster_inventory': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cluster']['filled_unless'],
        },
        'cluster_name': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cluster']['filled_unless'],
        },
        'cluster_initatitor': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cluster']['filled_unless'],
        },
        'cluster_link_primary': {
            'type': 'string',
            'required': False,
            'nullable': True,
            'default': None,
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cluster']['filled_unless'],
            'ip': True,
        },
        'cluster_links': {
            'type': 'list',
            'required': False,
            'default': [],
            'filled_unless': VALIDATION_COMMON['schema']['pve']['cluster']['filled_unless'],
            'schema': {
                'type': 'string', 
                'ip': True,
            },
        },
    },
    'pve_cluster': {
        'name': {
            'type': 'string',
            'required': True,
            'empty': False,
        },
        'inventory': {
            'type': 'string',
            'required': True,
            'empty': False,
        },
        'initatitor': {
            'type': 'string',
            'required': True,
            'empty': False,
        },
        'links': {
            'type': 'list',
            'required': True,
            'empty': False,
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'schema': {
                    'address': {
                        'type': 'ip_address',
                        'required': True,
                        'empty': False,
                    },
                    'priority': {
                        'type': 'integer',
                        'required': False,
                        'nullable': True,
                        'default': None,
                        'min': 1,
                    },
                },
            },
        },
        'nodeid': {
            'type': 'integer',
            'required': False,
            'nullable': True,
            'default': None,
            'min': 1,
        },
        'votes': {
            'type': 'integer',
            'required': False,
            'nullable': True,
            'default': None,
            'min': 1,
        },
        'domains': {
            'type': 'list',
            'required': False,
            'empty': True,
            'default': [],
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'allow_unknown': True,
                'schema': {
                    'realm': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                    },
                    'type': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                        'allowed': ['ad', 'ldap', 'openid', 'pam', 'pve'],
                    },
                },
            },
        },
        'groups': {
            'type': 'list',
            'required': False,
            'empty': True,
            'default': [],
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'allow_unknown': True,
                'schema': {
                    'groupid': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                    },
                },
            },
        },
        'roles': {
            'type': 'list',
            'required': False,
            'empty': True,
            'default': [],
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'allow_unknown': True,
                'schema': {
                    'roleid': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                    },
                },
            },
        },
        'users': {
            'type': 'list',
            'required': False,
            'empty': True,
            'default': [],
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'allow_unknown': True,
                'schema': {
                    'userid': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                        'regex': '^[a-zA-Z][a-zA-Z0-9-_]+\\@[a-zA-Z][a-zA-Z0-9-_]+$',
                    },
                },
            },
        },
        'acl': {
            'type': 'list',
            'required': False,
            'empty': True,
            'default': [],
            'schema': {
                'type': 'dict',
                'required': True,
                'empty': False,
                'allow_unknown': True,
                'schema': {
                    'path': {
                        'type': 'string',
                        'required': True,
                        'empty': False,
                    },
                    'roles': {
                        'type': 'list',
                        'required': True,
                        'empty': False,
                        'schema': {
                            'type': 'string',
                            'required': True,
                            'empty': False,
                        },
                    },
                },
            },
        },
    },
}

VALIDATOR_ARGS = {
    'node': {
        'schema': VALIDATION_SCHEMAS['node'],
        'ignore_none_values': VALIDATION_COMMON['ignore_none_values'],
        'mandatory_validations': VALIDATION_COMMON['mandatory_validations'],
        'priority_validations': VALIDATION_COMMON['priority_validations'],
    },
    'pve': {
        'schema': VALIDATION_SCHEMAS['pve'],
        'ignore_none_values': VALIDATION_COMMON['ignore_none_values'],
        'mandatory_validations': VALIDATION_COMMON['mandatory_validations'],
        'priority_validations': VALIDATION_COMMON['priority_validations'],
    },
}