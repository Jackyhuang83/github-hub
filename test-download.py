#!/usr/bin/env python3
"""Synthetic signed fixtures for the download-only interface; HTTP is mocked."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import pexpect

SCRIPT = Path(__file__).with_name('bootstrap.sh')
MOCK = r'''#!/usr/bin/env python3
import os, sys
from pathlib import Path
base = Path(__file__).parent
args = sys.argv[1:]
fixture = 'github_' + 'pat_' + 'SyntheticFixtureNotARealCredential'
assert sys.stdin.read() == 'Authorization: Bearer ' + fixture + '\n'
assert fixture not in ' '.join(args) + str(os.environ)
assert args[0] == '-q' and '--location' not in args and '-L' not in args
assert args[args.index('--noproxy')+1] == '*'
assert args[-1].startswith('https://api.github.com/repos/example/pilot/contents/')
assert args[-1].endswith('?ref=' + 'a'*40)
name = args[-1].split('/contents/')[1].split('?')[0]
case = base.name
if case in ('denied', 'redirect', 'interrupted'):
    if case == 'interrupted': sys.exit(18)
    print({'denied':'404', 'redirect':'302'}[case], end=''); sys.exit(0)
Path(args[args.index('--output')+1]).write_bytes((base/name).read_bytes())
print('200', end='')
'''


def main():
    cases = ('valid','denied','redirect','interrupted','tampered','bad_signature',
             'wrong_version','bad_syntax','verify_only','execute')
    with tempfile.TemporaryDirectory(prefix='hub-download-test-') as tmp:
        root = Path(tmp)
        key, pub = root/'fixture-key.pem', root/'fixture-pub.pem'
        subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out',str(key)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(['openssl','pkey','-in',str(key),'-pubout','-out',str(pub)], check=True, stdout=subprocess.DEVNULL)
        fake = 'github_' + 'pat_' + 'SyntheticFixtureNotARealCredential'
        for case in cases:
            base = root/case; base.mkdir()
            (base/'curl').write_text(MOCK); (base/'curl').chmod(0o700)
            payload = b'#!/bin/bash\n[[ -z ${HUB_PAT+x}${GH_TOKEN+x}${GITHUB_TOKEN+x} ]] || exit 77\nprintf "SYNTHETIC_EXECUTED\\n"\n'
            if case == 'bad_syntax': payload = b'if then\n'
            (base/'install.sh').write_bytes(payload)
            m = {'schema':1,'project':'example/pilot','version':'v9.9.9' if case == 'wrong_version' else 'v1.2.3','asset':'install.sh','sha256':hashlib.sha256(payload).hexdigest()}
            (base/'manifest.json').write_text(json.dumps(m))
            subprocess.run(['openssl','dgst','-sha256','-sign',str(key),'-out',str(base/'manifest.sig'),str(base/'manifest.json')],check=True)
            if case == 'tampered': (base/'install.sh').write_bytes(b'changed')
            if case == 'bad_signature': (base/'manifest.json').write_text('{}')
            env = os.environ.copy(); env.update(PATH=str(base)+':'+env['PATH'], GH_TOKEN='synthetic-inherited')
            output = base/'result'
            mode = '--' + case.replace('_','-') if case in ('verify_only','execute') else '--download'
            args = ['-c','out=$1; shift; bash "$@" >"$out"','fixture',str(output),str(SCRIPT),'example/pilot','a'*40,'v1.2.3',str(pub),'manifest.json','manifest.sig',mode]
            child = pexpect.spawn('bash',args,env=env,encoding='utf-8',timeout=15)
            child.expect_exact('Fine-grained read-only PAT (hidden): ')
            child.sendline(fake); child.expect(pexpect.EOF); log = child.before; child.close()
            data = output.read_bytes()
            good = case in ('valid','verify_only','execute')
            assert (child.exitstatus == 0) == good, (case,child.exitstatus)
            if case == 'valid':
                assert data == payload and 'HUB_SIGNATURE_AND_DIGEST_PASS' in log
            elif case == 'verify_only':
                assert data == b'HUB_SIGNATURE_AND_DIGEST_PASS\nHUB_VERIFY_ONLY_PASS\n'
            elif case == 'execute':
                assert data == b'HUB_SIGNATURE_AND_DIGEST_PASS\nSYNTHETIC_EXECUTED\nHUB_PAYLOAD_EXIT_PASS\n'
            else:
                assert data == b'', case
            assert fake not in log and fake.encode() not in data and b'synthetic-inherited' not in data
            print(case + ': PASS')


if __name__ == '__main__':
    main()
