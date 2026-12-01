# Saffron Valley Foods — Finance Control Desk

A read-only Streamlit prototype for November 2026 bank-credit reconciliation, receivables ageing, and vendor payment recommendations.

**Live App:** https://disha337-saffron-fde-assessment-app-gztkiq.streamlit.app/

## Features

- Displays every November credit from Northstar and Coastal, including Meera's four separately supplied Northstar transactions.
- Explains match status, matched invoice IDs, allocated/unallocated amounts, and review flags.
- Includes four Nagpur branch invoices; NGP-0091 was extracted from a scanned PDF using OCR.
- Calculates invoice-level outstanding as of 30-Nov-2026, deducting only approved credit notes.
- Flags duplicate invoices, uncertain payer identities, reversals, internal transfers, and non-customer credits.
- Produces vendor payment recommendations with approval, MSME, duplicate-bill, GRN, bank-detail, due-date, discount, and reserve considerations.
- Allows replacement CSV inputs in the sidebar and recalculates outputs on rerun.
- Provides downloadable CSV reports.

## Folder structure

```text
saffron-fde-assessment/
├── app.py
├── reconciliation.py
├── ageing.py
├── vendor_payments.py
├── utils.py
├── requirements.txt
├── README.md
├── DECISIONS.md
├── AI_USE.md
├── data/
│   └── data/
│       ├── sales_register_tally_export.csv
│       ├── customer_master.csv
│       ├── credit_notes.csv
│       ├── northstar_bank_current_ac_01-27nov2026.csv
│       ├── coastal_bank_collections_nov2026.pdf
│       ├── coastal_bank_collections_nov2026.csv  # extracted table
│       ├── nagpur_branch_invoices/                # original PDFs
│       ├── nagpur_branch_invoices.csv             # reviewed extraction
│       ├── vendor_master.csv
│       ├── ap_open_bills.csv
│       └── meera_supplemental_northstar.csv
├── outputs/
└── tests/
```

## Requirements

- Python 3.10 or newer
- VS Code (recommended)
- Internet connection only for installing packages / optional Streamlit Community Cloud deployment

## Run locally in VS Code

1. Extract the source ZIP.
2. Open the `saffron-fde-assessment` folder in VS Code.
3. Open the integrated terminal.
4. Create and activate a virtual environment:

   **Windows PowerShell**
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   **macOS/Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

5. Install dependencies:
   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
6. Start the app:
   ```bash
   streamlit run app.py
   ```
7. Open the localhost URL printed in the terminal (normally `http://localhost:8501`).

## Uploading changed files

Use the sidebar uploaders. Leave a field empty to use its bundled source file. CSV uploads must retain the source column names. The Coastal statement uploader accepts a CSV with `Date`, `Particulars`, `Txn Ref`, `Debit`, and `Credit`. The Nagpur invoice uploader accepts `Date`, `Voucher No`, `Party Name`, `Party GSTIN`, `Invoice Total`, and `Source`. The supplemental Northstar CSV accepts `Date`, `Description`, `Reference`, `Deposit`, and `Withdrawal` (an optional closing-balance column is ignored).

For changed PDFs, extract and review the table/invoice values first, then replace the corresponding extracted CSV. The app does not perform OCR on arbitrary user-uploaded PDFs. For the supplied scanned NGP-0091, OCR was used during preparation and the extracted row is in the branch invoice CSV.

## Downloading results

Open each dashboard tab and use its download button:

- `matches.csv`
- `ageing.csv`
- `friday_payment_run.csv`

The same generated CSVs are included in the assessment deliverables ZIP.

## Deployment (free option)

1. Push this project folder to a GitHub repository (do not include secrets or a virtual environment).
2. Sign in to Streamlit Community Cloud and create an app from that repository.
3. Select `app.py` as the entry point and deploy.
4. Keep the repository's `requirements.txt` at the root of the selected app directory.
5. After deployment, verify the public app with the supplied data and confirm the input uploaders and downloads work.

A live deployment has **not** been performed as part of this generated package. The calculation modules and tests were run, but the Streamlit UI could not be launched in the build environment because Streamlit was not installed and package installation was blocked by unavailable network/DNS. Install requirements locally, run the app, and verify the UI before submission. Do not share a public link until you deploy and verify it yourself.

## Limitations and safety controls

- This is a prototype and does not replace accounting review, bank confirmation, tax advice, or statutory MSME analysis.
- Shared GSTINs and group-company relationships are not automatically merged.
- PDF extraction/OCR is a preparation-time step; replace extracted CSVs only after review.
- Some payments remain partial or require manual review. A narration/reference match is not proof of settlement.
- Cash reserve is calculated for Northstar only; Coastal funds are not pooled.
- The app has no bank/payment API, no Tally posting, and no ledger-write capability. Every vendor row says no payment was initiated by this app.

See `DECISIONS.md` for the assumptions and unresolved exceptions, and `AI_USE.md` for the AI-use disclosure.


## 1 December 2026 email update
- CN-0042 is explicitly approved by Meera Iyer and applied to INV-0995. Approval provenance and the previous unapproved status are retained in `data/data/credit_notes.csv`; the status transition is separately recorded in `data/data/credit_note_approval_audit.csv`.
- Sharma Packaging is included in the vendor run. Its ₹164,000 claim is compared with two open bills (B-506 ₹164,000 and B-514 ₹98,000; verified total ₹262,000; claim-minus-books difference -₹98,000). Its bank-detail change is marked HIGH RISK and remains unverified. Do not use emailed bank details; verify independently through a previously trusted contact channel.
- The dashboard shows the claimed amount, verified open bills, difference, verification status, recommendation, and hold reason. The application remains strictly read-only.
- `LOOM_VIDEO_SCRIPT.md` provides the requested walkthrough narration.
