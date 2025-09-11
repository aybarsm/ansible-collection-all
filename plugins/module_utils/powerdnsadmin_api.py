from __future__ import absolute_import, division, print_function
__metaclass__ = type

import json
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

def powerdnsadmin_api(module, path, method='GET', data=None, params=None, use_basic_auth=False, files=None):
    if not HAS_REQUESTS:
        module.fail_json(msg='requests library is required for this module')

    api_url = module.params.get('api_url', 'http://localhost:80/api/v1')
    api_verify_ssl = module.params.get('api_verify_ssl', True)
    url = api_url.rstrip('/') + path

    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }

    auth = None
    if use_basic_auth:
        if not module.params.get('username') or not module.params.get('password'):
            module.fail_json(msg='username and password are required for basic authentication')
        auth = (module.params['username'], module.params['password'])
    else:
        api_key = module.params.get('api_key')
        if not api_key:
            module.fail_json(msg='api_key is required for API key authentication')
        headers['X-API-Key'] = api_key
    
    request_kwargs = {
        'headers': headers,
        'auth': auth,
        'verify': api_verify_ssl,
    }

    if method.upper() == 'GET':
        request_kwargs['params'] = params
    elif method.upper() in ['PUT', 'PATCH']:
        request_kwargs['json'] = data
    elif method.upper() == 'POST':
        if files:
            request_kwargs['data'] = data
            request_kwargs['files'] = files
        else:
            request_kwargs['json'] = data

    try:
        if method.upper() == 'GET':
            response = requests.get(url, **request_kwargs)
        elif method.upper() == 'POST':
            response = requests.post(url, **request_kwargs)
        elif method.upper() == 'PUT':
            response = requests.put(url, **request_kwargs)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, **request_kwargs)
        elif method.upper() == 'PATCH':
            response = requests.patch(url, **request_kwargs)
        else:
            module.fail_json(msg='Unsupported HTTP method: {}'.format(method))

        response.raise_for_status()

        if response.content:
            return response.json()
        return None

    except requests.exceptions.HTTPError as err:
        module.fail_json(msg='API request failed: {}'.format(err), status_code=response.status_code, response=response.text)
    except requests.exceptions.RequestException as err:
        module.fail_json(msg='API connection failed: {}'.format(err))