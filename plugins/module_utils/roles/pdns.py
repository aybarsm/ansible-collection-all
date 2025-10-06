from itertools import product
from typing import Optional, Mapping, Sequence
from ansible.plugins.action import ActionBase
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper, Validator
from ansible.plugins.loader import lookup_loader

class Pdns(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)

        tags = set(list(self.vars('ansible_run_tags', [])) + self.vars(self.args('tags', 'pdns__tags'), [])) #type: ignore
        skip_tags = set(self.vars(self.args('tags', 'pdns__skip_tags'), [])) #type: ignore
        tags = [tag for tag in tags if tag not in skip_tags]
        self._meta_set('_.run_tags', tags)

    def actions(self, action: ActionBase):
        if not self.has_run_tag('auth_zone', 'auth_record'):
            return []
        
        return self._resolve_actions(action)
        
    def _resolve_actions(self, action: ActionBase):
        process_zones = self.has_run_tag('auth_zone')
        process_records = self.has_run_tag('auth_record')
        
        zones_only = self.args('auth.filters.zone', [])
        zones = list(set([str(zone).strip('.') for zone in self.args('auth.zones', [])]))
        
        if Validate.filled(zones_only):
            zones = Data.iterate(zones, lambda zone: Validate.str_is_regex(zone, zones_only, prepare=True), mode='filter')

        if Validate.blank(zones):
            return []
        
        records_only = self.args('auth.filters.record', [])
    
        ret = []

        zones_data = self.args('auth.data', [])
        zone_var = self.args('vars.zone', 'zone')
        zone_canonical_var = self.args('vars.zone_canonical', 'zone_canonical')
        zone_serial_var = self.args('vars.zone_serial', 'zone_serial')
        zone_id_var = self.args('vars.zone_id', 'zone_id')
        zone_template_path = Helper.realpath(self.args('auth.paths.template_zone_base', ''))
        zones_template_path = Helper.realpath(self.args('auth.paths.template_zones', ''))
        zone_files = Helper.fs_glob(zones_template_path, recursive=False, dirs=False)
        zone_file_names = self._resolve_zone_file_names(list(zones)) #type: ignore
        lookup = lookup_loader.get('ansible.builtin.template', loader=action._loader, templar=action._templar)
        lookup_kwargs = {'template_vars': {}}
        module_defaults = {'_meta': {'mod': 'auth_zone'}}

        for zone in zones:
            zone=str(zone)
            zone_canonical = Str.finish(zone, '.')
            zone_data = dict(Data.first(zones_data, lambda data: data['name'] == zone_canonical, default={}))
            zone_serial = Data.get(zone_data, 'serial', 0)
            zone_serial = max([int(zone_serial), int(str(Helper.ts().strftime("%Y%m%d")) + '00')]) #type: ignore
            zone_id = Data.get(zone_data, 'id', '')
            zone_file = str(Data.first(zone_files, lambda file: str(Helper.basename(file)) in zone_file_names[zone], default='')) #type: ignore

            Data.set(lookup_kwargs, f'template_vars.{zone_var}', zone)
            Data.set(lookup_kwargs, f'template_vars.{zone_canonical_var}', zone_canonical)
            Data.set(lookup_kwargs, f'template_vars.{zone_serial_var}', zone_serial)
            Data.set(lookup_kwargs, f'template_vars.{zone_id_var}', zone_id)

            struct_zone = {}
            if Validate.filled(zone_file):
                struct_zone = dict(Helper.to_iterable(Helper.to_safe_json(lookup.run([zone_file], variables=self.vars(), **lookup_kwargs)))[0])

            meta_zone = struct_zone.pop('_meta', {})
            zone_module = Data.combine(Data.get(meta_zone, 'module', {}), module_defaults, {'zone_id': zone_id}, recursive = True)
            Data.forget(zone_module, 'zone_struct')
            Data.forget(zone_module, 'rrsets')
            if zone_module.get('state') == 'absent' and Validate.filled(zone_module['zone_id']):
                ret.append(zone_module.copy())
                continue

            struct_base = dict(Helper.to_iterable(Helper.to_safe_json(lookup.run([zone_template_path], variables=self.vars(), **lookup_kwargs)))[0])
            meta_base = struct_base.pop('_meta', {})
            struct = Data.combine(Data.get(meta_base, 'defaults.zone', {}), struct_base, recursive=True, list_merge='prepend_rp')
            add_zone = set(Helper.to_iterable(Data.get(meta_zone, 'add', [])) + Helper.to_iterable(Data.get(meta_base, 'add', [])))
            
            if Validate.filled(add_zone):
                for additional_key in add_zone:
                    additional = Data.get(meta_base, f'additionals.{additional_key}', {})
                    struct = Data.combine(struct, additional, recursive=True, list_merge='prepend_rp')

            struct = Data.combine(struct, Data.get(meta_zone, 'defaults.zone', {}), struct_zone, recursive=True, list_merge='prepend_rp')

            rrsets_zone = struct.pop('rrsets', [])
            struct['rrsets'] = []
            if process_records:
                for idx, rrset in enumerate(rrsets_zone):
                    rrsets_zone[idx]['name'] = self._normalize_zone_rrset_name(zone, rrset['name'])
                    
                    if rrset['type'] != 'SOA' and Validate.filled(records_only) and not Validate.str_is_regex(rrsets_zone[idx]['name'], records_only, prepare=True):
                        continue
                    
                    struct['rrsets'].append(Data.combine(Data.get(meta_base, 'defaults.rrset', {}), Data.get(meta_zone, 'defaults.rrset', {}), rrsets_zone[idx], recursive=True, list_merge='prepend_rp'))

                struct['rrsets'] = self._normalize_zone_rrsets(struct['rrsets'])


            if Validate.blank(zone_id):
                zone_module['state'] = 'present'
                if Validate.filled(struct['rrsets']):
                    if Validate.blank(Data.get(zone_module, 'timeout')):
                        zone_module['timeout'] = 10 * len(struct['rrsets'])
                    else:
                        del struct['rrsets']
                
                zone_module['zone_struct'] = struct.copy()
                ret.append(zone_module.copy())
            else:
                rrsets_zone = struct.pop('rrsets', [])
                if process_zones:
                    ret.append(Data.combine(zone_module, {'state': 'update', 'zone_struct': struct.copy()}))
                
                if process_records and Validate.filled(rrsets_zone):
                    if Validate.blank(Data.get(zone_module, 'timeout')):
                        zone_module['timeout'] = 10 * len(struct['rrsets'])
                    ret.append(Data.combine(zone_module, {'state': 'rrsets', 'rrsets': rrsets_zone.copy()}))

        return ret
    
    @staticmethod
    def _normalize_zone_rrset_name(zone: str, name: str):
        zone = str(zone).strip('.')
        zone_canonical = Str.finish(zone, '.')
        
        if name in [zone, zone_canonical]:
            return zone_canonical
        else:
            name = Str.chop_end(name.strip('.'), zone).strip('.')
            return Str.finish(name, f'.{zone_canonical}') if Validate.filled(name) else zone_canonical
    
    @staticmethod
    def _normalize_filter_records(zones: Sequence[str], filters: Sequence[str]):
        if Validate.blank(filters):
            return []
        
        zones = Helper.to_iterable(zones)
        filters = [str(item).strip('.') for item in Helper.to_iterable(filters)]
        ret = []
        
        for rec_filter in filters:
            rel_zone = Data.first(zones, lambda item: Validate.str_endswith(rec_filter, item), default='')
            if Validate.filled(rel_zone):
                ret.append(Pdns._normalize_zone_rrset_name(rel_zone, rec_filter))
            else:
                ret.extend([Pdns._normalize_zone_rrset_name(zone, rec_filter) for zone in zones])
        
        return ret
    
    @staticmethod
    def _resolve_zone_file_names(zones: list[str]) -> dict:
        ret = {}

        for zone in zones:
            zone = str(zone).strip('.')
            zone_canonical = Str.finish(zone, '.')
            ret[zone] = [''.join(item) for item in product([zone_canonical], ['j2', 'yml', 'yml.j2', 'yaml', 'yaml.j2', 'json', 'json.j2'])]

        return ret

    @staticmethod
    def _normalize_zone_rrsets(rrsets: list[dict]) -> list:
        exclusives = []
        ret = []

        for rrset in rrsets:
            exclusive = '|'.join([rrset['name'], rrset['type']])
            if exclusive in exclusives:
                continue
            
            if Data.get(rrset, '_meta.exclusive', False) == True:
                exclusives.append(exclusive)
            
            if rrset['type'] == 'TXT' and rrset['changetype'] != 'DELETE':
                for idx, record in enumerate(rrset.get('records', [])):
                    rrset['records'][idx]['content'] = Str.wrap(record['content'], '"', '"')
            
            Data.forget(rrset, '_meta')
            ret.append(rrset)

        return ret


    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        ret = {'op': {'required': True, 'type': 'string', 'allowed': [op]}}
        
        if op == 'actions':
            related = {
                'auth': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'data': {'required': True, 'type': 'list', 'schema': {'type': 'dict', 'allow_unknown': True}},
                    'zones': {'required': True, 'type': 'list', 'schema': {'type': 'string'}},
                    'paths': {'required': True, 'type': 'dict', 'schema': {
                        'template_zone_base': {'required': True, 'type': 'string', 'file_exists': True},
                        'template_zones': {'required': True, 'type': 'string', 'dir_exists': True},
                    }},
                    'filters': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                        'zone': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                        'record': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                    }},
                }},
                'vars': {
                    'required': False,
                    'type': 'dict',
                    'default': {},
                    'schema': {
                        'zone': {'required': False, 'type': 'string', 'default': 'zone_name'},
                        'zone_canonical': {'required': False, 'type': 'string', 'default': 'zone_canonical'},
                        'zone_serial': {'required': False, 'type': 'string', 'default': 'zone_serial'},
                        'zone_id': {'required': False, 'type': 'string', 'default': 'zone_id'},
                        'tags': {'required': False, 'type': 'string', 'default': 'pdns__tags'},
                        'skip_tags': {'required': False, 'type': 'string', 'default': 'pdns__skip_tags'},
                    }
                },
                # 'common_name': {'required': False, 'type': 'string', 'default': 'common'},
                # 'common': {
                #     'required': False,
                #     'type': 'list',
                #     'schema': {
                #         'type': 'dict',
                #         'schema': {
                #             'h': {
                #                 'required': True,
                #                 'anyof': [
                #                     {'type': 'string', 'allowed': inventory},
                #                     {'type': 'list', 'schema': {'type': 'string', 'allowed': inventory}},
                #                 ]
                #             },
                #             'p': {
                #                 'type': 'list',
                #                 'schema': {
                #                     'anyof': [
                #                         {'type': 'string'},
                #                         {'type': 'dict'},
                #                     ]
                #                 }
                #             },
                #         }
                #     }
                # },
                # 'vars': {
                #     'required': False,
                #     'type': 'dict',
                #     'default': {},
                #     'schema': {
                #         'filter': {'required': False, 'type': 'string', 'default': 'fs__filter'},
                #         'exempt': {'required': False, 'type': 'string', 'default': 'fs__exempt'},
                #         'defaults': {'required': False, 'type': 'string', 'default': 'fs__defaults'},
                #         'file': {'required': False, 'type': 'string', 'default': 'fs__file'},
                #         'copy': {'required': False, 'type': 'string', 'default': 'fs__copy'},
                #         'template': {'required': False, 'type': 'string', 'default': 'fs__template'},
                #         'mount': {'required': False, 'type': 'string', 'default': 'fs__mount'},
                #         'capabilities': {'required': False, 'type': 'string', 'default': 'fs__capabilities'},
                #         'tags': {'required': False, 'type': 'string', 'default': 'fs__tags'},
                #         'skip_tags': {'required': False, 'type': 'string', 'default': 'fs__skip_tags'},
                #         'run_handlers': {'required': False, 'type': 'string', 'default': 'fs__run_handlers'},
                #     }
                # },
            }
        elif op in ['post_test']:
            related = {
                'entry': {'required': True, 'type': 'dict', 'allow_unknown': True},
                'deploy': {
                    'required': True,
                    'type': 'dict',
                    'allow_unknown': True,
                    'schema': {
                        'changed': {'required': True, 'type': 'boolean'},
                        'failed': {'required': True, 'type': 'boolean'},
                        'skipped': {'required': False, 'type': 'boolean', 'default': False},
                    }
                },
                'test': {
                    'required': True,
                    'type': 'dict',
                    'allow_unknown': True,
                    'anyof': [
                        {
                            'schema': {
                                'changed': {'required': True, 'type': 'boolean'},
                                'failed': {'required': True, 'type': 'boolean'},
                                'skipped': {'required': False, 'type': 'boolean', 'default': False, 'allowed': [False]},
                                'rc': {'required': True, 'type': 'integer'},
                            }
                        },
                        {
                            'schema': {
                                'changed': {'required': False, 'type': 'boolean'},
                                'failed': {'required': False, 'type': 'boolean'},
                                'skipped': {'required': True, 'type': 'boolean', 'allowed': [True]},
                                'rc': {'required': False, 'type': 'integer'},
                            }
                        },
                    ]
                },
                'vars': {
                    'required': False,
                    'type': 'dict',
                    'default': {},
                    'schema': {
                        'exec_post_test': {'required': False, 'type': 'string', 'default': 'fs__exec_post_test'},
                    }
                },
            }
        elif op in ['handlers']:
            related = {
                'vars': {
                    'required': False,
                    'type': 'dict',
                    'default': {},
                    'schema': {
                        'exec_file': {'required': False, 'type': 'string', 'default': 'fs__exec_file'},
                        'exec_copy': {'required': False, 'type': 'string', 'default': 'fs__exec_copy'},
                        'exec_template': {'required': False, 'type': 'string', 'default': 'fs__exec_template'},
                        'exec_mount': {'required': False, 'type': 'string', 'default': 'fs__exec_mount'},
                        'exec_capabilities': {'required': False, 'type': 'string', 'default': 'fs__exec_capabilities'},
                        'exec_post_test': {'required': False, 'type': 'string', 'default': 'fs__exec_post_test'},
                    }
                },
            }
        else:
            raise AnsibleActionFail(f'Unknown operation: {op}')
        
        return Data.combine(related, ret, recursive = True)
    
    def has_run_tag(self, *terms: str, **kwargs)->bool:
        return Validate.contains(self.meta('_.run_tags', []), *terms, **kwargs)