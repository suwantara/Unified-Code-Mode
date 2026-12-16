"""Read the active Codex skill catalog without starting a model turn."""
import json,subprocess,os
from pathlib import Path
p=subprocess.Popen(['codex','app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
def rpc(method,params,idx=None):
 d=dict(method=method,params=params)
 if idx:d['id']=idx
 print(json.dumps(d),file=p.stdin,flush=True)
 if idx:
  for line in p.stdout:
   r=json.loads(line)
   if r.get('id')==idx:
    if 'error' in r:raise RuntimeError(r['error']['message'])
    return r['result']
try:
 rpc('initialize',dict(clientInfo=dict(name='skill_inventory',version='1.0')),1)
 rpc('initialized',{})
 data=rpc('skills/list',{'cwds':[os.getcwd()],'forceReload':True},2)['data'][0]
 names={s['name'].lower().replace(" ","-") for s in data['skills'] if s.get('enabled',True)}
 expected={p.parent.name for p in (Path.home()/'.agents/skills').glob('*/SKILL.md')}
 if 'code-audit' in names:names.add('files')
 print('Shared found',len(names&expected),'missing',sorted(expected-names),'Ponytail',len([s for s in names if s.startswith('ponytail')]),'errors',len(data.get('errors',[])))
 print([Path(x.get('path','')).parent.name for x in data.get('errors',[])][:20])
finally:
 p.stdin.close()
 try:p.wait(4)
 except subprocess.TimeoutExpired:p.terminate()
