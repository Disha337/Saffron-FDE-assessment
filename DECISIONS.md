# Decision log — Saffron Valley Foods

**Reporting cut-off:** 30 November 2026  
**Purpose:** Read-only finance visibility and recommendations. No payment, accounting-posting, or ledger-write capability is included.

## Source inventory and transformations

The supplied ZIP contains seven CSV files and five PDFs (one Coastal statement and four Nagpur invoices, one scanned). CSV headers and types were inspected. Coastal's PDF table was transcribed into `data/data/coastal_bank_collections_nov2026.csv`. The four Nagpur invoice details were extracted into `data/data/nagpur_branch_invoices.csv`; NGP-0091 required OCR. OCR output was reviewed against the rendered page before entering the extracted values. Meera's four additional Northstar transactions are held separately in `meera_supplemental_northstar.csv` so their provenance remains visible.

The app treats these extracted CSVs as replaceable inputs. If a source PDF changes, re-extract/review it and replace the corresponding CSV; the app does not run OCR on arbitrary uploads.

## Matching methodology

1. Include every November credit from Northstar and Coastal, plus the four separately supplied Northstar entries.
2. Exclude no credit from the transaction table. Classify interest and GST refund as `Non-customer credit`; classify the Northstar-to-Coastal sweep as `Internal transfer`.
3. Use invoice reference first, then exact customer-name evidence in the narration. Known legal-name mismatches are escalated even if an invoice number is present.
4. Allocate to the oldest open invoice(s) for a named customer where a narration identifies the customer but not a single invoice. Never allocate more than the open invoice amount.
5. A transaction is `Matched` only when its deposit is allocated and the referenced invoice(s) are fully settled after approved credit notes. If only part of an invoice is settled, label it `Partial`.
6. Amounts left over, ambiguous customer identities, unknown payer narration, and possible duplicate payments are flagged for human review. Confidence is intentionally conservative; the engine does not claim 100% automation.

### Specific bank exceptions

- **NSB-005 / cheque 004512:** The 7-Nov deposit is marked `Reversed` because the 9-Nov statement records a cheque return for insufficient funds.
- **NSB-019:** The 28-Nov ₹39,900 repayment is matched to INV-0988. It is not treated as the reversed original cheque.
- **NSB-013:** A second ₹73,500 credit references INV-1012, already fully allocated by NSB-004. It is flagged as a possible duplicate/overpayment and not reallocated to unrelated Patil invoices.
- **NSB-001:** Sri Balaji Traders Pvt Ltd narration references INV-1004, whose sales-register party is Shree Balaji Traders. The shared GSTIN is not sufficient proof to merge identities; review required.
- **NSB-010:** Kaveri Holdings LLP is described in the customer master as a group company of Kaveri Mart LLP. The invoice reference alone is not treated as proof that the payer is the invoice customer; review required.
- **NSB-016:** The Sai Krupa narration references INV-1043, which belongs to Nandi Foods. This name/reference conflict is escalated rather than auto-matched.
- **NSB-012:** UPI payer Ramesh K has no reliable invoice/customer mapping; review required.
- **NSB-006 and NSB-018:** Interest and GST refund are non-customer credits.
- **CSB-005:** ₹200,000 sweep receipt into Coastal is internal movement, not customer revenue.
- **CSB-003:** ₹55,020 is a partial receipt against NGP-0089; ₹2,000 remains outstanding.
- **NSB-017:** ₹420,000 against INV-0995 was partial in the original 30-Nov run. After Meera’s 1-Dec approval of CN-0042 for ₹105,000, the invoice is fully covered by the receipt plus approved credit note.
- **NSB-009, NSB-014, CSB-006 and NSB-020:** Narration/amount evidence supports allocation, but the invoice balance is not fully settled; these remain partial.

## Receivables ageing

- The ageing cut-off is 30-Nov-2026. Due date = invoice date + the exact customer-master credit days. Ageing buckets are `Not due`, `1-30 days`, `31-60 days`, `61-90 days`, `90+ days`, and `Terms unclear`.
- Only credit notes with a non-empty `Approved By` are deducted. CN-0041 (₹11,200) and CN-0043 (₹3,150) qualify. CN-0042 (₹105,000) was excluded in the original 30-Nov assessment because its approver field was blank. On 1-Dec-2026, Meera Iyer explicitly approved it by email for short supply against Metro FreshMart invoice INV-0995. The credit-note source row now records Meera as approver, the email approval source/date, and the previous unapproved status; a separate credit_note_approval_audit.csv event records the change. CN-0042 is now deducted from INV-0995. CN-0041 and CN-0043 remain unchanged.
- INV-1027 occurs twice with identical invoice number, date, GSTIN, party, and total. One row is retained to prevent double counting; this is an exact duplicate suppression, not a general rule to merge all repeated invoice numbers.
- Shree Balaji Traders and Sri Balaji Traders Pvt Ltd share GSTIN `27AAJFS2231K1Z3`, but have different customer codes and credit days (30 vs 45). Both master records are preserved. The relevant payer/invoice conflict is left for human review; no customer merge is performed.
- NGP-0087, NGP-0089, NGP-0090 and NGP-0091 are included as separate invoice records from the branch PDFs. NGP-0091 is OCR-derived. The invoice records are included once; bank receipts are applied to those invoice IDs where evidence supports it.
- If customer identity or credit terms cannot be resolved, the ageing row shows `Terms unclear` rather than inventing terms.

## Vendor payment recommendations

