#!/usr/bin/env python3
"""Actual Bash/PTY/OpenSSL/SHA256 tests; HTTP responses are synthetic only."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import pexpect

SCRIPT = Path(__file__).with_name('bootstrap.sh')
MOCK = r'''#!/usr/bin/env python3
import os, sys
from pathlib import Path
base=Path(__file__).parent
args=sys.argv[1:]
fixture='github_'+'pat_'+'SyntheticFixtureNotARealCredential'
assert sys.stdin.read()=='Authorization: Bearer '+fixture+'\n'
assert fixture not in ' '.join(args)+str(os.environ)
assert args[0]=='-q' and '-L' not in args and '--location' not in args
assert args[args.index('--noproxy')+1]=='*'
assert args[args.index('--proto')+1]=='=https'
url=args[-1]
prefix='https://api.github.com/repos/example/pilot/'
assert url.startswith(prefix)
endpoint=url[len(prefix):]
with (base/'requests').open('a') as f: f.write(endpoint+'\n')
if endpoint=='releases/latest':
    if base.name=='release_denied': print('404',end=''); sys.exit(0)
    if base.name=='redirect': print('302',end=''); sys.exit(0)
    if base.name=='interrupt': sys.exit(18)
    assert 'Accept: application/vnd.github+json' in args
    filename='release.json'
elif endpoint=='commits/tags/v1.2.3':
    assert 'Accept: application/vnd.github+json' in args
    filename='commit.json'
else:
    assert endpoint.startswith('contents/') and endpoint.endswith('?ref='+'a'*40)
    assert 'Accept: application/vnd.github.raw+json' in args
    filename=endpoint.split('/')[1].split('?')[0]
    if base.name=='missing_manifest' and filename=='manifest.json': print('404',end=''); sys.exit(0)
Path(args[args.index('--output')+1]).write_bytes((base/filename).read_bytes())
print('200',end='')
'''


def main():
    cases=('latest','pinned','verify_only','execute','draft','prerelease','bad_tag','newline_tag',
           'leading_zero','bad_json','multiple_json','bad_commit','newline_commit','release_denied',
           'redirect','interrupt','missing_manifest','wrong_version','tampered','bad_signature','bad_syntax')
    with tempfile.TemporaryDirectory(prefix='hub-latest-test-') as tmp:
        root=Path(tmp); key=root/'fixture-key.pem'; pub=root/'fixture-pub.pem'
        subprocess.run(['openssl','genpkey','-algorithm','RSA','-pkeyopt','rsa_keygen_bits:2048','-out',str(key)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        subprocess.run(['openssl','pkey','-in',str(key),'-pubout','-out',str(pub)],check=True,stdout=subprocess.DEVNULL)
        fake='github_'+'pat_'+'SyntheticFixtureNotARealCredential'
        selected = tuple(sys.argv[1:]) or cases
        assert set(selected) <= set(cases)
        for case in selected:
            base=root/case; base.mkdir(); (base/'curl').write_text(MOCK); (base/'curl').chmod(0o700)
            release={'draft':case=='draft','prerelease':case=='prerelease','tag_name':{'bad_tag':'../evil','newline_tag':'v1.2.3\n/evil','leading_zero':'v01.2.3'}.get(case,'v1.2.3')}
            data=json.dumps(release)
            if case=='bad_json': data='{'
            if case=='multiple_json': data+='\n'+data
            (base/'release.json').write_text(data)
            (base/'commit.json').write_text(json.dumps({'sha':{'bad_commit':'main','newline_commit':'a'*40+'\n/evil'}.get(case,'a'*40)}))
            payload=b'#!/bin/bash\n[[ -z ${HUB_PAT+x}${GH_TOKEN+x}${GITHUB_TOKEN+x} ]] || exit 77\nprintf "SYNTHETIC_EXECUTED\\n"\n'
            if case=='bad_syntax': payload=b'if then\n'
            (base/'install.sh').write_bytes(payload)
            manifest={'schema':1,'project':'example/pilot','version':'v9.9.9' if case=='wrong_version' else 'v1.2.3','asset':'install.sh','sha256':hashlib.sha256(payload).hexdigest()}
            (base/'manifest.json').write_text(json.dumps(manifest))
            subprocess.run(['openssl','dgst','-sha256','-sign',str(key),'-out',str(base/'manifest.sig'),str(base/'manifest.json')],check=True)
            if case=='tampered': (base/'install.sh').write_bytes(b'changed')
            if case=='bad_signature': (base/'manifest.json').write_text('{}')
            env=os.environ.copy(); env.update(PATH=str(base)+':'+env['PATH'],GH_TOKEN='synthetic-inherited')
            ref,version=('a'*40,'v1.2.3') if case=='pinned' else ('latest','latest')
            mode={'verify_only':'--verify-only','execute':'--execute'}.get(case,'--download')
            output=base/'result'; args=['-c','out=$1; shift; bash "$@" >"$out"','fixture',str(output),str(SCRIPT),'example/pilot',ref,version,str(pub),'manifest.json','manifest.sig',mode]
            child=pexpect.spawn('bash',args,env=env,encoding='utf-8',timeout=15)
            child.expect_exact('Fine-grained read-only PAT (hidden): '); child.sendline(fake); child.expect(pexpect.EOF); log=child.before; child.close()
            result=output.read_bytes(); success=case in ('latest','pinned','verify_only','execute')
            assert (child.exitstatus==0)==success,(case,child.exitstatus,log)
            assert fake not in log and fake.encode() not in result and b'synthetic-inherited' not in result
            assert ('HUB_VERIFIED_VERSION=v1.2.3' in log)==(success and case!='pinned'),case
            if case in ('latest','pinned'): assert result==payload,case
            elif case=='verify_only': assert result==b'HUB_SIGNATURE_AND_DIGEST_PASS\nHUB_VERIFY_ONLY_PASS\n'
            elif case=='execute': assert result==b'HUB_SIGNATURE_AND_DIGEST_PASS\nSYNTHETIC_EXECUTED\nHUB_PAYLOAD_EXIT_PASS\n'
            else: assert result==b'',case
            requests=(base/'requests').read_text().splitlines()
            if case=='pinned': assert requests[0].startswith('contents/')
            elif success: assert requests[:2]==['releases/latest','commits/tags/v1.2.3']
            if case in ('draft','prerelease','bad_tag','newline_tag','leading_zero','bad_json','multiple_json','release_denied','redirect','interrupt'): assert requests==['releases/latest'],case
            if case in ('bad_commit','newline_commit'): assert requests==['releases/latest','commits/tags/v1.2.3'],case
            print(case+': PASS',flush=True)


if __name__=='__main__': main()
