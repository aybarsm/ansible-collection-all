import re, json
from datetime import timedelta
from ansible_collections.aybarsm.utils.plugins.module_utils.tools import Data, Helper, Validate, Str, Fluent
from typing import Mapping, Optional

class CryptoHelper:
    @staticmethod
    def x509_prepare_certs(certs: Mapping)-> dict:
        certs = dict(certs)

        for hash_ in certs.keys():
            not_before_key = CryptoHelper.get_not_date_key(certs[hash_], True)
            not_after_key = CryptoHelper.get_not_date_key(certs[hash_], False)
            certs[hash_][not_before_key] = Helper.ts_mod(certs[hash_][not_before_key], mod='asn1')
            certs[hash_][not_after_key] = Helper.ts_mod(certs[hash_][not_after_key], mod='asn1')
        
        return certs
    
    @staticmethod
    def _x509_resolve_hierarchy_priority(certs: Mapping, **kwargs)-> dict:
        certs = dict(certs)
        for priority, entry_name in enumerate(['root', 'intermediate_root', 'intermediate', 'cert']):
            entry = kwargs.get(entry_name, {})
            if Validate.blank(entry):
                continue

            for map_key in ['private_key', 'csr', 'cert', 'chain']:
                priority_key = f'_priority.{map_key}'
                priority_current = Data.get(entry, priority_key)
                if Validate.blank(priority_current) or priority_current > priority:
                    Data.set(certs, f'{entry['_hash']}.{priority_key}', priority)

        return certs
    
    @staticmethod
    def x509_resolve_hierarchy(certs: Mapping)-> dict:
        certs = dict(certs)

        for hash_ in certs.keys():
            cert = certs[hash_]

            common_name = Data.get(cert, '_csr.common_name')
            if Validate.blank(common_name):
                raise ValueError('CSR common name cannot be blank for a X509 cert.')
            
            root = CryptoHelper.get_x509_root(cert, certs)
            intermediate = CryptoHelper.get_x509_intermediate(cert, certs)
            intermediate_root = CryptoHelper.get_x509_root(intermediate, certs) if Validate.filled(intermediate) else {}

            certs = CryptoHelper._x509_resolve_hierarchy_base(
                certs,
                root=root, 
                intermediate=intermediate, 
                intermediate_root=intermediate_root,
                cert=cert
            )

            if not CryptoHelper.is_date_adjust(cert):
                certs[hash_] = Helper.copy(cert)
                continue

            if Validate.filled(root):
                cert = CryptoHelper._x509_adjust_hierarchical_dates(cert, root)
            elif Validate.filled(intermediate) and Validate.filled(intermediate_root):
                intermediate = CryptoHelper._x509_adjust_hierarchical_dates(intermediate, intermediate_root)
                certs[intermediate['_hash']] = Helper.copy(intermediate)
                cert = CryptoHelper._x509_adjust_hierarchical_dates(cert, intermediate)
            
            certs[hash_] = Helper.copy(cert)

        return Helper.copy(certs)

    @staticmethod
    def _x509_resolve_hierarchy_base(certs: Mapping, **kwargs)-> dict:
        certs = dict(certs)
        
        cert = kwargs.pop('cert', {})
        root = kwargs.pop('root', {})
        intermediate = kwargs.pop('intermediate', {})
        intermediate_root = kwargs.pop('intermediate_root', {})

        if Validate.filled(cert):
            hash_ = cert['_hash']
            ownca_rel = Helper.first_filled(intermediate, root)
            root_rel = Helper.first_filled(root, intermediate_root)

            Data.set(certs, f'{hash_}._hashes.root', Data.get(root, '_hash'))
            Data.set(certs, f'{hash_}._hashes.intermediate', Data.get(intermediate, '_hash'))
            Data.set(certs, f'{hash_}._hashes.intermediate_root', Data.get(intermediate_root, '_hash'))

            if Validate.filled(intermediate):
                Data.append(certs, f'{hash_}._chain.intermediate_certificates', CryptoHelper.get_cert_path(intermediate), unique=True)

            if Validate.filled(ownca_rel):
                Data.set(certs, f'{hash_}.ownca_path', CryptoHelper.get_cert_path(ownca_rel))
                Data.set(certs, f'{hash_}.ownca_privatekey_path', CryptoHelper.get_private_key_path(ownca_rel))
                if Validate.filled(Data.get(ownca_rel, '_private_key.passphrase')):
                    Data.set(certs, f'{hash_}.ownca_privatekey_passphrase', Data.get(ownca_rel, '_private_key.passphrase'))
                
            if Validate.filled(root_rel):
                Data.append(certs, f'{hash_}._chain.root_certificates', CryptoHelper.get_cert_path(root_rel), unique=True)
        
        certs = dict(certs)
        for priority, entry in enumerate([root, intermediate_root, intermediate, cert]):
            if Validate.blank(entry):
                continue

            for map_key in ['private_key', 'csr', 'cert', 'chain']:
                priority_key = f'_priority.{map_key}'
                priority_current = Data.get(entry, priority_key)
                if Validate.blank(priority_current) or priority_current > priority:
                    Data.set(certs, f'{entry['_hash']}.{priority_key}', priority)
        
        return Helper.copy(certs)
    
    @staticmethod
    def _x509_adjust_hierarchical_dates(cert: Mapping, parent: Mapping)-> Mapping:
        cert = dict(cert)
        if CryptoHelper.is_date_adjusted(cert):
            return cert

        not_before_key = CryptoHelper.get_not_date_key(cert, True)
        not_before = Data.get(cert, not_before_key)
        parent_not_before_key = CryptoHelper.get_not_date_key(parent, True)
        parent_not_before = Data.get(parent, parent_not_before_key)
        not_before_diff = (parent_not_before - not_before).total_seconds()

        if not_before_diff <= 0:
            Data.set(cert, f'_was.{not_before_key}', not_before)
            Data.set(cert, not_before_key, parent_not_before + timedelta(minutes=1))

        not_after_key = CryptoHelper.get_not_date_key(cert, False)
        not_after = Data.get(cert, not_after_key)
        parent_not_after_key = CryptoHelper.get_not_date_key(parent, False)
        parent_not_after = Data.get(parent, parent_not_after_key)
        not_after_diff = (not_after - parent_not_after).total_seconds()
        
        if not_after_diff >= 0:
            Data.set(cert, f'_was.{not_after_key}', not_after)
            Data.set(cert, not_after_key, parent_not_after - timedelta(minutes=1))
        
        Data.set(cert, '_is.date_adjusted', True)

        return Helper.copy(cert)
    
    @staticmethod
    def x509_resolve_cert(cert: Mapping, cfg: Fluent, files_found: list, role, ts = None)-> dict:
        cert = dict(cert)
        defaults = cfg.get('x509_defaults')
        ts = Helper.ts() if ts == None else ts

        if Validate.is_falsy(Data.get(cert, '_defaults_skip.private_key')):
            del defaults['_private_key']
        
        if Validate.is_falsy(Data.get(cert, '_defaults_skip.csr')):
            del defaults['_csr']

        cert = Data.combine(defaults, cert, recursive=True)
        common_name = Data.get(cert, '_csr.common_name')
        if Validate.blank(common_name):
            raise ValueError('CSR common name cannot be blank for a X509 cert.')
        
        file_ = Data.get(cert, '_file')

        if Validate.blank(file_):
            file_ = Data.get(cert, '_csr.common_name')
            file_ = re.sub(r'[^A-Za-z0-9._-]', '', str(file_).lower())

            if Validate.blank(file_):
                raise ValueError(f'Could not resolve x509 cert file name: {json.dumps(cert)}')
            
            extended_key_usage = Data.get(cert, '_csr.extended_key_usage', [])
            if Validate.contains(extended_key_usage, 'serverAuth', 'clientAuth', all=True):
                file_ = f'mixed.{file_}'
            elif 'serverAuth' in extended_key_usage:
                file_ = f'server.{file_}'
            elif 'clientAuth' in extended_key_usage:
                file_ = f'client.{file_}'
        
        file_ = str(file_).strip().strip('.').strip()
        provider = Data.get(cert, 'provider')
        provider_rev = 'ownca' if provider == 'selfsigned' else ('selfsigned' if provider == 'ownca' else None)
        data_path = cfg.get('x509_path_data')
        path_cert = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_cert')}')
        path_private_key = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_privatekey')}')
        cert_hash = Str.to_md5(f'{path_cert}|{path_private_key}')
        path_csr = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_csr')}')
        path_chain = Helper.join_paths(data_path, f'{file_}.{cfg.get('file_ext_chain')}')
        module_no_log = {
            'private_key': None,
            'cert': None,
            'csr': None,
            'chain': None,
        }

        is_date_adjust = Validate.is_truthy(Helper.first_filled(
            Data.get(cert, '_auto_adjust_dates'),
            cfg.get('x509_auto_adjust_dates')
        ))
        auto_renew_days = Helper.first_filled(
            Data.get(cert, '_auto_renew_days'),
            cfg.get('x509_auto_renew_days')
        )

        if auto_renew_days != None and (not Validate.is_int(auto_renew_days) or auto_renew_days < 1):
            raise ValueError(f'Auto renew days must be integer and higer than 1 for X509 [{common_name}] cert.')
        else:
            auto_renew_days = -1 if auto_renew_days == None else int(auto_renew_days)

        implement = {
            'path': path_cert,
            'privatekey_path': path_private_key,
            'csr_path': path_csr,
            '_file': file_,
            '_auto_renew_days': auto_renew_days,
            '_private_key': {
                'path': path_private_key,
            },
            '_csr': {
                'path': path_csr,
                'privatekey_path': path_private_key,
            },
            '_chain': {
                'dest': path_chain,
                'input_chain_path': path_cert,
            },
            '_hash': cert_hash,
            '_is': {
                'date_adjust': is_date_adjust,
                'date_adjusted': False,
                'renewal_required': False,
                'renewal': False,
            },
            '_exists': {
                'private_key': path_private_key in files_found,
                'csr': path_csr in files_found,
                'cert': path_cert in files_found,
                'chain': path_chain in files_found,
            },
            '_priority': {
                'private_key': None,
                'csr': None,
                'cert': None,
                'chain': None,
            },
            '_current': {},
        }

        cert = Data.combine(cert, implement, recursive=True)
        
        if Validate.filled(provider_rev):
            cert = Data.reject(
                cert,
                lambda value, key: str(key).startswith(f'{provider_rev}_')
            )
        
        not_before_key = CryptoHelper.get_not_date_key(cert, True)
        not_before_raw = Data.get(cert, not_before_key, '+0s')
        Data.set(cert, f'_was.originally.{not_before_key}', not_before_raw)
        not_before_relative = Helper.crypto_get_relative_time_option(
            input_string = Data.get(cert, not_before_key, '+0s'),
            input_name = not_before_key,
            with_timezone = True,
            now = Helper.copy(ts),
        )
        
        not_after_key = CryptoHelper.get_not_date_key(cert, False)
        not_after_raw = Data.get(cert, not_after_key)
        Data.set(cert, f'_was.originally.{not_after_key}', not_after_raw)
        not_after_relative = Helper.crypto_get_relative_time_option(
            input_string = Data.get(cert, not_after_key),
            input_name = not_after_key,
            with_timezone = True,
            now = Helper.copy(ts),
        )

        if CryptoHelper.cert_exists(cert):
            cert_info = CryptoHelper.get_x509_cert_info(cert, role)
            cert_current = {
                'not_before_relative': not_before_relative,
                'not_after_relative': not_after_relative,
            }
            for asn_key in ['not_after', 'not_before']:
                asn_value = Data.get(cert_info, asn_key)
                Data.set(cert_current, f'raw.{asn_key}', asn_value)
                Data.set(
                    cert_current, 
                    asn_key, 
                    Helper.crypto_get_relative_time_option(
                        input_string = asn_value,
                        input_name = asn_key,
                        with_timezone = True,
                    )
                )

            if CryptoHelper.is_auto_renew(cert):
                cert_current['renew_before'] = cert_current['not_after'] - timedelta(days=auto_renew_days)
                Data.set(cert, '_is.renewal_required', ts >= cert_current['renew_before']) #type: ignore
                renew_min = Helper.crypto_get_relative_time_option(
                    input_string = not_after_raw,
                    input_name = not_after_key,
                    with_timezone = True,
                    now = cert_current['not_after'],
                )
                renew_auto_renew = cert_current['not_after'] + timedelta(days=auto_renew_days)
                
                if renew_min <= renew_auto_renew:
                    renew_min = renew_min + timedelta(days=auto_renew_days)
                
                cert_current['renew_min'] = Helper.copy(renew_min)
            
            Data.set(cert, '_current', Helper.copy(cert_current))
            
            if CryptoHelper.renewal_required(cert):
                Data.set(cert, not_before_key, Helper.copy(cert_current['not_after']))
                Data.set(cert, not_after_key, Helper.copy(cert_current['renew_min']))
                Data.set(cert, '_is.renewal', True)
                Data.set(cert, 'ignore_timestamps', False)

        if Validate.is_string(Data.get(cert, not_before_key)):
            Data.set(cert, not_before_key, Helper.copy(not_before_relative))
        
        if Validate.is_string(Data.get(cert, not_after_key)):
            Data.set(cert, not_after_key, Helper.copy(not_after_relative))
        
        if Validate.filled(Data.get(cert, '_private_key.passphrase')):
            Data.set(cert, 'privatekey_passphrase', Data.get(cert, '_private_key.passphrase'))
            Data.set(cert, '_csr.privatekey_passphrase', Data.get(cert, '_private_key.passphrase'))

        return Helper.copy(cert)
    
    @staticmethod
    def _get_x509_parent(parent_common_name: Optional[str], certs: Mapping, provider: Optional[str] = None)-> dict:
        if Validate.blank(parent_common_name):
            return {}
        
        return Data.first(
            list(certs.values()),
            lambda entry: CryptoHelper.get_common_name(entry) == parent_common_name and 
                (provider == None or CryptoHelper.get_provider(entry) == provider),
            default={},
        )

    @staticmethod
    def get_x509_cert_info(cert: Mapping, role):
        return role._exec_module(
            module_name = 'community.crypto.x509_certificate_info',
            module_args = {
                'path': CryptoHelper.get_cert_path(cert),
            }
        )
    
    @staticmethod
    def get_x509_root(cert: Mapping, certs: Mapping)-> dict:
        return CryptoHelper._get_x509_parent(CryptoHelper.get_root(cert), certs)
    
    @staticmethod
    def get_x509_intermediate(cert: Mapping, certs: Mapping)-> dict:
        return CryptoHelper._get_x509_parent(CryptoHelper.get_intermediate(cert), certs)

    @staticmethod
    def get_provider(cert: Mapping)-> Optional[str]:
        return Data.get(cert, 'provider')
    
    @staticmethod
    def get_hash(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_hash')
    
    @staticmethod
    def get_root(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_root')
    
    @staticmethod
    def get_resolved_root(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_hashes.root')
    
    @staticmethod
    def get_intermediate(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_intermediate')
    
    @staticmethod
    def get_resolved_intermediate(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_hashes.intermediate')
    
    @staticmethod
    def get_intermediate_root(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_intermediate_root')
    
    @staticmethod
    def get_resolved_intermediate_root(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_hashes.intermediate_root')

    @staticmethod
    def get_parent(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_parent')
    
    @staticmethod
    def get_common_name(cert: Mapping)-> Optional[str]:
        return Data.get(cert, '_csr.common_name')
    
    @staticmethod
    def has_parent(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_parent(cert))
    
    @staticmethod
    def has_provider(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_provider(cert))
    
    @staticmethod
    def private_key_exists(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.private_key'))
    
    @staticmethod
    def csr_exists(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.csr'))
    
    @staticmethod
    def cert_exists(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.cert'))

    @staticmethod
    def chain_exists(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_exists.chain'))
    
    @staticmethod
    def is_self_signed(cert: Mapping)-> bool:
        return CryptoHelper.get_provider(cert) == 'selfsigned'
    
    @staticmethod
    def is_own_ca(cert: Mapping)-> bool:
        return CryptoHelper.get_provider(cert) == 'ownca'
    
    @staticmethod
    def is_acme(cert: Mapping)-> bool:
        return CryptoHelper.get_provider(cert) == 'acme'
    
    @staticmethod
    def chain_required(cert: Mapping)-> bool:
        return Validate.filled(Data.get(cert, '_chain.root_certificates', []))

    @staticmethod
    def is_date_adjust(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.date_adjust'))
    
    @staticmethod
    def is_date_adjusted(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.date_adjusted'))
    
    @staticmethod
    def renewal_required(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.renewal_required'))

    @staticmethod
    def is_renewal(cert: Mapping)-> bool:
        return Validate.is_truthy(Data.get(cert, '_is.renewal'))
    
    @staticmethod
    def is_auto_renew(cert: Mapping)-> bool:
        return Data.get(cert, '_auto_renew_days') > -1

    @staticmethod
    def get_private_key_path(cert: Mapping)-> str:
        return Data.get(cert, '_csr.privatekey_path')

    @staticmethod
    def get_csr_path(cert: Mapping)-> str:
        return Data.get(cert, '_csr.path')
    
    @staticmethod
    def get_cert_path(cert: Mapping)-> str:
        return Data.get(cert, 'path')
    
    @staticmethod
    def get_chain_path(cert: Mapping)-> str:
        return Data.get(cert, '_chain.dest')
    
    @staticmethod
    def has_root(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_root(cert))
    
    @staticmethod
    def has_resolved_root(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_resolved_root(cert))
    
    @staticmethod
    def has_intermediate(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_intermediate(cert))
    
    @staticmethod
    def has_resolved_intermediate(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_resolved_intermediate(cert))
    
    @staticmethod
    def has_intermediate_root(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_intermediate_root(cert))
    
    @staticmethod
    def has_resolved_intermediate_root(cert: Mapping)-> bool:
        return Validate.filled(CryptoHelper.get_resolved_intermediate_root(cert))
    
    @staticmethod
    def get_not_date_key(cert: Mapping, is_before: bool = True)-> str:
        return f'{CryptoHelper.get_provider(cert)}_not_' + ('before' if is_before else 'after')
    
    @staticmethod
    def get_not_date(cert: Mapping, is_before: bool = True):
        return Data.get(cert, CryptoHelper.get_not_date_key(cert, is_before))
        