- Due date is calculated from bill date plus the vendor-master contractual payment term. This is a working interpretation of the provided data, not a legal opinion.
- Bills without `Approved By` are held. B-508 and B-509 share vendor invoice DL/1187 and amount ₹42,500; both are held pending duplicate resolution.
- Sharma Packaging is included in friday_payment_run.csv. Its claimed outstanding is ₹164,000; the supplied AP register contains B-506 / SP/7802 for ₹164,000 and B-514 / SP/7841 for ₹98,000, a total of ₹262,000. The claim is therefore ₹98,000 below the verified open-bill total (claim minus books = -₹98,000). A separate ₹145,600 debit on 1-Nov references bill 7781 and is not netted against either open bill. The bank-detail change request is HIGH RISK: the vendor master records a suspiciously misspelled sender domain, new account ending 9921, and prior account ending 4410. The emailed details must not be used until independently verified by callback through a previously trusted contact channel. Both B-506 and B-514 remain on hold; inclusion in the recommendation report is not payment approval.
- Rathi Chillies is held because GRN 5120 records 46 of 50 bags. Obtain a corrected GRN/credit note or written acceptance before paying the disputed amount.
- Nashik Spice Mills and Sharma Packaging are treated as Udyam-registered based on the assessment instructions even though their vendor-master MSME field says `Unknown`. Rathi Chillies is treated as `Yes (Micro)` from the master and assessment. No assumption of a blanket 60-day extension is made; MSME statutory deadline applicability should be verified by finance/legal.
- Kisan Agro Oils' vendor master lists 2% discount within 10 days. The KAO/541 bill date is 5-Nov; by the 30-Nov cut-off the discount window has passed. Its ₹190,000 Northstar debit on 28-Nov is flagged as already paid per bank statement and should be reconciled, not paid again.
- Nashik Spice Mills B-503 matches the ₹286,000 Northstar debit referencing PO 3312 and is flagged as already paid per bank statement.
- Sharma Packaging's 1-Nov debit references bill 7781 for ₹145,600, which does not match open bills SP/7802 or SP/7841. It is not automatically applied to either B-506 or B-514; finance should reconcile the difference and invoice reference.
- Cash estimate uses the 27-Nov Northstar closing balance plus the four supplied transactions, yielding ₹18,60,750.55. A minimum ₹10,00,000 reserve is held back, leaving indicative headroom ₹8,60,750.55. This is a Northstar-only estimate; Coastal's separate balance is not pooled into it. No payment is scheduled automatically.
- Proposed payment dates remain blank/not proposed because approvals, bank verification, MSME statutory treatment, and disputed items require human decisions.

## Generated result snapshot

The updated generated reports contain 26 bank credits: 11 matched, 6 partial, 5 review required, 2 non-customer credits, 1 reversed cheque, and 1 internal transfer. Invoice ageing contains 35 invoice rows with total outstanding of ₹14,95,202 after applying CN-0042. The Northstar cash estimate is ₹18,60,750.55; after the ₹10 lakh reserve, indicative headroom is ₹8,60,750.55. These figures are generated from the supplied dataset and the rules above, not independently certified account balances.

## Automation boundary and unresolved exceptions

Automated: schema checks, transaction consolidation, reference/name matching, capped allocations, exact duplicate suppression, approved-credit-note deduction, invoice ageing, due-date calculation, cash-reserve arithmetic, and recommendation flags.

Human review: shared-GSTIN/legal-entity resolution, group-company payer confirmation, ambiguous UPI receipts, repeated/overpaid receipts, disputed GRNs, suspicious bank-detail changes, legal MSME deadline interpretation, unapproved bills, payment release, and reconciliation of bank debits to vendor settlements.

The application is strictly read-only. It contains no payment API, bank connector, Tally integration, ledger writer, or payment execution action.


## 1-Dec-2026 email update from Meera Iyer

- **CN-0042 approval change:** Meera Iyer explicitly approved CN-0042 for ₹105,000 due to short supply. The credit applies to Metro FreshMart Retail Pvt Ltd invoice INV-0995. The invoice gross amount is ₹525,000 and the bank receipt NSB-017 allocated ₹420,000; after the newly approved credit note, the calculated outstanding is ₹0. Before the email approval the remaining receivable was ₹105,000. The source credit-note row retains the previous status and captures approver, approval source, and approval date; `data/data/credit_note_approval_audit.csv` records the transition. No other credit-note status was changed.
- **Sharma Packaging claim:** Meera reports a claim of ₹164,000 and possible supply disruption. AP open bills B-506 / SP/7802 (₹164,000) and B-514 / SP/7841 (₹98,000) total ₹262,000. The claim is ₹98,000 below the verified open-bill total (claim minus books = -₹98,000). The separate ₹145,600 bank debit references bill 7781; absent invoice-level linkage it is not deducted from either SP/7802 or SP/7841.
- **Bank-change risk:** Sharma's requested new account ending 9921 came through a suspiciously misspelled email domain; the old account ending 4410 is recorded only as historical reference. Treat the change as HIGH RISK and independently verify using a previously trusted contact channel. Do not rely on reply-to details or the new email's contact information. No new bank details are adopted in the application.
- **Recommendation:** B-506 and B-514 both appear in the vendor recommendation report with claimed amount, verified open bill amount, difference, bank verification status, HIGH RISK flag, hold reason, and an explicit NOT INITIATED status. The potential supply interruption is context for urgency, not a reason to bypass controls.
- **Safety:** The application remains a read-only control desk. It has no payment execution, bank transfer, Tally posting, or ledger-write capability. A human finance approver must complete all independent verification and any payment outside this application under the organisation's controls.
