"""Load samples/ into the local database and link them as in the demo
storyboard (roadmap section 17). Reset everything by deleting data/.

The app also does this by itself on first start when the database is empty
(set TRUST_ENGINE_AUTOSEED=0 to switch that off)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trust_engine import controls, db, demo  # noqa: E402

conn = db.connect()
db.init_db(conn)
controls.sync_catalogue(conn)
for name, evidence_id in demo.seed_demo(conn).items():
    print(f"{name:45} {evidence_id}")
print("Linked demo evidence. Open 'Assess & review' and run an assessment.")
