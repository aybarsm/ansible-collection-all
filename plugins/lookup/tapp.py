from __future__ import annotations
import os
from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible_collections.aybarsm.helper.plugins.common import validate, jinja, data as dot
from ansible_collections.aybarsm.helper.plugins.module_utils.tapp import Tapp

DOCUMENTATION = """
    name: tapp
    author: aybarsm
    version_added: "0.1"
    short_description: NTRN Tapp lookup module for ansible
    description:
      -  NTRN Tapp lookup module for ansible
    options:
        _terms:
            description: Selective data payload
            required: False
        action:
            description: action of tapp
            required: True
            type: string
            choices:
                - ask
                - report
        segment:
            description: segment of tapp.
            required: True
            type: string
        query:
            description: Query string to send.
            required: False
            type: string
        dev_mode:
            description: Is developer mode
            type: boolean
            default: false
"""

EXAMPLES = """
    - name: TAPP ansible ask
    ansible.builtin.debug: msg="{{ lookup('aybarsm.helper.tapp', action='ask' segment='inventory') }}"
    - name: TAPP ansible report
    ansible.builtin.debug: msg="{{ lookup('aybarsm.helper.tapp', action='report' segment='init') }}"
"""

RETURN = """
    _dict:
        description:
            - Dict
        type: dict
"""

class LookupModule(LookupBase):
    def run(self, terms, variables=None, **kwargs):
        action = kwargs.get('action')
        segment = kwargs.get('segment')
        query = kwargs.get('query', None)

        if validate.blank(variables):
            variables = getattr(self._templar, '_available_variables', {})

        tapp = Tapp(Tapp.tryCredentials(variables))

        if action == 'report':
            # selective = list(terms)
        
            for mainKey, mainValue in variables.items():
                variables[mainKey] = make_json_safe(mainValue)

            # varSelective = dot.get(variables, f'ntrn_tapp.{action.lower()}.{segment.lower()}')
            # if validate.isIterable(varSelective) and not validate.blank(varSelective):
            #     varSelective = filter(lambda item: not validate.blank(item), map(str.strip, varSelective))
            #     if not validate.blank(envSelective):
            #         selective.extend(varSelective)

            # envSelective = os.environ.get(f'NTRN_TAPP_{action.upper()}_{segment.upper()}')
            # if not validate.blank(envSelective):
            #     envSelective = filter(lambda item: not validate.blank(item), map(str.strip, envSelective.split(',')))
            #     if not validate.blank(envSelective):
            #         selective.extend(envSelective)

            # selective = list(set(selective))

            # payload = {}

            # if not validate.blank(selective):
            #     payload = dot.only_with(variables, *selective)
            # else:
            #     for mainKey, mainValue in variables.items():
            #         payload[mainKey] = make_json_safe(mainValue)
            
            return [tapp.report(segment, variables, query, {})]
        else:
            return [tapp.ask(segment, query, {})]

def make_json_safe(data):
    """
    Recursively convert Ansible variables (including HostVars and HostVarsVars) into JSON-serializable primitives.
    """

    def hostvars_to_dict(hostvars_obj):
        result = {}
        for host in hostvars_obj:
            try:
                raw_vars = hostvars_obj.raw_get(host)
                result[host] = make_json_safe(raw_vars)
            except Exception as e:
                result[host] = f"<error extracting hostvars for {host}: {e}>"
        return result

    def hostvarsvars_to_dict(hvv_obj):
        try:
            return make_json_safe(hvv_obj._vars)
        except Exception as e:
            return f"<error extracting HostVarsVars: {e}>"

    # Primitives and safe types
    if isinstance(data, (str, int, float, bool)) or data is None:
        return data

    # HostVars must come before generic Mapping
    elif data.__class__.__name__ == "HostVars":
        return hostvars_to_dict(data)

    elif data.__class__.__name__ == "HostVarsVars":
        return hostvarsvars_to_dict(data)

    # Mapping (strict dict only)
    elif isinstance(data, dict):
        return {str(k): make_json_safe(v) for k, v in data.items()}

    # Sequence
    elif isinstance(data, (list, tuple)):
        return [make_json_safe(item) for item in data]

    # Known weird Ansible types: fallback to str
    elif hasattr(data, '__str__'):
        try:
            return str(data)
        except Exception:
            return "<unserializable object>"

    # Fallback
    return f"<unsupported type: {type(data)}>"