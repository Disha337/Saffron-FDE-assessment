# AI use disclosure

AI assistance was used during development of this assessment artifact.

- **Code generation:** AI helped draft the modular Python reconciliation, ageing, vendor recommendation, and Streamlit application code. The generated code was then reviewed and adjusted against the supplied source records.
- **Data analysis assistance:** AI helped inspect CSV schemas and rows, extract text from PDFs, and interpret OCR output for scanned invoice NGP-0091. The source ZIP itself was opened and the actual records were inspected; no source values were intentionally invented.
- **Matching logic suggestions:** AI suggested a conservative hierarchy using invoice references, customer-name evidence, duplicate detection, partial allocation, and human-review flags. Known ambiguous cases were explicitly kept out of automatic matching.
- **Debugging:** AI helped identify and correct issues discovered during execution, including reversal handling, payer-name mismatches, partial-payment status, and duplicate-payment allocation.
- **Documentation:** AI assisted with drafting the README, decision log, and this disclosure.

AI did not independently certify the accounting accuracy of the records, confirm customer legal identities, verify bank ownership, decide legal MSME applicability, approve vendor bills, or initiate payments. OCR output and extracted PDF values should be checked by a finance reviewer before operational use. All generated outputs are decision-support artifacts, not accounting entries or payment instructions.
