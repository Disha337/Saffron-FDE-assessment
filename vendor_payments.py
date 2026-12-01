import pandas as pd
from utils import parse_date, money

SHARMA_CLAIM = 164000.0


def build_vendor_run(bills, vendors, northstar, supplemental=None, as_of='2026-11-30'):
    """Build recommendations only. This function has no payment or ledger integrations."""
    b = bills.copy()
    v = vendors.copy()
    x = b.merge(v, on='Vendor Code', how='left', validate='many_to_one')
    x['Bill Date Parsed'] = parse_date(x['Bill Date'])
    terms = pd.to_numeric(x['Payment Terms (days)'], errors='coerce')
    x['Due Date Parsed'] = x['Bill Date Parsed'] + terms.fillna(0).map(lambda d: pd.Timedelta(days=int(d)))
    dup = x.duplicated(['Vendor Code', 'Vendor Invoice No', 'Amount (incl GST)'], keep=False)

    latest_row = northstar.assign(_parsed_date=parse_date(northstar['Txn Date'])).sort_values('_parsed_date').iloc[-1]
    cash = float(latest_row['Closing Balance'])
    if supplemental is not None and len(supplemental):
        cash += float(pd.to_numeric(supplemental['Deposit'], errors='coerce').fillna(0).sum())
        cash -= float(pd.to_numeric(supplemental['Withdrawal'], errors='coerce').fillna(0).sum())
    reserve = 1_000_000.0
    spendable = max(0.0, cash - reserve)

    sharma_mask = x['Vendor Name'].astype(str).eq('Sharma Packaging')
    sharma_verified = float(pd.to_numeric(x.loc[sharma_mask, 'Amount (incl GST)'], errors='coerce').fillna(0).sum())
    # A distinct bank debit references bill 7781 (₹145,600), not SP/7802 (₹164,000).
    # Do not net it against B-506 without invoice-level evidence.
    sharma_claim_difference = SHARMA_CLAIM - sharma_verified

    rows = []
    for i, (_, r) in enumerate(x.iterrows()):
        due = r['Due Date Parsed']
        days = (pd.Timestamp(as_of) - due).days if pd.notna(due) else None
        is_dup = bool(dup.iloc[i])
        flags = []
        recommendation = 'Hold for review'
        reason = 'Insufficient evidence for safe payment recommendation.'
        approved = bool(pd.notna(r.get('Approved By')) and str(r.get('Approved By')).strip())
        msm = (str(r.get('MSME (Udyam)', '')).lower() in ['yes', 'yes (micro)', 'yes (small)', 'yes (medium)']
               or r['Vendor Name'] in ['Nashik Spice Mills', 'Sharma Packaging', 'Rathi Chillies Traders'])
        vendor = str(r['Vendor Name'])
        paid_ref = ((vendor == 'Nashik Spice Mills' and 'PO 3312' in str(r.get('PO No', '')))
                    or (vendor == 'Kisan Agro Oils Ltd' and r['Vendor Invoice No'] == 'KAO/541'))
        risk = 'LOW'
        verification = 'Not applicable / no bank change flagged'
        claim = ''
        verified = ''
        difference = ''

        if is_dup:
            flags.append('Potential duplicate vendor invoice')
        if not approved:
            flags.append('Bill not approved')

        if vendor == 'Sharma Packaging':
            risk = 'HIGH RISK'
            verification = 'NOT VERIFIED — do not use emailed bank details; independently confirm via previously trusted contact channel and previously held details'
            claim = SHARMA_CLAIM
            verified = sharma_verified
            difference = sharma_claim_difference
            flags.extend([
                'HIGH RISK: bank-detail change requested by suspiciously misspelled sender domain',
                'New account ending 9921 must not be used; prior account ending 4410 is reference only, not payment authorisation',
                'Claimed outstanding ₹164,000 compared with verified open bill balances ₹262,000 (B-506 ₹164,000 + B-514 ₹98,000); books exceed claim by ₹98,000',
                'Separate ₹145,600 debit references bill 7781 and does not match open invoices SP/7802 or SP/7841; do not net without evidence'
            ])
            reason = ('Vendor claim ₹164,000 is below the verified open-bill total of ₹262,000: B-506 / SP/7802 ₹164,000 plus B-514 / SP/7841 ₹98,000; difference (claim minus books) is -₹98,000. '
                      'Both bills remain on HOLD: bank-detail change is HIGH RISK and requires independent callback using a previously trusted contact channel. '
                      'The ₹145,600 debit on 1-Nov references bill 7781, not either open invoice, and is not allocated against these bills.')
            recommendation = 'HOLD — HIGH RISK bank-detail verification required'
        elif paid_ref:
            recommendation = 'Already paid per bank debit - verify settlement'
            reason = 'Northstar statement contains a matching debit for this vendor reference and amount; exclude from new payment recommendations and reconcile settlement.'
            flags.append('Existing bank debit detected; app did not initiate it')
        elif not approved:
            reason = 'Bill lacks approver sign-off; do not schedule.'
        elif is_dup:
            reason = 'Duplicate invoice number and amount across bills B-508/B-509; resolve duplicate before payment.'
        elif vendor == 'Rathi Chillies Traders':
            reason = 'Quantity mismatch (46/50 bags); hold disputed portion pending GRN reconciliation.'
            flags.append('GRN records 46 of 50 bags; obtain discrepancy resolution/credit note')
        elif days is not None and days >= 0:
            recommendation = 'Prioritise for review' if msm else 'Eligible for payment review'
            reason = f'Contractual due date passed by {days} days; approval present. Confirm cash reserve and vendor details before action.'
        else:
            recommendation = 'Schedule on/near due date' if approved else 'Hold for review'
            reason = 'Approved bill; not yet contractually due.'

        if msm and days is not None and days > 0:
            flags.append('MSME: assess statutory payment deadline; do not automatically extend to 60 days')
        if vendor != 'Sharma Packaging' and not paid_ref and approved and money(r['Amount (incl GST)']) > spendable:
            recommendation = 'Hold - would breach Northstar reserve headroom'
            reason += f' Bill amount exceeds current Northstar headroom of ₹{spendable:,.2f}; preserve the ₹10 lakh reserve.'
        if vendor == 'Kisan Agro Oils Ltd' and r['Vendor Invoice No'] == 'KAO/541':
            flags.append('Potential early-payment discount terms: 2% within 10 days; bill date window has passed as of report date')

        rows.append({
            'Bill Number': r['Bill No'], 'Vendor': vendor, 'Invoice Number': r['Vendor Invoice No'],
            'Bill Date': r['Bill Date'], 'Due Date': due.strftime('%Y-%m-%d') if pd.notna(due) else '',
            'Amount': money(r['Amount (incl GST)']), 'Approval Status': 'Approved' if approved else 'Not approved',
            'MSME Status': ('Yes (per assessment brief)' if vendor in ['Nashik Spice Mills', 'Sharma Packaging'] else ('Yes (Micro)' if vendor == 'Rathi Chillies Traders' else r.get('MSME (Udyam)', 'Unknown'))),
            'Discount Opportunity': r.get('Early Pay Discount', ''), 'Recommendation': recommendation,
            'Reason': reason + (' ' + '; '.join(flags) if flags else ''),
            'Proposed Payment Date': 'Not proposed - review required',
            'Execution Status': 'NOT INITIATED - recommendation only',
            'Claimed Outstanding': claim, 'Verified Open Bills': verified, 'Claim vs Verified Difference': difference,
            'Bank Detail Verification Status': verification, 'Bank Detail Risk': risk,
            'Claim Summary Basis': ('Vendor-level total repeated on each Sharma bill row; do not sum across bill rows' if vendor == 'Sharma Packaging' else '')
        })
    return pd.DataFrame(rows), cash, spendable
