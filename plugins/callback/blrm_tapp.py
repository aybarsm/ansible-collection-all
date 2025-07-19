from __future__ import annotations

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

DOCUMENTATION = r"""
author: Murat Aybars (BLRM LTD)
name: blrm_tapp
type: notification
requirements:
  - whitelist in configuration
short_description: Sends play events to the BLRM TAPP master
description:
  - This is an ansible callback plugin that sends status updates to the BLRM TAPP master during playbook execution.
"""

import os, json, uuid

from ansible import context
from ansible.module_utils.urls import open_url
from ansible.plugins.callback import CallbackBase
from ansible_collections.aybarsm.helper.plugins.module_utils import Tapp

class CallbackModule(CallbackBase):
    """This is an ansible callback plugin that sends status updates 
    to the BLRM TAPP master during playbook execution.
    """
    CALLBACK_VERSION = 2.0
    CALLBACK_TYPE = 'notification'
    CALLBACK_NAME = 'aybarsm.helper.blrm_tapp'
    CALLBACK_NEEDS_ENABLED = True

    def __init__(self, display=None):
        super(CallbackModule, self).__init__(display=display)
        
        self.playbook_name = None
        self.guid = uuid.uuid4().hex[:6]

        # self.tapp = Tapp()

        # if not HAS_PRETTYTABLE:
        #     self.disabled = True
        #     self._display.warning('The `prettytable` python module is not '
        #                           'installed. Disabling the Slack callback '
        #                           'plugin.')

        # self.playbook_name = None

        # # This is a 6 character identifier provided with each message
        # # This makes it easier to correlate messages when there are more
        # # than 1 simultaneous playbooks running
        
    
    def v2_runner_on_ok(self, result):
        # variables = self._variable_manager.get_vars()
        print(result._result)
        # print('kwargs', kwargs)
        # if not 'tapp_callback' in result._host._vars:
        #     result._host._vars['tapp_callback'] = {}
        
        # result._host._vars['tapp_callback'][self.guid] = 'done'
    # def set_options(self, task_keys=None, var_options=None, direct=None):

    #     super(CallbackModule, self).set_options(task_keys=task_keys, var_options=var_options, direct=direct)

    #     self.webhook_url = self.get_option('webhook_url')
    #     self.channel = self.get_option('channel')
    #     self.username = self.get_option('username')
    #     self.show_invocation = (self._display.verbosity > 1)
    #     self.validate_certs = self.get_option('validate_certs')
    #     self.http_agent = self.get_option('http_agent')
    #     if self.webhook_url is None:
    #         self.disabled = True
    #         self._display.warning('Slack Webhook URL was not provided. The '
    #                               'Slack Webhook URL can be provided using '
    #                               'the `SLACK_WEBHOOK_URL` environment '
    #                               'variable.')



    # def send_msg(self, attachments):
    #     headers = {
    #         'Content-type': 'application/json',
    #     }

    #     payload = {
    #         'channel': self.channel,
    #         'username': self.username,
    #         'attachments': attachments,
    #         'parse': 'none',
    #         'icon_url': ('https://cdn2.hubspot.net/hub/330046/'
    #                      'file-449187601-png/ansible_badge.png'),
    #     }

    #     data = json.dumps(payload)
    #     self._display.debug(data)
    #     self._display.debug(self.webhook_url)
    #     try:
    #         response = open_url(
    #             self.webhook_url,
    #             data=data,
    #             validate_certs=self.validate_certs,
    #             headers=headers,
    #             http_agent=self.http_agent,
    #         )
    #         return response.read()
    #     except Exception as e:
    #         self._display.warning(f'Could not submit message to Slack: {e}')

    # def v2_playbook_on_start(self, playbook):
    #     self.playbook_name = os.path.basename(playbook._file_name)

    #     title = [
    #         f'*Playbook initiated* (_{self.guid}_)'
    #     ]

    #     invocation_items = []
    #     if context.CLIARGS and self.show_invocation:
    #         tags = context.CLIARGS['tags']
    #         skip_tags = context.CLIARGS['skip_tags']
    #         extra_vars = context.CLIARGS['extra_vars']
    #         subset = context.CLIARGS['subset']
    #         inventory = [os.path.abspath(i) for i in context.CLIARGS['inventory']]

    #         invocation_items.append(f"Inventory:  {', '.join(inventory)}")
    #         if tags and tags != ['all']:
    #             invocation_items.append(f"Tags:       {', '.join(tags)}")
    #         if skip_tags:
    #             invocation_items.append(f"Skip Tags:  {', '.join(skip_tags)}")
    #         if subset:
    #             invocation_items.append(f'Limit:      {subset}')
    #         if extra_vars:
    #             invocation_items.append(f"Extra Vars: {' '.join(extra_vars)}")

    #         title.append(f"by *{context.CLIARGS['remote_user']}*")

    #     title.append(f'\n\n*{self.playbook_name}*')
    #     msg_items = [' '.join(title)]
    #     if invocation_items:
    #         _inv_item = '\n'.join(invocation_items)
    #         msg_items.append(f'```\n{_inv_item}\n```')

    #     msg = '\n'.join(msg_items)

    #     attachments = [{
    #         'fallback': msg,
    #         'fields': [
    #             {
    #                 'value': msg
    #             }
    #         ],
    #         'color': 'warning',
    #         'mrkdwn_in': ['text', 'fallback', 'fields'],
    #     }]

    #     self.send_msg(attachments=attachments)

    # def v2_playbook_on_play_start(self, play):
    #     """Display Play start messages"""

    #     name = play.name or f'Play name not specified ({play._uuid})'
    #     msg = f'*Starting play* (_{self.guid}_)\n\n*{name}*'
    #     attachments = [
    #         {
    #             'fallback': msg,
    #             'text': msg,
    #             'color': 'warning',
    #             'mrkdwn_in': ['text', 'fallback', 'fields'],
    #         }
    #     ]
    #     self.send_msg(attachments=attachments)

    # def v2_playbook_on_stats(self, stats):
    #     """Display info about playbook statistics"""

    #     hosts = sorted(stats.processed.keys())

    #     t = prettytable.PrettyTable(['Host', 'Ok', 'Changed', 'Unreachable',
    #                                  'Failures', 'Rescued', 'Ignored'])

    #     failures = False
    #     unreachable = False

    #     for h in hosts:
    #         s = stats.summarize(h)

    #         if s['failures'] > 0:
    #             failures = True
    #         if s['unreachable'] > 0:
    #             unreachable = True

    #         t.add_row([h] + [s[k] for k in ['ok', 'changed', 'unreachable',
    #                                         'failures', 'rescued', 'ignored']])

    #     attachments = []
    #     msg_items = [
    #         f'*Playbook Complete* (_{self.guid}_)'
    #     ]
    #     if failures or unreachable:
    #         color = 'danger'
    #         msg_items.append('\n*Failed!*')
    #     else:
    #         color = 'good'
    #         msg_items.append('\n*Success!*')

    #     msg_items.append(f'```\n{t}\n```')

    #     msg = '\n'.join(msg_items)

    #     attachments.append({
    #         'fallback': msg,
    #         'fields': [
    #             {
    #                 'value': msg
    #             }
    #         ],
    #         'color': color,
    #         'mrkdwn_in': ['text', 'fallback', 'fields']
    #     })

    #     self.send_msg(attachments=attachments)