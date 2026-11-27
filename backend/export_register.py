"""Export the obligation register and findings to Excel using pandas + openpyxl.
Usage: python export_register.py [output.xlsx]"""
import sys
import pandas as pd
from app.db import get_db
from app import services as S

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "regulaguard_register.xlsx"
    with get_db() as db:
        obl = pd.DataFrame(S.list_obligations(db)).drop(columns=["confidence_breakdown"])
        fnd = pd.DataFrame(S.list_findings(db))
        act = pd.DataFrame(S.list_actions(db))
    with pd.ExcelWriter(out, engine="openpyxl") as xl:
        obl.to_excel(xl, sheet_name="Obligations", index=False)
        fnd.astype(str).to_excel(xl, sheet_name="Findings", index=False)
        act.to_excel(xl, sheet_name="Actions", index=False)
    print("Wrote", out)
