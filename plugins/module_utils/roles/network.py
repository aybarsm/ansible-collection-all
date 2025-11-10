import re
from typing import Any, Mapping
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.role_manager import RoleManager
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Fluent

class Network(RoleManager):
    def interfaces_file(self):
        host = self.args('config.host')
        self._set('host', host)
        var_facts_common = self.args('config.vars.facts_common')
        self._set('facts', self._template(Helper.first_filled(self.host_vars(host, var_facts_common, {}), self.vars(var_facts_common, {}), default={})))
        self._set('ifaces', Helper.mapping_to_items(self._(f'facts.hosts.{host}.iface', {})))
    
        self._set('ret', ['auto lo', 'iface lo inet loopback', ''])

        self._resolve_interfaces_dummy(host)
        self._resolve_interfaces_ethers(host)
        self._resolve_interfaces_bridges(host)

        self._append('ret', ['source /etc/network/interfaces.d/*', ''], extend=True)

        return {'content': '\n'.join(self._('ret', []))}
    
    def from_hosts_file(self):
        self._set(
            'ret', 
            Helper.from_file_hosts(self.args('config.content', ''))
        )

    def to_hosts_file(self):
        self._set(
            'ret', 
            Helper.to_file_hosts(
                self.args('config.hosts', []),
                **{
                    'error_on_duplicates': self.args('config.error_on_duplicates', True)
                }
            )
        )
    
    def from_known_hosts_file(self):
        self._set(
            'ret', 
            Helper.from_file_known_hosts(self.args('config.content', ''))
        )
    
    def to_known_hosts_file(self):
        self._set(
            'ret', 
            Helper.to_file_known_hosts(
                self.args('config.known_hosts', []),
            )
        )

    def _resolve_interfaces_dummy(self, host: str):
        ifaces = Helper.dictsort(Data.where(
            self._(f'facts.hosts.{host}.iface', {}),
            lambda iface_: iface_.get('dummy') == True,
            default={}
        ))

        for iface, conf in ifaces.items():
            conf = Fluent(conf)
            conf.append('ret.cfg', f'pre-up ip link add {iface} type dummy', unique=True, sort=True)
            self._resolve_interfaces_lines(host, conf)
    
    def _resolve_interfaces_ethers(self, host: str):
        ethers = list(sorted(Data.pluck(self._(f'facts.hosts.{host}.ethers', []), 'device')))

        if Validate.blank(ethers):
            return
        
        for device in ethers:
            conf = Data.first(
                self._('ifaces', []),
                lambda iface_: Data.get(iface_, 'value.device') == device,
                default={}
            )
            iface_bind = Data.get(conf, 'value.bind', device)
            conf = Fluent(Data.get(conf, 'value', {}))
            conf.set('device', device)
            conf.set('bind', iface_bind)
            self._resolve_interfaces_lines(host, conf)
    
    def _resolve_interfaces_bridges(self, host: str):
        ifaces = Helper.dictsort(Data.where(
            self._(f'facts.hosts.{host}.iface', {}),
            lambda iface_: iface_.get('pve') == True or iface_.get('bridge') == True,
            default={}
        ))

        for iface, conf in ifaces.items():
            self._resolve_interfaces_lines(host, Fluent(conf))

    def _resolve_interfaces_lines(self, host:str, conf: Fluent):
        iface = conf.get('bind')
        dev = Helper.first_filled(conf.get('device'), self._(f'facts.hosts.{host}.iface.{iface}.device', ''), iface)
        ips = Data.where(
            self._(f'facts.hosts.{host}.ip.all', {}),
            lambda ip_: Validate.filled(ip_.get('bind')) and ip_.get('bind') == iface and Validate.filled(Data.get(ip_, '_.cidr')),
            default=[]
        )

        if not Validate.is_truthy(conf.get('_manual')) and (Validate.filled(ips) or Validate.filled(conf.get('cfg', []))):
            self._append('ret', f'auto {dev}')
        else:
            self._append('ret', [f'iface {dev} inet manual', ''], extend=True)
            return
        
        for proto in ['v4', 'v6']:
            inet_name = 'inet' if proto == 'v4' else 'inet6'
            proto_ips = Data.where(
                ips,
                lambda ip_: ip_.get('proto') == proto,
                default = []
            )

            if Validate.filled(proto_ips):
                if conf.get('_lookup.cfg_done') != True:
                    iface_add = [f'iface {dev} {inet_name} static']
                    # iface_cfg_raw = conf.get('cfg')
                    # iface_cfg = {}
                    
                    # if Validate.filled(iface_cfg_raw):
                    #     if Validate.is_mapping(iface_cfg_raw):
                    #         iface_cfg = Helper.copy(iface_cfg_raw)
                    #     else:
                    #         for cfg_ in Helper.to_iterable(iface_cfg_raw):
                    #             cfg_ = re.sub(r'\s+', ' ', str(cfg_)).strip()
                    #             cfg_key = Str.before(cfg_, ' ').strip()
                    #             cfg_val = Str.after(cfg_, ' ').strip()
                    #             Data.append(iface_cfg, cfg_key, cfg_val)

                    if Validate.filled(conf.get('cfg')):
                        iface_add.extend(Data.map(conf.get('cfg', []), lambda cfg_: Str.pad_left(cfg_, dent=True)))
                    
                    self._append('ret', iface_add, extend=True)
                    conf.set('_lookup.cfg_done', True)
                else:
                    self._append('ret', f'iface {dev} {inet_name} static')
                
                for proto_ip in proto_ips:
                    proto_ip = Fluent(proto_ip)
                    self._append('ret', Str.pad_left(f'address {proto_ip.get('_.cidr')}', dent=True))

                    if proto_ip.filled('_gw.addr') and conf.get(f'_lookup.{proto}.gw') != True:
                        self._append('ret', Str.pad_left(f'gateway {proto_ip.get('_gw.addr')}', dent=True))
                        conf.set(f'_lookup.{proto}.gw', True)
                
                self._append('ret', '')

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        if op == 'interfaces_file':
            inventory = Data.difference(vars.get('groups', {}).get('all', []), ['vars'])

            ret = {
                'config': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'host': {'required': True, 'type': 'string', 'allowed': inventory},
                    'vars': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                        'facts_common': {'required': True, 'type': 'string'},
                    }}
                }},
            }
        elif op == 'to_known_hosts_file':
            ret = {
                'config': {
                    'required': True, 
                    'type': 'dict', 
                    'allow_unknown': True, 
                    'schema': {
                        'known_hosts': {
                            'required': True,
                            'empty': False,
                            'type': 'list',
                            'schema': {
                                'type': 'dict',
                                'anyof': [
                                    {
                                        'schema': {
                                            'raw': {
                                                'required': True,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                    {
                                        'schema': {
                                            'host': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'type': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'key': {
                                                'required': True,
                                                'nullable': False,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                    {
                                        'schema': {
                                            'hash': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'hmac_key': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'type': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'key': {
                                                'required': True,
                                                'nullable': False,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                ],
                            },
                        },
                    },
                },
            }
        elif op == 'to_hosts_file':
            ret = {
                'config': {
                    'required': True, 
                    'type': 'dict', 
                    'allow_unknown': True, 
                    'schema': {
                        'error_on_duplicates': {
                            'required': False,
                            'type': 'boolean',
                            'default': True,
                        },
                        'hosts': {
                            'required': True,
                            'empty': False,
                            'type': 'list',
                            'schema': {
                                'type': 'dict',
                                'anyof': [
                                    {
                                        'schema': {
                                            'raw': {
                                                'required': True,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                    {
                                        'schema': {
                                            'ip': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                                'ip': True,
                                            },
                                            'fqdn': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                            'hostname': {
                                                'required': False,
                                                'nullable': True,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                    {
                                        'schema': {
                                            'ip': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                                'ip': True,
                                            },
                                            'fqdn': {
                                                'required': False,
                                                'nullable': True,
                                                'type': 'string',
                                            },
                                            'hostname': {
                                                'required': True,
                                                'empty': False,
                                                'type': 'string',
                                            },
                                        },
                                    },
                                ],
                            },
                        },
                    },
                },
            }
        elif op in ['from_hosts_file', 'from_known_hosts_file']:
            ret = {
                'config': {
                    'required': True, 
                    'type': 'dict', 
                    'allow_unknown': True, 
                    'schema': {
                        'content': {
                            'required': True,
                            'empty': False,
                            'type': 'string',
                        },
                    },
                },
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return ret

    def _template(self, data, **kwargs)-> Any:
        return self._module._templar.template(data, **kwargs) if Validate.filled(data) else data #type: ignore