import os,json,sqlite3
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from quality import Quality
def handler(q):
    class Handler(BaseHTTPRequestHandler):
        def reply(self,status,data,kind="application/json"):
            self.send_response(status);self.send_header("Content-Type",kind);self.end_headers()
            self.wfile.write((json.dumps(data) if kind=="application/json" else data).encode())
        def do_GET(self):
            if self.path=="/": return self.reply(200,PAGE,"text/html; charset=utf-8")
            if self.path=="/report": return self.reply(200,q.report())
            self.reply(404,{"error":"Unknown endpoint"})
        def do_POST(self):
            routes={k:getattr(q,k) for k in ("create","investigate","transition","verify")}
            try:
                op=self.path.lstrip("/")
                if op not in routes: return self.reply(404,{"error":"Unknown endpoint"})
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=1000000: raise ValueError("Invalid request size")
                self.reply(200,routes[op](**json.loads(self.rfile.read(n))))
            except (ValueError,TypeError,KeyError,sqlite3.IntegrityError) as e: self.reply(400,{"error":str(e)})
    return Handler
PAGE="""<!doctype html><meta charset=utf-8><title>Quality Workspace</title><style>body{font:15px system-ui;background:#eef2f7;color:#18334c;max-width:1100px;margin:30px auto;padding:20px}section{background:white;padding:20px;margin:15px 0;border-radius:8px}textarea{width:95%;height:150px}button,select{padding:10px;margin:6px}button{background:#176b78;color:white;border:0}table{width:100%;text-align:left}td,th{padding:8px;border-bottom:1px solid #ddd}pre{white-space:pre-wrap;overflow-wrap:anywhere}.metrics{display:flex;gap:15px;flex-wrap:wrap}.metric{background:#edf4f6;padding:15px;min-width:120px}</style><h1>Pharmaceutical Quality Workspace</h1><p>Synthetic data only — educational prototype</p><section><h2>Quality KPIs</h2><div id=metrics class=metrics></div><button onclick="load()">Refresh</button><table><thead><tr><th>ID</th><th>Type</th><th>Title</th><th>State</th><th>RPN</th></tr></thead><tbody id=rows></tbody></table></section><section><h2>Quality operations</h2><select id=op></select><textarea id=data></textarea><button onclick="submitOp()">Execute</button><pre id=out></pre></section><section><h2>Investigation and audit evidence</h2><pre id=details></pre></section><script>const el=x=>document.getElementById(x);const samples={create:{kind:'deviation',title:'Sample deviation',description:'Synthetic process exception',owner:'operator'},investigate:{id:1,actor:'operator',whys:['Process stopped','Sensor alarm','Calibration drift','Schedule missed','Checklist gap'],severity:8,occurrence:4,detection:5,plan:'Update calibration checklist'},transition:{id:1,actor:'reviewer',target:'approved',evidence:'Reviewed plan'},verify:{id:1,actor:'reviewer',effective:true,evidence:'Synthetic retest passed'}};for(const k of Object.keys(samples)){const o=document.createElement('option');o.value=k;o.textContent=k;el('op').append(o)}function sample(){el('data').value=JSON.stringify(samples[el('op').value],null,2)}el('op').onchange=sample;sample();async function api(p,d){const r=await fetch(p,d===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});const j=await r.json();if(!r.ok)throw Error(JSON.stringify(j));return j}async function load(){try{const r=await api('/report');el('metrics').replaceChildren();for(const k of ['total','open','closed','closure_rate','high_risk']){const d=document.createElement('div');d.className='metric';d.textContent=k+': '+r.kpi[k];el('metrics').append(d)}el('rows').replaceChildren();for(const x of r.records){const tr=document.createElement('tr');for(const y of [x.id,x.kind,x.title,x.state,x.rpn??'—']){const td=document.createElement('td');td.textContent=y;tr.append(td)}el('rows').append(tr)}el('details').textContent=JSON.stringify(r,null,2)}catch(e){el('out').textContent=e.message}}async function submitOp(){try{el('out').textContent=JSON.stringify(await api('/'+el('op').value,JSON.parse(el('data').value)),null,2);await load()}catch(e){el('out').textContent=e.message}}load()</script>"""
if __name__=="__main__":
    ThreadingHTTPServer((os.environ.get("HOST","127.0.0.1"),int(os.environ.get("PORT","8000"))),handler(Quality(os.environ.get("APP_DB","quality.db")))).serve_forever()
