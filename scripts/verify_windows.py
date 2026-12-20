import json, os, subprocess, sys, tempfile, hashlib
from pathlib import Path
from collections import Counter
import urllib.request
sys.path.insert(0, 'src')
from proxyfinder.network import parse_links
exe=Path(sys.argv[1]).resolve()
print("EXE SHA256", hashlib.sha256(exe.read_bytes()).hexdigest(), flush=True)
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    env=dict(os.environ, PROXYFINDER_DATA_DIR=d, QT_QPA_PLATFORM='offscreen')
    report=root/'self.json'
    subprocess.run([exe,'--self-test',report],env=env,timeout=90,check=True)
    state=json.loads(report.read_text())
    assert state['frozen'] and state['ok']
    print('EXE self-test',state,flush=True)
    items={}
    for path in ('Therealwh/MTPproxyLIST/main/verified/proxy_all_verified.txt',
                 'tgmtproxy/telegram-mtproto-proxy-list/main/proxies.txt',
                 'leshchenko1979/tgproxy/main/docs/proxies.txt',
                 'suryadev-sm/free-mtproto-proxy-list/main/proxies.txt'):
        try:
            with urllib.request.urlopen('https://raw.githubusercontent.com/'+path, timeout=10) as r:
                rows=parse_links(r.read(2000000).decode('utf8','replace'),path.split('/')[0])
            print('Feed',path.split('/')[0],len(rows),flush=True)
            selected=0
            for row in rows:
                if row['server'] not in items:
                    items[row['server']]=row
                    selected+=1
                if selected==4:
                    break
        except Exception as e:
            print('Feed error',type(e).__name__)
    assert items
    cfg=root/'config.json'
    out=root/'events.jsonl'
    cfg.write_text(json.dumps(dict(mode='test', items=list(items.values()),limit=len(items),
         workers=4, test_kind='both',timeout=4,budget=100)))
    subprocess.run([exe,'--worker',cfg,out],env=env,timeout=150,check=True)
    events=[json.loads(line) for line in out.read_text(encoding='utf8').splitlines()]
    results=[e['item'] for e in events if e['type']=='result']
    print('LIVE sample',len(items),'results',len(results),'TCP',sum(x.get('tcp_status')=='ok' for x in results),
          'MTProto',sum(x.get('real_status')=='ok' for x in results),flush=True)
    print('Retries',sum(bool(x.get('tcp_retried')) for x in results),sum(bool(x.get('real_retried')) for x in results))
    print('By feed',Counter((x['source'],x['state']) for x in results))
    print('Real ms',sorted(x['real_ms'] for x in results if x.get('real_ms') is not None))
    print('Errors',Counter(x.get('real_error') for x in results))
    assert events[-1]['type']=='done' and len(results)==len(items)
