#!/usr/bin/env python3
"""Offline synthetic fixtures: real signatures/digests/PTY, mocked HTTP only."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import pexpect

SCRIPT = Path(__file__).with_name('bootstrap.sh')
MOCK = '''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
base = Path(__file__).parent
cfg = json.loads((base/'case.json').read_text())
args = sys.argv[1:]
header = sys.stdin.read()
assert header == 'Authorization: Bearer ' + cfg['fixture'] + '\\n'
assert cfg['fixture'] not in ' '.join(args) + str(os.environ)
assert args[0] == '-q' and '--location' not in args and '-L' not in args
assert args[args.index('--noproxy')+1] == '*'
assert args[args.index('--proto')+1] == '=https'
url = args[-1]
assert url.startswith('https://api.github.com/repos/example/pilot/contents/')
assert url.endswith('?ref=' + 'a'*40)
name = url.split('/contents/')[1].split('?')[0]
if cfg['case'] in ('denied','expired','redirect','interrupted'):
    if cfg['case'] == 'interrupted': sys.exit(18)
    print({'denied':'404','expired':'401','redirect':'302'}[cfg['case']], end='')
    sys.exit(0)
Path(args[args.index('--output')+1]).write_bytes((base/name).read_bytes())
print('200', end='')
'''


def main():
    cases = ('valid', 'verify_only', 'denied', 'expired', 'redirect', 'interrupted',
             'tampered', 'bad_signature', 'wrong_project', 'wrong_version',
             'traversal', 'bad_syntax', 'classic_token')
    with tempfile.TemporaryDirectory(prefix='hub-test-') as tmp:
        root = Path(tmp)
        key, pub = root/'fixture-key.pem', root/'fixture-pub.pem'
        subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out',str(key)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(['openssl','pkey','-in',str(key),'-pubout','-out',str(pub)], check=True, stdout=subprocess.DEVNULL)
        fake = 'github_' + 'pat_' + 'SyntheticFixtureNotARealCredential'
        for case in cases:
            base = root/case; base.mkdir()
            (base/'curl').write_text(MOCK); (base/'curl').chmod(0o700)
            (base/'case.json').write_text(json.dumps({'case':case,'fixture':fake}))
            payload = b'#!/bin/bash\n[[ -z ${HUB_PAT+x}${GH_TOKEN+x}${GITHUB_TOKEN+x} ]] || exit 77\nprintf "SYNTHETIC_EXECUTED\\n"\n'
            if case == 'bad_syntax': payload = b'if then\n'
            (base/'install.sh').write_bytes(payload)
            m = {'schema':1,'project':'example/pilot','version':'v1.2.3','asset':'install.sh','sha256':hashlib.sha256(payload).hexdigest()}
            if case == 'wrong_project': m['project'] = 'example/other'
            if case == 'wrong_version': m['version'] = 'v9.0.0'
            if case == 'traversal': m['asset'] = '../install.sh'
            (base/'manifest.json').write_text(json.dumps(m))
            subprocess.run(['openssl','dgst','-sha256','-sign',str(key),'-out',str(base/'manifest.sig'),str(base/'manifest.json')],check=True)
            if case == 'tampered': (base/'install.sh').write_bytes(b'changed')
            if case == 'bad_signature': (base/'manifest.json').write_text('{}')
            env = os.environ.copy(); env.update(PATH=str(base)+':'+env['PATH'], GH_TOKEN='synthetic-inherited')
            args = [str(SCRIPT),'example/pilot','a'*40,'v1.2.3',str(pub),'manifest.json','manifest.sig']
            if case != 'verify_only': args.append('--execute')
            child = pexpect.spawn('bash',args,env=env,encoding='utf-8',timeout=10)
            child.expect_exact('Fine-grained read-only PAT (hidden): ')
            child.sendline('classic-fixture' if case == 'classic_token' else fake)
            child.expect(pexpect.EOF); output = child.before; child.close()
            good = case in ('valid','verify_only')
            assert (child.exitstatus == 0) == good, (case,child.exitstatus,output)
            assert ('SYNTHETIC_EXECUTED' in output) == (case == 'valid'), (case,output)
            assert fake not in output and 'synthetic-inherited' not in output, case
            print(case + ': PASS')


if __name__ == '__main__':
    main()
