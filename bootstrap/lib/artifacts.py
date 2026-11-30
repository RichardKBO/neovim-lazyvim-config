"""Pinned artifact descriptors. No downloads, subprocesses or implicit version selection."""
from dataclasses import asdict, dataclass
import re
from urllib.parse import urlsplit,unquote
from .filesystem import relative_parts, sha

OFFICIAL_SOURCES = frozenset({'https://github.com/kovidgoyal/kitty', 'https://github.com/neovim/neovim',
    'https://github.com/yuru7/PlemolJP', 'https://github.com/Kotlin/kotlin-lsp'})
FORMATS = {'tar', 'tar.gz', 'tar.xz', 'zip'}

class ArtifactError(ValueError):
    pass

def require(value, code):
    if not value:raise ArtifactError(code)

def fixed(value):
    return isinstance(value,str) and re.fullmatch(r'[0-9][A-Za-z0-9._+-]*',value) and not re.search('latest|stable|rolling|nightly',value,re.I)

def validate_artifact_metadata(entry):
    artifact=entry.get('artifact')
    if artifact is None:return
    validate_package_contract(entry)
    required={'url','size','format','platform','architecture','required_files','license_status','evidence'}
    try:
        if 'archive_policy' in entry:
            from .archive_policy import parse_policy
            policy=parse_policy(entry['archive_policy'])
            require(policy.xz_memory_bytes==64*1024**2 or artifact['format']=='tar.xz','xz_policy_format')
        require(isinstance(artifact,dict) and set(artifact)==required,'invalid_artifact_fields')
        require(artifact['format'] in FORMATS or artifact['format'] is None,'unknown_archive_format')
        require(artifact['platform']=='linux' and artifact['architecture']=='x86_64','unsupported_artifact_target')
        require(artifact['size'] is None or type(artifact['size']) is int and artifact['size']>0,'invalid_artifact_size')
        require(artifact['license_status'] in {'unverified','metadata-only','reviewed','fixture'},'invalid_license_state')
        require(isinstance(artifact['evidence'],list) and all(isinstance(x,str) for x in artifact['evidence']),'invalid_artifact_evidence')
        require(isinstance(artifact['required_files'],list) and len(set(artifact['required_files']))==len(artifact['required_files']),'invalid_required_files')
        for name in artifact['required_files']:relative_parts(name)
        url=artifact['url']
        if url is not None:
            require(isinstance(url,str),'invalid_artifact_url')
            parsed=urlsplit(url)
            require(not parsed.username and not parsed.password and not parsed.query and not parsed.fragment,'private_artifact_url')
            prefix=entry['origin'].rstrip('/')+('/releases/download/' if parsed.scheme=='https' else '/')
            if entry['id']=='kotlin-lsp' and entry['origin']=='https://github.com/Kotlin/kotlin-lsp' and parsed.scheme=='https':
                prefix='https://download.jetbrains.com/language-server/kotlin-server/'+str(entry['version'])+'/'
            require(parsed.scheme in {'https','local-source'} and url.startswith(prefix) and not any(p in {'.','..'} for p in unquote(parsed.path).split('/')),'artifact_origin_mismatch')
        if entry['resolved']:
            require(url and artifact['size'] and artifact['format'] and artifact['required_files'],'unsealed_artifact')
    except ArtifactError:raise
    except (KeyError,TypeError,AttributeError,ValueError):raise ArtifactError('invalid_artifact_metadata') from None

@dataclass(frozen=True)
class ArtifactSpec:
    id: str
    version: str
    platform: str
    architecture: str
    owner: str
    method: str
    source: str
    url: str
    sha256: str
    size: int
    format: str
    required_files: tuple
    synthetic: bool
    archive_policy: object = None

    def summary(self):
        result=asdict(self)
        if self.archive_policy is None:result.pop('archive_policy')
        else:self.archive_policy.validate()
        return result

