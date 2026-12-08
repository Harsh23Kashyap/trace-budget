from pathlib import Path
import json,hashlib,re
ROOT=Path(__file__).resolve().parent
site=ROOT/"website";site.mkdir(exist_ok=True)
(site/"app.js").write_bytes((ROOT/"src/app.js").read_bytes())
inputs=json.loads((ROOT/'study/inputs.json').read_text());raw=(ROOT/'results/study.json').read_bytes();out=json.loads(raw);seal=json.loads((ROOT/'analysis/protocol-seal.json').read_text());site=ROOT/'website';(site/'families').mkdir(exist_ok=True)
meta=[];contexts=[]
for a,b in zip(inputs['families'],out['families']):
 data=(json.dumps(dict(input=a,result=b),sort_keys=True,separators=(',',':'))+'\n').encode();name=f'families/{a["id"]:03}.json';(site/name).write_bytes(data);meta.append(dict(id=a['id'],common_nodes=a['common_nodes'],branch_nodes=a['branch_nodes'],shared_prefix=a['shared_prefix'],scope=a['scope'],cost_mode=a['cost_mode'],file=name,sha256=hashlib.sha256(data).hexdigest(),bytes=len(data)))
 for j,c in enumerate(b['contexts']):contexts.append(dict(id=(a['id']-1)*4+j+1,family=a['id'],common_nodes=a['common_nodes'],branch_nodes=a['branch_nodes'],shared_prefix=a['shared_prefix'],scope=a['scope'],cost_mode=a['cost_mode'],budget=c['budget'],**{k:v['node_count'] for k,v in c['policies'].items()}))
sources=[dict(title='Harder, Better, Faster, Stronger: Semi-Auto Vulnerability Research',authors=['Richard Johnson','Lurene Grenier'],venue='Black Hat USA2010; July2010paper',url='https://fuzzing-io.github.io/',archive_pin='ce81baafb42a99a4c896de7e1f18c4c9d3bab815'),dict(title='Later Moflow0.8 repository; bounded source review only, not2010prototype',url='https://github.com/moflow/moflow/tree/2dfb27c799c90c6caf1477508eca3eec616ef7d2')]
obj=dict(schema=1,title='Trace Budget',origin=inputs['origin'],raw_sha256=hashlib.sha256(raw).hexdigest(),protocol_sha256=seal['protocol_sha256'],inputs_sha256=seal['inputs_sha256'],families=meta,contexts=contexts,sources=sources,summary=out['summary']);data=(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode();(site/'study.json').write_bytes(data);sha=hashlib.sha256(data).hexdigest();p=site/'app.js';p.write_text(re.sub(r"const INDEX_SHA='[^']+';",f"const INDEX_SHA='{sha}';",p.read_text()));print(json.dumps(dict(index_bytes=len(data),index_sha256=sha,families=len(meta),family_bytes_range=[min(x['bytes'] for x in meta),max(x['bytes'] for x in meta)]),indent=2))

import base64
js=(site/'app.js').read_bytes();name='app.'+hashlib.sha256(js).hexdigest()[:16]+'.js'
for old in site.glob('app.*.js'):old.unlink()
(site/name).write_bytes(js);(site/'app.js').unlink();sri='sha384-'+base64.b64encode(hashlib.sha384(js).digest()).decode();html=(ROOT/'src/index.html').read_text().replace('<script src="app.js" defer>',f'<script src="{name}" integrity="{sri}" crossorigin="anonymous" defer>');(site/'index.html').write_text(html);(site/'style.css').write_bytes((ROOT/'src/style.css').read_bytes());(site/'404.html').write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Page not found — Trace Budget</title><body><main><h1>This page is not in the saved study.</h1><p><a href="/trace-budget/">Return to Trace Budget</a> to inspect the coverage cases.</p></main></body></html>\n');print(name)
