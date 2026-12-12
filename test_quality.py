import unittest,tempfile,os,threading,json,urllib.request
from http.server import ThreadingHTTPServer
from quality import Quality
from app import handler
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.q=Quality(os.path.join(self.tmp.name,"db"))
        self.d=self.q.create("deviation","Sample","Exception","owner")["id"]
    def tearDown(self): self.tmp.cleanup()
    def investigate(self,i):
        return self.q.investigate(i,"owner",["a","b","c","d","e"],8,5,5,"Action")
    def ready(self,i):
        self.investigate(i)
        self.q.transition(i,"reviewer","approved","Review")
        self.q.transition(i,"owner","implemented","Evidence")
        self.q.verify(i,"reviewer",True,"Retest")
    def test_lifecycle(self):
        self.ready(self.d)
        self.q.transition(self.d,"reviewer","closed","Final")
        r=Quality(self.q.path).report()
        self.assertEqual(r["kpi"]["closure_rate"],100)
        self.assertEqual(len(r["audit"]),6)
    def test_capa(self):
        c=self.q.create("capa","Action","Correction","owner",self.d)["id"]
        self.ready(self.d)
        with self.assertRaises(ValueError): self.q.transition(self.d,"reviewer","closed","Final")
        self.ready(c)
        self.q.transition(c,"reviewer","closed","Final")
        self.q.transition(self.d,"reviewer","closed","Final")
        self.assertEqual(self.q.report()["kpi"]["closed"],2)
    def test_risk_and_reopen(self):
        self.assertEqual(self.investigate(self.d)["rpn"],200)
        self.assertEqual(self.q.report()["kpi"]["high_risk"],1)
        with self.assertRaises(ValueError): self.q.transition(self.d,"owner","approved","Self")
        self.q.transition(self.d,"reviewer","approved","Review")
        self.q.transition(self.d,"owner","implemented","Evidence")
        self.assertEqual(self.q.verify(self.d,"reviewer",False,"Failed")["state"],"open")
    def test_change_audit(self):
        for k in ("change","audit"):
            i=self.q.create(k,k,"Description","owner")["id"]
            self.ready(i)
            self.q.transition(i,"reviewer","closed","Final")
        self.assertEqual(self.q.report()["kpi"]["closed"],2)
    def test_http(self):
        s=ThreadingHTTPServer(("127.0.0.1",0),handler(self.q))
        t=threading.Thread(target=s.serve_forever,daemon=True);t.start()
        base="http://127.0.0.1:"+str(s.server_port)
        def call(p,d=None):
            req=urllib.request.Request(base+p,data=None if d is None else json.dumps(d).encode(),headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req,timeout=3) as r: return r.status,r.read()
        try:
            self.assertEqual(call("/")[0],200)
            self.assertEqual(call("/create",{"kind":"audit","title":"A","description":"B","owner":"C"})[0],200)
            self.assertEqual(json.loads(call("/report")[1])["kpi"]["total"],2)
        finally: s.shutdown();s.server_close();t.join()
