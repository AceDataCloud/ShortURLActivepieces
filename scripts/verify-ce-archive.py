"""Install the packed candidate in a disposable, unmodified Activepieces CE container."""
import hashlib
from copy import deepcopy
from http.client import HTTPException
import json
from pathlib import Path
import secrets
import sys
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:39128/api/v1"


def request(path, *, token=None, body=None, content_type="application/json", timeout=180):
    headers = {"Content-Type": content_type}
    if token:
        headers["Authorization"] = "Bearer " + token
    if isinstance(body, dict):
        body = json.dumps(body).encode()
    try:
        with urlopen(Request(BASE + path, data=body, headers=headers), timeout=timeout) as response:
            payload = response.read()
            return response.status, json.loads(payload) if payload else None
    except HTTPError as error:
        raise RuntimeError(f"CE returned HTTP {error.code} for {path.split('?')[0]}") from None


def wait_for_ce():
    for _ in range(90):
        try:
            if request("/flags", timeout=3)[0] == 200:
                return
        except (OSError, HTTPException, RuntimeError, ValueError):
            time.sleep(2)
    raise RuntimeError("Activepieces CE did not become ready")


def archive_request(pack, archive):
    boundary = "ActivepiecesArchive" + secrets.token_hex(16)
    prefix = ("--" + boundary + "\r\n").encode()
    fields = {
        "packageType": "ARCHIVE",
        "scope": "PLATFORM",
        "pieceName": pack["name"],
        "pieceVersion": pack["version"],
    }
    parts = [
        prefix + f'Content-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
        for key, value in fields.items()
    ]
    parts.append(prefix + f'Content-Disposition: form-data; name="pieceArchive"; filename="{archive.name}"\r\n'
                 'Content-Type: application/gzip\r\n\r\n'.encode() + archive.read_bytes() + b"\r\n")
    parts.append(("--" + boundary + "--\r\n").encode())
    return b"".join(parts), "multipart/form-data; boundary=" + boundary


def main():
    mode = sys.argv[3] if len(sys.argv) > 3 else 'ARCHIVE'
    assert mode in ('ARCHIVE', 'REGISTRY')
    pack = json.loads(Path(sys.argv[1]).read_text())[0]
    archive = Path(pack['filename'])
    config = json.loads(Path('scripts/ce-fixture-cases.json').read_text())
    example = json.loads(next(Path('examples').glob('*-quickstart.json')).read_text())
    flow = example['flows'][0]
    wait_for_ce()
    status, admin = request('/authentication/sign-up', body={
        'email': 'ace-native-fixture@example.com', 'password': secrets.token_urlsafe(24),
        'firstName': 'Ace', 'lastName': 'Fixture', 'trackEvents': False, 'newsLetter': False,
    })
    assert status in (200, 201) and admin['platformRole'] == 'ADMIN'
    token, project = admin['token'], admin['projectId']
    def api(path, body=None, **options):
        return request(path, token=token, body=body, **options)

    trigger_spec = flow['trigger']['settings']
    assert api('/pieces', {'packageType':'REGISTRY','scope':'PLATFORM','pieceName':trigger_spec['pieceName'],'pieceVersion':trigger_spec['pieceVersion']})[0] == 201
    if mode == 'ARCHIVE':
        body, mimetype = archive_request(pack, archive)
        status, metadata = api('/pieces', body, content_type=mimetype)
    else:
        status, metadata = api('/pieces', {'packageType':'REGISTRY','scope':'PLATFORM','pieceName':pack['name'],'pieceVersion':pack['version']})
    assert status == 201 and (metadata['name'],metadata['version']) == (pack['name'], pack['version'])
    assert metadata['minimumSupportedRelease'] == '0.94.0' and 'utm_source=activepieces' in json.dumps(metadata['auth'])
    with urlopen(metadata['logoUrl'], timeout=20) as logo:
        assert logo.status == 200 and hashlib.sha256(logo.read()).hexdigest() == config['logoSha256']

    def upload(test):
        original = deepcopy(flow)
        settings = original['trigger']['nextAction']['settings']
        assert settings['input']['auth']=='' and settings['errorHandlingOptions']['retryOnFailure']['value'] is False
        settings['input'] = {'auth':'', **test['input']}
        status, created=api('/flows', {'projectId':project,'displayName':test['name']})
        assert status in (200,201)
        flow_path='/flows/'+created['id']+'?projectId='+project
        status, imported=api(flow_path, {'type':'IMPORT_FLOW','request':{key:original[key] for key in ('displayName','trigger','schemaVersion','notes')}})
        assert status==200
        step=imported['version']['trigger']['nextAction']
        assert settings['actionName'] in metadata['actions']
        assert step['settings']['pieceName']==pack['name'] and step['settings']['pieceVersion']==pack['version']
        assert step['settings']['input']['auth']=='' and step['settings']['errorHandlingOptions']['retryOnFailure']['value'] is False
        return flow_path,step

    external_id='ce-author-synthetic-connection'
    status, connection=api('/app-connections',{
      'externalId':external_id,'displayName':'Synthetic connection','projectId':project,
      'pieceName':pack['name'],'pieceVersion':pack['version'],'type':'SECRET_TEXT',
      'value':{'type':'SECRET_TEXT','secret_text':'ce-package-fixture-only'},
    })
    assert status==201 and connection['externalId']==external_id

    receipts=[]
    for test in config['cases']:
        flow_path,step=upload(test)
        step['settings']['input']['auth']="{{connections['"+external_id+"']}}"
        status, updated=api(flow_path,{'type':'UPDATE_ACTION','request':step})
        assert status==200
        status, run=api('/sample-data/test-step',{'projectId':project,'flowVersionId':updated['version']['id'],'stepName':step['name']})
        assert status in (200,201)
        deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            _, result=api(f"/flow-runs/{run['id']}?projectId={project}",timeout=10)
            if result['status'] in {'RUNNING','QUEUED'}:
                time.sleep(.5)
                continue
            observed=result.get('steps',{}).get(step['name'],{})
            if test['expected'] is not None:
                assert result['status']=='SUCCEEDED', (test['name'],result.get('failedStep'),result.get('internalError'),observed.get('errorMessage'))
                assert observed.get('output')==test['expected'], (test['name'],observed.get('output'))
            else:
                assert result['status']!='SUCCEEDED',test['name']
                details={key:result.get(key) for key in ('failedStep','internalError')}
                details.update(step=observed)
                assert test['error'].lower() in json.dumps(details).lower(), (test['name'],details)
            receipts.append({'case':test['name'],'flow_status':result['status'],'output':observed.get('output') if test['expected'] is not None else None})
            break
        else:
            raise AssertionError('CE did not finish '+test['name'])
    log=Path(sys.argv[2]).parent/'fixture-requests.jsonl'
    lines=[json.loads(line) for line in log.read_text().splitlines()]
    assert lines==[{'method':'POST','path':config['route'],'case':t['name'],'status':t['response']['status']} for t in config['cases'] if t['request'] is not None],lines
    result={'host':'activepieces/activepieces:0.94.0','package':pack['name'],'version':pack['version'],'source':mode,
      'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'install_http':201,'import_http':200,'actions':list(metadata['actions']),
      'logo_sha256':config['logoSha256'],'connections_empty_before_tests':True,'retries_disabled':True,'cases':receipts,
      'fixture_requests':lines,'production_api_requests':0,'paid_calls':0}
    encoded=json.dumps(result,ensure_ascii=False,indent=2)+'\n'; Path(sys.argv[2]).write_text(encoded);print(encoded,end='')

if __name__ == '__main__':
    main()
