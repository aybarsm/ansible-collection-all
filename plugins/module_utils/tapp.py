import os, requests, urllib.parse, uuid, json

def isMapping(data):
    return not isinstance(data, (int, float, str, list, tuple, set))

def isString(data):
    return isinstance(data, str)

def isList(data):
    return isinstance(data, list)

def isTuple(data):
    return isinstance(data, tuple)

def isIterable(data):
    return isList(data) or isTuple(data)

def isDict(data):
    return isinstance(data, dict)

def isHostVars(data):
    return type(data).__name__ == 'HostVars'

def isHostVarsVars(data):
    return type(data).__name__ == 'HostVarsVars'

def isOmitted(data):
    return isString(data) and data.startswith('__omit_place_holder__')

def blank(data):
    if isString(data) and data.strip() == '':
        return True
    elif isIterable(data) and len(data) == 0:
        return True
    elif isDict(data) and len(data.keys()) == 0:
        return True
    elif data is None:
        return True
    elif isOmitted(data):
        return True
    
    return False

class Tapp:
    def __init__(self, ntrn_credentials = {}):
        self.master = ntrn_credentials.get('master', '')
        self.id = ntrn_credentials.get('id', '')
        self.token = ntrn_credentials.get('token', '')

        if blank(self.master):
            raise ValueError("Tapp: NTRN master URL is blank.")
            
        self.headers = {
            'Accept': 'application/json',
            'X-TAPP-UUID': str(uuid.uuid4())
        }
        
        if not blank(self.token):
            self.headers['Authorization'] = f'Bearer {self.token}'
        
        if not blank(self.id):
            self.headers['X-NTRN-ID'] = self.id
        
    def _sendRequest(self, action, segment, query = None, payload = {}, b64 = False):
        if blank(segment):
            raise ValueError("Tapp: Segment is blank.")

        headers = self.headers.copy()
        url = f'{self.master}/{segment}'

        if not blank(query):
            if isinstance(query, str):
                query = query.lstrip('?')
                url = f'{url}?{urllib.parse.quote_plus(query)}'
            elif isinstance(query, dict):
                url = f'{url}?{urllib.parse.urlencode(query)}'
            elif isinstance(query, list) or isinstance(query, tuple):
                query = '&'.join(list(query))
                url = f'{url}?{urllib.parse.quote_plus(query)}'
            else:
                raise ValueError('Tapp: Invalid query variable type.')

        if action == 'report':
            headers['Content-Type'] = 'application/json'

            if not blank(payload):
                payload = json.dumps(payload).encode("utf-8")
        
        if action == 'ask':
            response = requests.get(url, headers=headers)
        else:
            response = requests.post(url, data=payload, headers=headers)

        response.raise_for_status()

        return response.json()
    
    def ask(self, segment, query = None, default = {}):
        return json.dumps(self._sendRequest('ask', segment, query).get('data', default))
    
    def report(self, segment, payload = {}, query = None, default = {}):
        return json.dumps(self._sendRequest('report', segment, query, payload).get('data', default))
    
    @staticmethod
    def tryCredentials(variables = {}):
        return {
            'master': variables.get('ntrn_master', os.environ.get('NTRN_MASTER')),
            'id': variables.get('ntrn_id', os.environ.get('NTRN_ID')),
            'token': variables.get('ntrn_token', os.environ.get('NTRN_TOKEN')),
        }