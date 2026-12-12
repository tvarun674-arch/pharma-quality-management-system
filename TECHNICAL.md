# Pharmaceutical quality workspace
Independent educational prototype. Synthetic data only.
## Architecture
Browser -> HTTP JSON API -> Quality service -> SQLite.
Records represent deviations, CAPA, change and audits using a shared lifecycle: open, investigated, approved, implemented, verified, closed. CAPA links to deviations or audits. Five Whys and FMEA RPN (severity x occurrence x detection, each 1-10) support investigation. Failed effectiveness verification reopens the record. Closure requires all linked actions closed.
## Run
Python 3.10+, standard library only. Run python app.py and open http://127.0.0.1:8000. APP_DB selects database.
## API
POST /create (kind,title,description,owner,parent optional), /investigate (id,actor,whys,severity,occurrence,detection,plan), /transition (id,actor,target,evidence), /verify (id,actor,effective,evidence). GET /report returns records, audit events and KPIs.
## Tests
python -m unittest -v engine test_quality
## Limits
Shared generic workflow rather than full distinct quality modules. Actor names are supplied by clients, not authenticated identities. RPN >=200 is an illustrative threshold. No electronic signatures, tamper-proof audit, formal regulatory validation or production deployment. Use synthetic records only.
