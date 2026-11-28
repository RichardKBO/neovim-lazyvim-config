"""Synthetic smoke scenario only. No path, tool or real-artifact arguments."""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lib.artifacts import require
from lib.install_fixtures import fixture
from lib.installations import InstallLab

def main():
    require(len(sys.argv)==1,'lab_arguments_not_supported')
    _,first,data=fixture();_,second,other=fixture('1.1.0',format='zip')
    with InstallLab() as lab:
        installed=lab.install(first,data,authorized=True);lab.verify(first)
        again=lab.install(first,data,authorized=True);require(again['status']=='satisfied','idempotence_failed')
        lab.activate(first,authorized=True)
        lab.install(second,other,authorized=True);lab.verify(second);lab.activate(second,authorized=True)
        rollback=lab.rollback(second,authorized=True);require(rollback['status']=='recovered','rollback_failed')
        recovery=lab.recover_installation(second,authorized=True);require(recovery['status']=='recovered','recovery_failed')
        lab.verify(first)
        print(json.dumps({'result':'APROVADO','scope':'synthetic disposable HOME/XDG','first':installed['status'],
            'second_execution':again['status'],'rollback':rollback['status'],'recovery':recovery['status'],
            'real_artifacts_installed':False,'productive_selection_changed':False},indent=2))
    return 0

if __name__=='__main__':raise SystemExit(main())
