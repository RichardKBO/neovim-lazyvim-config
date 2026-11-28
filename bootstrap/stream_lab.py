"""Private-ticket fixture worker. Only reopens authenticated /tmp synthetic labs."""
import json
import os
from pathlib import Path
import signal
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib.artifacts import ArtifactError,resolve_artifact,require
from lib.stream_sessions import PersistentLab

def main():
    require(len(sys.argv)==1,'worker_arguments_denied')
    raw=sys.stdin.buffer.read(65537);require(len(raw)<=65536,'worker_input_limit')
    request=json.loads(raw);require(set(request)<={'ticket','entry','action','source','links','authorized','kill_phase'},'unknown_worker_field')
    require(request.get('authorized') is True,'worker_authorization_required')
    lab=PersistentLab.reopen(request['ticket'])
    spec=resolve_artifact(request['entry'],request['entry']['version'],approved_sources={'local-source://laboratory'},synthetic=True)
    require(request.get('kill_phase') in {None,'after_cache','preparing_chunk','before_publish','after_publish','before_activate'},'unknown_fixture_fault')
    def fault(phase,name):
        if phase==request.get('kill_phase'):os.kill(os.getpid(),signal.SIGKILL)
    lab.fault=fault
    action=request['action']
    if action=='install':result=lab.install_file(spec,request.get('source'),authorized=True,approved_links=request.get('links'))
    elif action=='verify':result=lab.verify(spec)
    elif action=='activate':result=lab.activate(spec,authorized=True)
    elif action=='rollback':result=lab.rollback(spec,authorized=True)
    elif action=='recover':result=lab.recover_installation(spec,authorized=True)
    else:raise ArtifactError('unknown_worker_action')
    print(json.dumps({'result':'APROVADO','scope':'synthetic persistent lab','receipt':result}));return 0

if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps({'result':'FALHOU','error':str(error) if isinstance(error,ArtifactError) else type(error).__name__}));raise SystemExit(2)