def resolve_artifact(entry, version, platform='linux', architecture='x86_64', approved_sources=OFFICIAL_SOURCES, synthetic=False):
    from .manifest import validate_dependency
    validate_dependency(entry)
    validate_artifact_metadata(entry)
    require(entry['enabled'] is True,'artifact_disabled')
    require(fixed(version) and version==entry['version'],'pinned_version_unavailable')
    require(platform=='linux' and architecture=='x86_64' and 'linux_x86_64' in entry['architectures'],'artifact_architecture_mismatch')
    require(entry['origin'] in approved_sources,'artifact_source_not_approved')
    require(entry['owner']=='bootstrap' and entry['install']['method']=='release','artifact_ownership_or_method')
    require(entry['resolved'] and not entry['unresolved'],'artifact_pending')
    artifact=entry.get('artifact');require(artifact is not None,'artifact_descriptor_missing')
    require(artifact['platform']==platform and artifact['architecture']==architecture,'artifact_architecture_mismatch')
    require(entry['integrity']['kind']=='sha256' and re.fullmatch('[a-f0-9]{64}',entry['integrity']['value'] or ''),'artifact_digest_required')
    require(artifact['license_status']==('fixture' if synthetic else 'reviewed'),'artifact_license_pending')
    require(not synthetic or entry['origin']=='local-source://laboratory','synthetic_source_required')
    return ArtifactSpec(entry['id'],version,platform,architecture,entry['owner'],entry['install']['method'],entry['origin'],artifact['url'],
                        entry['integrity']['value'],artifact['size'],artifact['format'],tuple(artifact['required_files']),synthetic,
                        inspection_policy(entry))

def inspection_policy(entry):
    from .archive_policy import parse_policy
    return parse_policy(entry['archive_policy']) if 'archive_policy' in entry else None

def verify_blob(spec,data):
    require(isinstance(data,bytes) and len(data)==spec.size,'artifact_size_mismatch')
    require(sha(data)==spec.sha256,'artifact_sha256_mismatch')

def artifact_plan(entries):
    result=[]
    for entry in entries:
        if 'artifact' not in entry:continue
        descriptor=entry['artifact']
        complete=bool(fixed(entry['version']) and descriptor['url'] and descriptor['size'] and entry['integrity']['kind']=='sha256')
        result.append({'id':entry['id'],'version':entry['version'],'owner':entry['owner'],'method':entry['install']['method'],
            'metadata':'verified' if complete else 'pending','sha256':entry['integrity']['value'] if entry['integrity']['kind']=='sha256' else None,
            'size':descriptor['size'],'format':descriptor['format'],'executable':False,'pending':entry['unresolved'],
            'package_review':entry.get('package_contract',{}).get('review_state','not_declared')})
        if 'archive_policy' in entry:result[-1]['archive_policy']=inspection_policy(entry).summary()
    return result


def validate_package_contract(entry):
    contract=entry.get('package_contract')
    if contract is None:return
    try:
        require(set(contract)=={'schema_version','version_authority','layout_authority','review_state','links','licensing','checks'},'unknown_package_contract_field')
        require(contract['schema_version']==1 and contract['version_authority']=='version' and contract['layout_authority']=='artifact.required_files','package_contract_authority')
        require(contract['review_state'] in {'pending-bundle-verification','ready'},'package_review_state')
        links=contract['links'];require(set(links)=={'reviewed','approved','hardlinks'} and type(links['reviewed']) is bool and isinstance(links['approved'],dict) and links['hardlinks']=='copy-verified','package_link_contract')
        license=contract['licensing'];require(set(license)=={'source','text_sha256','statement','bundle_notices','bundle_verified'},'package_license_fields')
        require(isinstance(license['source'],str) and license['source'].startswith('https://github.com/') and re.fullmatch('[a-f0-9]{64}',license['text_sha256']),'package_license_provenance')
        require(isinstance(license['statement'],str) and isinstance(license['bundle_notices'],list) and type(license['bundle_verified']) is bool,'package_license_state')
        for path in license['bundle_notices']:relative_parts(path)
        allowed={'sha256-size','bounded-extract','required-files','bundle-licenses','link-policy','runtime-compatibility','font-names','jbr-build'}
        require(isinstance(contract['checks'],list) and set(contract['checks'])<=allowed,'unknown_package_check')
        if contract['review_state']=='ready':require(links['reviewed'] and license['bundle_verified'] and entry['artifact']['license_status']=='reviewed','package_contract_not_ready')
        if entry['resolved']:require(contract['review_state']=='ready','resolved_package_contract_pending')
    except ArtifactError:raise
    except (TypeError,KeyError,ValueError):raise ArtifactError('invalid_package_contract') from None
