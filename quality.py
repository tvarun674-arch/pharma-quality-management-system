import sqlite3,json
from contextlib import contextmanager
from engine import risk
class Quality:
    def __init__(self,path):
        self.path=path
        with self.db() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,kind TEXT,title TEXT,description TEXT,parent INTEGER REFERENCES records(id),state TEXT,owner TEXT,whys TEXT,rpn INTEGER,plan TEXT,effective INTEGER);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,record INTEGER REFERENCES records(id),actor TEXT,action TEXT,detail TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);""")
    @contextmanager
    def db(self):
        c=sqlite3.connect(self.path);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON")
        try:
            with c: yield c
        finally: c.close()
    def log(self,c,id,actor,action,detail):
        c.execute("INSERT INTO audit(record,actor,action,detail) VALUES(?,?,?,?)",(id,actor,action,json.dumps(detail)))
    def get(self,c,id):
        r=c.execute("SELECT * FROM records WHERE id=?",(id,)).fetchone()
        if not r: raise ValueError("Unknown record")
        return r
    @staticmethod
    def required(*values):
        if any(not isinstance(x,str) or not x.strip() for x in values): raise ValueError("Nonempty text required")
    def create(self,kind,title,description,owner,parent=None):
        self.required(title,description,owner)
        if kind not in ("deviation","capa","change","audit"): raise ValueError("Unknown record type")
        with self.db() as c:
            if kind=="capa" and (parent is None or self.get(c,parent)["kind"] not in ("deviation","audit")): raise ValueError("CAPA requires deviation or audit")
            i=c.execute("INSERT INTO records(kind,title,description,parent,state,owner) VALUES(?,?,?,?,'open',?)",(kind,title,description,parent,owner)).lastrowid
            self.log(c,i,owner,"create",{"kind":kind})
        return {"id":i}
    def investigate(self,id,actor,whys,severity,occurrence,detection,plan):
        self.required(actor,plan)
        if not isinstance(whys,list) or len(whys)!=5: raise ValueError("Five why answers required")
        self.required(*whys)
        rpn=risk(severity,occurrence,detection)
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            if self.get(c,id)["state"]!="open": raise ValueError("Open record required")
            c.execute("UPDATE records SET whys=?,rpn=?,plan=?,state='investigated' WHERE id=?",(json.dumps(whys),rpn,plan,id))
            self.log(c,id,actor,"investigate",{"severity":severity,"occurrence":occurrence,"detection":detection,"rpn":rpn,"plan":plan})
        return {"rpn":rpn}
    def transition(self,id,actor,target,evidence):
        self.required(actor,evidence)
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            r=self.get(c,id)
            if (r["state"],target) not in {("investigated","approved"),("approved","implemented"),("verified","closed")}:
                raise ValueError("Invalid transition")
            if target in ("approved","closed") and actor==r["owner"]: raise ValueError("Independent reviewer required")
            if target=="closed" and c.execute("SELECT 1 FROM records WHERE parent=? AND state!='closed'",(id,)).fetchone(): raise ValueError("Open linked actions")
            c.execute("UPDATE records SET state=? WHERE id=?",(target,id))
            self.log(c,id,actor,target,{"evidence":evidence})
        return {"state":target}
    def verify(self,id,actor,effective,evidence):
        self.required(actor,evidence)
        if type(effective) is not bool: raise ValueError("Boolean effectiveness required")
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            r=self.get(c,id)
            if r["state"]!="implemented" or actor==r["owner"]: raise ValueError("Independent verification after implementation required")
            state="verified" if effective else "open"
            c.execute("UPDATE records SET state=?,effective=? WHERE id=?",(state,int(effective),id))
            self.log(c,id,actor,"verify",{"effective":effective,"evidence":evidence})
        return {"state":state}
    def report(self):
        with self.db() as c:
            rows=[dict(x) for x in c.execute("SELECT * FROM records")]
            audit=[dict(x) for x in c.execute("SELECT * FROM audit ORDER BY id")]
        total=len(rows);closed=sum(r["state"]=="closed" for r in rows)
        return {"records":rows,"audit":audit,"kpi":{"total":total,"closed":closed,"open":total-closed,"closure_rate":round(100*closed/total,2) if total else 0,"high_risk":sum((r["rpn"] or 0)>=200 and r["state"]!="closed" for r in rows),"by_kind":{k:sum(r["kind"]==k for r in rows) for k in ("deviation","capa","change","audit")}}}
