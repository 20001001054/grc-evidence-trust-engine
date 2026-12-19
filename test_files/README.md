# Test files

Three files for trying the website yourself. They are not loaded by the demo seed, so you upload them by hand.
All of them are for control **BAK-01 (Backups are taken and restores are tested)**.

| File | What it is | What should happen |
|---|---|---|
| `backup_job_report_oct2026.csv` | A good backup report: 15 successful jobs in October 2026 | Fixes BAK-01's critical problem. Score goes from 80 (Critical flag) to 100 |
| `backup_job_report_jan2026_bad.csv` | A bad backup report: old dates and the `status` column left empty | Adds an "Incomplete" finding, plus "Unknown source" if you leave the source blank |
| `not_really_a_pdf.pdf` | A text file renamed to .pdf | Rejected at upload: "File has a .pdf extension but no PDF signature" |

## Steps

**Before you start:** open http://localhost:8501, go to **Assess & review**, pick **BAK-01** and click
**Run assessment**. You should see **Critical flag, 80**, because no backup report is linked.

### Test 1: a good file fixes the problem
1. **Upload evidence**: type `Veeam backup console export` as the source, choose
   `backup_job_report_oct2026.csv`, and click **Upload and read files**.
2. **Evidence library**: open the file, go to the **Linked controls** tab, and pick **BAK-01**. Choose
   **backup job report**, type a reason (e.g. `October backup jobs`), and click **Link file**.
3. **Assess & review**: pick BAK-01 and click **Run assessment**.
   - **Result:** **Stronger evidence profile, 100**. The critical "Incomplete" finding is gone.
   - One "Needs a human check" finding remains. It is about the restore test's date `03/04/2026`, which could be
     March or April. The engine won't guess.

### Test 2: a bad file is caught
1. **Upload evidence**: leave the source **empty**, choose `backup_job_report_jan2026_bad.csv`, and upload.
2. **Evidence library**: link it to **BAK-01** as **backup job report**, the same way as before.
3. **Assess & review**: run BAK-01 again.
   - **Result:** **Needs review, 84**, with two new findings:
     - **Incomplete:** the `status` column is empty in all 6 rows.
     - **Unknown source:** no source was entered.
   - No "Out of date" finding appears: the October file is still linked, and it is recent.
4. Optional: in the **Evidence library**, set the bad file's link to **rejected** and run again. The score goes back
   to 100, because rejected links are left out.

### Test 3: a fake file is blocked
1. **Upload evidence**: choose `not_really_a_pdf.pdf` and upload.
   - **Result:** a red message says it was rejected. Nothing is saved.

### Afterwards
- **Review a finding:** open a finding, click **Record your decision**, choose Confirm or Dismiss, type a reason,
  and save. Then check the **Audit trail** page: your action is listed there.
- **Start again:** stop the app, delete the `data` folder, and run `.venv/bin/python scripts/seed_demo.py`.
