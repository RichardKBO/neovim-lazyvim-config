"""Synthetic, tiny archives for installation tests; never real tool downloads."""
import gzip
import io
import lzma
import stat
import tarfile
import zipfile
from .artifacts import resolve_artifact
from .filesystem import sha


def fixture(version='1.0.0',format='tar.gz',members=None,tool='demo-tool'):
    members=members if members is not None else [{'name':'bin/demo','data':b'synthetic fixture; never executed','kind':'file','mode':0o755},{'name':'LICENSE','data':b'generated test fixture','kind':'file','mode':0o644}]
    stream=io.BytesIO()
    if format=='zip':
        with zipfile.ZipFile(stream,'w',zipfile.ZIP_DEFLATED) as archive:
            for item in members:
                info=zipfile.ZipInfo(item['name']);info.create_system=3;info.compress_type=zipfile.ZIP_DEFLATED
                kind={'file':stat.S_IFREG,'dir':stat.S_IFDIR,'link':stat.S_IFLNK,'fifo':stat.S_IFIFO}[item['kind']]
                info.external_attr=(kind|item.get('mode',0o644))<<16
                archive.writestr(info,item.get('data',b''))
        data=stream.getvalue()
    else:
        with tarfile.open(fileobj=stream,mode='w',format=tarfile.USTAR_FORMAT) as archive:
            for item in members:
                info=tarfile.TarInfo(item['name']);info.mode=item.get('mode',0o644)
                info.type={'file':tarfile.REGTYPE,'dir':tarfile.DIRTYPE,'link':tarfile.SYMTYPE,'hardlink':tarfile.LNKTYPE,'fifo':tarfile.FIFOTYPE}[item['kind']]
                if item['kind'] in {'link','hardlink'}:info.linkname=item.get('target','../../outside')
                payload=item.get('data',b'');info.size=len(payload) if item['kind']=='file' else 0
                archive.addfile(info,io.BytesIO(payload) if item['kind']=='file' else None)
        data=stream.getvalue()
        if format=='tar.gz':data=gzip.compress(data,mtime=0)
        if format=='tar.xz':data=lzma.compress(data)
    entry={'id':tool,'name':tool,'version':version,'origin':'local-source://laboratory','architectures':['linux_x86_64'],'owner':'bootstrap','depends_on':[],
        'install':{'method':'release'},'verification':{'strategy':'synthetic content inventory'},'recovery':{'strategy':'quarantine only owned content'},'integrity':{'kind':'sha256','value':sha(data)},'module':'base','languages':[],'enabled':True,'resolved':True,'unresolved':[],
        'artifact':{'url':'local-source://laboratory/fixture','size':len(data),'format':format,'platform':'linux','architecture':'x86_64','required_files':['bin/demo'],'license_status':'fixture','evidence':['generated synthetic fixture']}}
    spec=resolve_artifact(entry,version,approved_sources={'local-source://laboratory'},synthetic=True)
    return entry,spec,data
