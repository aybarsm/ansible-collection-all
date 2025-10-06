from typing import Optional, Mapping, Sequence
from ansible.plugins.action import ActionBase
from ansible.errors import AnsibleActionFail
from ansible_collections.aybarsm.utils.plugins.module_utils.abstracts.plugin_action import PluginAction
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Validate, Data, Str, Helper, Validator
from ansible.plugins.loader import lookup_loader

class Pdns(PluginAction):
    def __init__(self, args: Mapping = {}, vars: Mapping = {}):
        super().__init__(args, vars)
    
    def actions(self, action: ActionBase):
        ansible_run_tags = list(self.vars('ansible_run_tags', []))
        if 'auth_zone' not in ansible_run_tags and 'auth_record' not in ansible_run_tags:
            return []

        return self._resolve_zones(action)
        
    def _resolve_zones(self, action: ActionBase):
        ansible_run_tags = list(self.vars('ansible_run_tags', []))
        zones_only = self.args('auth.filters.zone', [])
        zones = list(set([str(zone).strip('.') for zone in self.args('auth.zones', [])]))
        
        if Validate.filled(zones_only):
            zones = Data.iterate(zones, lambda zone: Validate.str_is_regex(zone, zones_only, prepare=True), mode='filter')
        
        if Validate.blank(zones):
            return []
        
        records_only = self.args('auth.filters.record', [])
    
        ret = []

        zone_var = self.args('vars.zone', 'zone')
        zone_canonical_var = self.args('vars.zone_canonical', 'zone_canonical')
        zone_template_path = Helper.realpath(self.args('auth.paths.template_zone_base', ''))
        zones_template_path = Helper.realpath(self.args('auth.paths.template_zones', ''))
        zone_files = Helper.fs_glob(zones_template_path, recursive=False, dirs=False)
        zone_defaults = self.args('auth.defaults.zone', {})
        rrset_defaults = self.args('auth.defaults.rrset', {})
        lookup = lookup_loader.get('ansible.builtin.template', loader=action._loader, templar=action._templar)
        lookup_kwargs = {'template_vars': {}}

        for zone in zones:
            zone=str(zone)
            zone_canonical = Str.finish(zone, '.')
            Data.set(lookup_kwargs, f'template_vars.{zone_var}', zone)
            Data.set(lookup_kwargs, f'template_vars.{zone_canonical_var}', zone_canonical)
            struct_base = dict(Helper.to_iterable(Helper.to_safe_json(lookup.run([zone_template_path], variables=self.vars(), **lookup_kwargs)))[0])
            meta_base = struct_base.pop('_meta', {})

            struct_zone = {}
            zone_file = str(Data.first(zone_files, lambda file: str(Helper.basename(file)).startswith(zone), default='')) #type: ignore
            if Validate.filled(zone_file):
                struct_zone = Helper.to_safe_json(lookup.run([zone_file], variables=self.vars(), **lookup_kwargs))
                struct_zone = dict(struct_zone[0] if Validate.is_sequence(struct_zone) else struct_zone)
            
            struct = Data.combine(zone_defaults.copy(), struct_base, recursive=True, list_merge='append_rp')
            meta_zone = struct_zone.pop('_meta', {})
            meta_zone = Data.combine(meta_base, meta_zone, recursive=True)
            add_zone = Helper.to_iterable(Data.get(meta_zone, 'add', []))
            
            if Validate.filled(add_zone):
                for additional_key in add_zone:
                    additional = Data.get(meta_base, f'additionals.{additional_key}', {})
                    struct = Data.combine(struct, additional, recursive=True, list_merge='append_rp')

            struct = Data.combine(struct, struct_zone, recursive=True, list_merge='prepend_rp')

            rrsets_zone = struct.pop('rrsets', [])
            if 'auth_record' not in ansible_run_tags:
                ret.append(struct)
                continue

            struct['rrsets'] = []
            for idx, rrset in enumerate(rrsets_zone):
                rrsets_zone[idx]['name'] = self.normalize_rrset_name(zone, rrset['name'])
                
                if Validate.filled(records_only) and not Validate.str_is_regex(rrsets_zone[idx]['name'], records_only, prepare=True):
                    continue
                
                struct['rrsets'].append(Data.combine(rrset_defaults.copy(), rrsets_zone[idx], recursive=True, list_merge='prepend_rp'))

            ret.append(struct)
            # meta = Data.get(resolved, 'meta', {})
            # Data.forget(resolved, '_meta')
            # 
            # ret.append([zone, zone_file])
            
        # ret = []
        
        # return {'filtered': filtered, 'zones': zones}
        return ret
    
    @staticmethod
    def normalize_rrset_name(zone: str, name: str):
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
                ret.append(Pdns.normalize_rrset_name(rel_zone, rec_filter))
            else:
                ret.extend([Pdns.normalize_rrset_name(zone, rec_filter) for zone in zones])
        
        return ret

    def _get_validation_schema_operation(self, args, vars):
        op = args.get('op', '')
        ret = {'op': {'required': True, 'type': 'string', 'allowed': [op]}}
        
        if op == 'actions':
            related = {
                'auth': {'required': True, 'type': 'dict', 'allow_unknown': True, 'schema': {
                    'zones': {'required': True, 'type': 'list', 'schema': {'type': 'string'}},
                    'paths': {'required': True, 'type': 'dict', 'schema': {
                        'template_zone_base': {'required': True, 'type': 'string', 'file_exists': True},
                        'template_zones': {'required': True, 'type': 'string', 'dir_exists': True},
                    }},
                    'filters': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                        'zone': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                        'record': {'required': False, 'type': 'list', 'default': [], 'schema': {'type': 'string'}},
                    }},
                    'defaults': {'required': False, 'type': 'dict', 'default': {}, 'schema': {
                        'zone': {'required': False, 'type': 'dict', 'default': {}, 'allow_unknown': True},
                        'rrset': {'required': False, 'type': 'dict', 'default': {}, 'allow_unknown': True},
                    }},
                }},
                'vars': {
                    'required': False,
                    'type': 'dict',
                    'default': {},
                    'schema': {
                        'zone': {'required': False, 'type': 'string', 'default': 'zone_name'},
                        'zone_canonical': {'required': False, 'type': 'string', 'default': 'zone_canonical'},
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