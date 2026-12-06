#!/usr/bin/env bash
# Generic signed private-script bootstrap; no project inventory or credentials.
set +x +v +a
set -euo pipefail
umask 077
ulimit -c 0
unset HUB_PAT GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN
fail() { printf 'HUB_BLOCKED: %s\n' "$1" >&2; exit 1; }
[[ $# == 6 || $# == 7 ]] || fail 'usage: bootstrap.sh OWNER/REPO COMMIT VERSION (or latest latest) TRUSTED_KEY MANIFEST SIGNATURE [--verify-only|--execute|--download]'
repo=$1 ref=$2 version=$3 key=$4 manifest=$5 signature=$6 mode=${7:---verify-only}
[[ $repo =~ ^[A-Za-z0-9-]+/[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] || fail 'invalid repository'
auto=0
if [[ $ref == latest && $version == latest ]]; then
    auto=1
else
    [[ $ref =~ ^[a-f0-9]{40}$ && $version =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'invalid commit or version'
fi
[[ $mode == --verify-only || $mode == --execute || $mode == --download ]] || fail 'invalid mode'
safe_path() { [[ $1 =~ ^[A-Za-z0-9_-][A-Za-z0-9_.-]*(/[A-Za-z0-9_-][A-Za-z0-9_.-]*)*$ && ${#1} -le 512 ]]; }
safe_path "$manifest" && safe_path "$signature" && [[ $manifest != "$signature" ]] || fail 'invalid metadata paths'
[[ -f $key && ! -L $key ]] || fail 'trusted signing public key required'
for cmd in curl jq openssl sha256sum mktemp env bash cat; do command -v "$cmd" >/dev/null || fail 'missing dependency'; done
work=$(mktemp -d /tmp/hub-bootstrap.XXXXXXXX)
cleanup() { unset HUB_PAT; rm -rf -- "$work"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP
cp -- "$key" "$work/trusted.pem"
openssl pkey -pubin -in "$work/trusted.pem" -noout >/dev/null 2>&1 || fail 'invalid signing public key'
printf 'Fine-grained read-only PAT (hidden): ' >/dev/tty
IFS= read -rs HUB_PAT </dev/tty || fail 'credential input failed'
printf '\n' >/dev/tty
[[ $HUB_PAT =~ ^github_pat_[A-Za-z0-9_]{20,250}$ ]] || fail 'fine-grained PAT required'
request() {
    local endpoint=$1 media=$2 dest=$3 status
    status=$(printf 'Authorization: Bearer %s\n' "$HUB_PAT" | env -i PATH="$PATH" HOME="$work" curl -q --silent --show-error --proto '=https' --tlsv1.2 --noproxy '*' --connect-timeout 10 --max-time 120 --max-filesize 10485760 --header @- --header "Accept: $media" --header 'X-GitHub-Api-Version: 2022-11-28' --output "$dest" --write-out '%{http_code}' "https://api.github.com/repos/$repo/$endpoint" 2>/dev/null) || fail 'download failed'
    [[ $status == 200 && -s $dest ]] || fail 'authorization or HTTP response rejected'
}
fetch() {
    local path=$1 dest=$2
    safe_path "$path" || fail 'invalid asset path'
    request "contents/$path?ref=$ref" application/vnd.github.raw+json "$dest"
}
if (( auto )); then
    request releases/latest application/vnd.github+json "$work/release.json"
    version=$(jq -ers 'if length == 1 and (.[0] | type == "object" and .draft == false and .prerelease == false and (.tag_name | type == "string" and test("\\Av(0|[1-9][0-9]{0,7})\\.(0|[1-9][0-9]{0,7})\\.(0|[1-9][0-9]{0,7})\\z"))) then .[0].tag_name else error("invalid release") end' "$work/release.json" 2>/dev/null) || fail 'latest release rejected'
    [[ $version =~ ^v(0|[1-9][0-9]{0,7})\.(0|[1-9][0-9]{0,7})\.(0|[1-9][0-9]{0,7})$ ]] || fail 'latest tag rejected'
    request "commits/tags/$version" application/vnd.github+json "$work/commit.json"
    ref=$(jq -ers 'if length == 1 and (.[0] | type == "object" and (.sha | type == "string" and test("\\A[a-f0-9]{40}\\z"))) then .[0].sha else error("invalid commit") end' "$work/commit.json" 2>/dev/null) || fail 'release commit rejected'
    [[ $ref =~ ^[a-f0-9]{40}$ ]] || fail 'release commit invalid'
fi
fetch "$manifest" "$work/manifest.json"
fetch "$signature" "$work/manifest.sig"
openssl dgst -sha256 -verify "$work/trusted.pem" -signature "$work/manifest.sig" "$work/manifest.json" >/dev/null 2>&1 || fail 'signature verification failed'
jq -es --arg repo "$repo" --arg version "$version" 'length == 1 and (.[0] | type == "object" and .schema == 1 and .project == $repo and .version == $version and (.asset | type == "string") and (.sha256 | type == "string" and test("^[a-f0-9]{64}$")))' "$work/manifest.json" >/dev/null 2>&1 || fail 'manifest mismatch'
asset=$(jq -er .asset "$work/manifest.json")
digest=$(jq -er .sha256 "$work/manifest.json")
safe_path "$asset" && [[ $asset != "$manifest" && $asset != "$signature" && $asset == *.sh ]] || fail 'invalid payload path'
fetch "$asset" "$work/payload.sh"
unset HUB_PAT
actual=$(sha256sum "$work/payload.sh"); [[ ${actual%% *} == "$digest" ]] || fail 'payload digest mismatch'
env -i PATH="$PATH" bash --noprofile --norc -n "$work/payload.sh" >/dev/null 2>&1 || fail 'payload syntax rejected'
# Metadata is emitted only after full verification, separately from payload bytes.
if (( auto )); then printf 'HUB_VERIFIED_VERSION=%s\n' "$version" >&2; fi
# Download mode emits only authenticated bytes on stdout, never executes them.
# The caller must use a protected staging file and check our exit status.
if [[ $mode == --download ]]; then
    printf 'HUB_SIGNATURE_AND_DIGEST_PASS\n' >&2
    cat -- "$work/payload.sh"
    exit 0
fi
printf 'HUB_SIGNATURE_AND_DIGEST_PASS\n'
if [[ $mode == --execute ]]; then
    env -i PATH="$PATH" HOME="${HOME:-/root}" TERM="${TERM:-dumb}" bash --noprofile --norc "$work/payload.sh"
    printf 'HUB_PAYLOAD_EXIT_PASS\n'
else
    printf 'HUB_VERIFY_ONLY_PASS\n'
fi
