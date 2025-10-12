import re
from itertools import product
from typing import Optional, Mapping, Sequence
from ansible.plugins.action import ActionBase
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper, Validator
from ansible.plugins.loader import lookup_loader

class Docker(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)

    def actions(self):
        ret = []

        is_exec_fs = not self.tag_run_has('no_fs') or not self.tag_skip_has('fs')
        for host in self.play_batch():
            fs_item_base = {'_meta': {'mod': '', 'host': host}}
            if is_exec_fs:
                ret.append(Data.combine(fs_item_base.copy(), {'value': '/docker/common/.*', '_meta': {'mod': 'fs_filter'}}, recursive=True))
                
            fs_item_handler_base = {'cmd': '', '_module': {'name': 'shell', 'ignore_errors': True}}
            for mod in ['container', 'network']:
                if self.mod_eligible(mod):
                    for entry in self._get_eligible_items(mod, host):
                        item = entry.copy()

                        if mod == 'container':
                            item = self._resolve_action_container_service(host, item)
                            if Validate.blank(item):
                                continue
                            
                            item = self._resolve_action_container_tz_utc(item)
                            
                            if is_exec_fs:
                                for fs_path in (item.get('volumes', []) + Helper.to_iterable(item.get('env_file', ''))):
                                    entry = re.escape(str(fs_path).split(':', 1)[0] if ':' in fs_path else fs_path) + '.*'
                                    ret.append(Data.combine(fs_item_base.copy(), {'value': entry, '_meta': {'mod': 'fs_filter'}}, recursive=True))
                                    fs_item_handler = Data.combine(fs_item_base.copy(), {'_p': entry, '_meta': {'mod': 'fs_default', 'handler': fs_item_handler_base.copy()}}, recursive=True)
                                    Data.set(fs_item_handler, '_meta.handler.cmd', f'docker stop {item.get('name', '')}; docker rm {item.get('name', '')}')
                                    ret.append(fs_item_handler.copy())
                        
                        ret.append(Data.combine(item, {'_meta': {'mod': mod, 'host': host}}))

        return ret
    
    def _resolve_action_container_service(self, host: str, item: Mapping)-> dict:
        item = dict(item)
        cnt_service = Data.get(item, '_meta.service')
        if Validate.blank(cnt_service):
            return item

        cnt_service = cnt_service if Validate.is_string(cnt_service) else item['name']
        cnt_service = self.host_vars(host, f'h_services.{cnt_service}', {})
        
        if Validate.blank(cnt_service):
            return {}

        item_service = {
            'domainname': item.get('domainname', self.vars('_domain', '')),
            'hostname': item.get('hostname', cnt_service.get('fqdn', '')),
            'image': item.get('image', Data.get(cnt_service, 'docker.image', '')),
            'state': item.get('state', 'started'),
            'restart_policy': item.get('restart_policy', 'always'),
            'pull': item.get('pull', 'always'),
            'etc_hosts': {
                'host.docker.internal': item.get('etc_hosts', {}).get('host.docker.internal', 'host-gateway')
            },
            'networks': item.get('networks', []),
            '_meta': {
                'tz_utc': True,
            }
        }

        cnt_network_blrm = Data.first(item_service['networks'], lambda network: network['name'] == 'blrm', {})
        if Validate.blank(cnt_network_blrm):
            cnt_network_blrm = {'name': 'blrm'}
            cnt_service_v4 = cnt_service.get('v4', '')
            cnt_service_v6 = cnt_service.get('v6', '')
            if Validate.filled(cnt_service_v4):
                cnt_network_blrm['ipv4_address'] = cnt_service_v4
            if Validate.filled(cnt_service_v4):
                cnt_network_blrm['ipv6_address'] = cnt_service_v6
            item_service['networks'].insert(0, cnt_network_blrm.copy())
        
        return Data.combine(item, item_service, recursive = True)

    def _resolve_action_container_tz_utc(self, item: Mapping)-> dict:
        item = dict(item)
        cnt_tz_utc = Data.get(item, '_meta.tz_utc')
                            
        if cnt_tz_utc != True:
            return item
        
        Data.append(item, 'volumes', ['/usr/share/zoneinfo/UTC:/etc/localtime:ro', '/usr/share/zoneinfo/UTC:/etc/timezone:ro'], extend=True, unique=True)
        Data.set(item, 'env.TZ', 'UTC')
        Data.set(item, 'env.TIMEZONE', 'UTC')

        return item
    
    def _get_eligible_items(self, target: str, host: str, filter_key: str = 'name')-> list:
        filtered = self.host_arg_vars(f'filters.{target}', host=host)
        items = self.host_arg_vars(target, host=host)
        return Data.iterate(items, lambda item: Validate.str_is_regex(item[filter_key], filtered, prepare=True) and self.item_eligible(item), mode='filter') #type: ignore

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        ret = {'op': {'required': True, 'type': 'string', 'allowed': [op]}}
        
        if op == 'actions':
            related = {
                'tags': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                    'run': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                    'skip': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                }},
                'vars': {
                    'required': False,
                    'type': 'dict',
                    'default': {},
                    'schema': {
                        'container': {'required': False, 'type': 'string', 'default': 'docker__container'},
                        'network': {'required': False, 'type': 'string', 'default': 'docker__network'},
                        'filters': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                            'container': {'required': False, 'type': 'string', 'default': 'docker__filter_container'},
                            'network': {'required': False, 'type': 'string', 'default': 'docker__filter_network'},
                        }},
                    }
                },
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return Data.combine(related, ret, recursive = True)