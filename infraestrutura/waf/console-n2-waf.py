#!/usr/bin/python3
import sys, subprocess, pathlib, re, json, fcntl, os, tempfile
p=pathlib.Path('/etc/apache2/sites-available/console-n2.conf')
log=pathlib.Path('/var/log/apache2/console-n2-error.log')
def cmd(*a): return subprocess.run(a,check=True,capture_output=True,text=True).stdout.strip()
def state():
 m=re.findall(r'^\s*SecRuleEngine (On|DetectionOnly)\s*$',p.read_text(),re.M)
 if len(m)!=1: raise RuntimeError('Configuracao inesperada')
 return m[0]
with open('/run/console-n2-waf.lock','w') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 try:
  a=sys.argv[1:]
  if a==['estado']:
   events=[]; total=0
   with log.open(errors='replace') as f:
    for l in f:
     if 'ModSecurity: Access denied with code 403' not in l: continue
     total+=1
     score=re.search(r'Total Score: (\d+)',l); rule=re.search(r'\[id "(\d+)"\]',l)
     events.append({'data':l.split(']')[0][1:],'regra':rule.group(1) if rule else '-', 'score':score.group(1) if score else '-'})
     events=events[-30:]
   print(json.dumps({'modo':state(),'apache':cmd('/usr/bin/systemctl','is-active','apache2'),'total':total,'eventos':events[::-1]}))
  elif len(a)==2 and a[0]=='modo' and a[1] in ('On','DetectionOnly'):
   old=p.read_text(); state()
   def write(s):
    fd,n=tempfile.mkstemp(dir=p.parent); os.write(fd,s.encode()); os.fchmod(fd,0o644); os.close(fd); os.replace(n,p)
   write(re.sub(r'(?m)^([ \t]*SecRuleEngine )(On|DetectionOnly)[ \t]*$',lambda m:m[1]+a[1],old))
   try:
    cmd('/usr/sbin/apache2ctl','configtest'); cmd('/usr/bin/systemctl','reload','apache2')
   except Exception:
    write(old); cmd('/usr/sbin/apache2ctl','configtest'); cmd('/usr/bin/systemctl','reload','apache2'); raise
   print(json.dumps({'modo':state()}))
  else: raise RuntimeError('Operacao invalida')
 except Exception:
  print('Falha na operacao WAF',file=sys.stderr); sys.exit(1)
