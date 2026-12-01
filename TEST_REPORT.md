# Test report — 1 December 2026 update

## Automated tests
- `python -m pytest -q`: **7 passed**.
- `python -m compileall -q app.py reconciliation.py ageing.py vendor_payments.py utils.py tests`: passed.
- CSV outputs regenerated from bundled source inputs.

## Recalculated outputs
- Bank credits: 26.
- Status counts: {'Matched': 11, 'Partial': 6, 'Review required': 5, 'Non-customer credit': 2, 'Reversed': 1, 'Internal transfer': 1}.
- Receivables ageing: 35 invoice rows; total outstanding ₹1,495,202.
- Metro INV-0995: gross ₹525,000; receipt allocation ₹420,000; approved CN-0042 ₹105,000; outstanding ₹0.
- Northstar cash estimate: ₹1,860,750.55; reserve ₹1,000,000; indicative headroom ₹860,750.55.
- Sharma Packaging: claimed ₹164,000; verified open bills ₹262,000 (B-506 ₹164,000 + B-514 ₹98,000); claim-minus-books difference -₹98,000. Both bills are HIGH RISK holds pending independent bank-detail verification.

## Safety checks
- All vendor recommendation rows say payment was NOT INITIATED.
- Sharma's emailed bank-detail change remains unverified and is not used.
- No payment API, Tally posting, or ledger-write functionality is present in the application code.

## Runtime limitation
Streamlit is not installed in the execution environment (`ModuleNotFoundError: streamlit`) and network/DNS access is unavailable for dependency installation. Therefore the UI could not be launched end-to-end here. Python compilation and calculation tests passed; launch locally with `pip install -r requirements.txt` followed by `streamlit run app.py`.
