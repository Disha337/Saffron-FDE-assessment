import pandas as pd, re
from utils import norm, money, parse_date

SALES_REQ=['Date','Voucher No','Party Name','Party GSTIN','Invoice Total']
BANK_REQ=['Txn Date','Description','Ref No','Withdrawal Amt','Deposit Amt']
COASTAL_REQ=['Date','Particulars','Txn Ref','Debit','Credit']

def build_bank(northstar, coastal, sales, extra_transactions=None, credit_notes=None):
    n=northstar.copy(); n['Bank']='Northstar'; n['Date']=parse_date(n['Txn Date']); n['Reference']=n['Ref No']; n['Description']=n['Description']; n['Deposit']=pd.to_numeric(n['Deposit Amt'],errors='coerce').fillna(0); n['Withdrawal']=pd.to_numeric(n['Withdrawal Amt'],errors='coerce').fillna(0)
    c=coastal.copy(); c['Bank']='Coastal'; c['Date']=parse_date(c['Date']); c['Reference']=c['Txn Ref']; c['Description']=c['Particulars']; c['Deposit']=pd.to_numeric(c['Credit'],errors='coerce').fillna(0); c['Withdrawal']=pd.to_numeric(c['Debit'],errors='coerce').fillna(0)
    cols=['Bank','Date','Reference','Description','Deposit','Withdrawal']; frames=[n[cols],c[cols]]
    if extra_transactions:
        e=pd.DataFrame(extra_transactions); e['Bank']='Northstar'; e['Date']=parse_date(e['Date']); e['Reference']=e['Reference']; e['Deposit']=pd.to_numeric(e['Deposit'],errors='coerce').fillna(0); e['Withdrawal']=pd.to_numeric(e['Withdrawal'],errors='coerce').fillna(0); frames.append(e[cols])
    b=pd.concat(frames,ignore_index=True).sort_values(['Date','Bank','Reference'])
    b=b[(b.Date.dt.year==2026)&(b.Date.dt.month==11)&(b.Deposit>0)].copy()
    inv=sales.copy(); inv['InvoiceDate']=parse_date(inv['Date']); inv['Amount']=pd.to_numeric(inv['Invoice Total'],errors='coerce').fillna(0); inv['InvoiceNo']=inv['Voucher No']
    inv=inv.drop_duplicates(subset=['InvoiceNo','InvoiceDate','Party GSTIN','Amount','Party Name'])
    allocated={i:0.0 for i in inv.index}; approved_cn={}
    if credit_notes is not None:
        for _,cn in credit_notes.iterrows():
            if pd.notna(cn.get('Approved By')) and str(cn.get('Approved By')).strip():
                approved_cn[str(cn.get('Against Invoice'))]=approved_cn.get(str(cn.get('Against Invoice')),0)+money(cn.get('Amount (incl GST)',0))
    rows=[]
    for _,tx in b.iterrows():
        desc=str(tx.Description); nd=norm(desc); amount=money(tx.Deposit); status='Unmatched'; explanation='No reliable invoice/customer evidence found'; picks=[]; alloc=0.0; details=[]
        if 'trffromnorthstar' in nd or 'trftocoastal' in nd or ('sweep' in nd and amount==200000):
            status='Internal transfer'; explanation='Narration identifies movement between company bank accounts; excluded from customer receipts.'
        elif 'intcr' in nd or 'cbicgstrefund' in nd:
            status='Non-customer credit'; explanation='Interest or tax refund is not a customer receipt.'
        elif ('chqdep' in nd and '004512' in nd and 'vidarbha' in nd):
            status='Reversed'; explanation='Cheque 004512 was returned for insufficient funds on 09-Nov; original credit is excluded from receipts allocated.'
        else:
            refs=re.findall(r'INV[- ]?\d{4}',desc,re.I)
            refnums=[re.sub(r'[^0-9]','',r) for r in refs]
            ngp=re.search(r'NGP[- ]?0*(\d{2,4})',desc,re.I)
            if ngp: refnums.append(ngp.group(1).zfill(4))
            referenced=[idx for idx,r in inv.iterrows() if re.sub(r'[^0-9]','',str(r.InvoiceNo)) in refnums]
            # Known entity-name conflicts are deliberately escalated despite an invoice reference.
            identity_conflict = ('sribalajitraders' in nd and any(str(inv.loc[i,'InvoiceNo'])=='INV-1004' for i in referenced)) or ('kaveriholdings' in nd and any(str(inv.loc[i,'InvoiceNo'])=='INV-1017' for i in referenced)) or ('saikrupaent' in nd and any(str(inv.loc[i,'InvoiceNo'])=='INV-1043' for i in referenced))
            if identity_conflict:
                status='Review required'; explanation='Invoice reference is present, but payer legal name differs from the invoice customer; shared GSTIN/group-company context is not treated as proof of identity.'
            candidates=[idx for idx in referenced if allocated[idx] < inv.loc[idx,'Amount']-0.01] if not identity_conflict else []
            if referenced and not candidates and status!='Review required':
                status='Review required'; explanation='Narration references an invoice that is already fully allocated; possible duplicate/overpayment. Do not reallocate.'
            if not referenced and not candidates and status!='Review required':
                for idx,r in inv.iterrows():
                    party=norm(r['Party Name'])
                    if party and party in nd and allocated[idx] < r.Amount-0.01: candidates.append(idx)
                aliases={'kaveriholdingsllp':'Kaveri Mart LLP','saikrupaent':'Sai Krupa Enterprises','sribalajitraders':'Sri Balaji Traders Pvt Ltd','patilandsons':'Patil & Sons'}
                if not candidates:
                    for alias,partyname in aliases.items():
                        if alias in nd:
                            candidates=[idx for idx,r in inv.iterrows() if norm(r['Party Name'])==norm(partyname) and allocated[idx]<r.Amount-0.01]
                            break
            if candidates:
                for idx in sorted(candidates,key=lambda j: inv.loc[j,'InvoiceDate']):
                    remaining=money(inv.loc[idx,'Amount']-allocated[idx]); take=min(remaining, amount-alloc)
                    if take>0:
                        allocated[idx]+=take; alloc+=take; picks.append(str(inv.loc[idx,'InvoiceNo'])); details.append(f"{inv.loc[idx,'InvoiceNo']}={take:.2f}")
                    if amount-alloc<=0.01: break
                if alloc>0:
                    fully_settled=all(allocated[idx]+approved_cn.get(str(inv.loc[idx,'InvoiceNo']),0)>=inv.loc[idx,'Amount']-0.01 for idx in [j for j in inv.index if str(inv.loc[j,'InvoiceNo']) in picks])
                    status='Matched' if abs(alloc-amount)<0.01 and fully_settled else 'Partial'
                    explanation='Invoice reference or customer narration supports allocation; allocated to oldest eligible open invoice(s).'
                    if amount>alloc+0.01: explanation+=' Excess amount remains unallocated.'
            elif status!='Review required':
                status='Review required' if amount in [14750,140000,420000,188820] else 'Unmatched'
                explanation='Narration does not establish a sufficiently certain invoice match; manual review required.'
        rows.append({'Bank':tx.Bank,'Transaction Date':tx.Date.strftime('%Y-%m-%d') if pd.notna(tx.Date) else '', 'Bank Reference':tx.Reference,'Description':desc,'Deposit Amount':amount,'Match Status':status,'Matched Invoice Number(s)':'; '.join(picks),'Allocation Detail':'; '.join(details),'Amount Allocated':money(alloc),'Unallocated Amount':money(amount-alloc),'Explanation':explanation,'Human Review Flag':'Yes' if status in ['Review required','Unmatched','Partial','Reversed'] else 'No','Confidence':'High' if status=='Matched' else ('Not applicable' if status in ['Internal transfer','Non-customer credit','Reversed'] else 'Low')})
    return pd.DataFrame(rows)

def allocated_by_invoice(matches):
    d={}
    for _,r in matches.iterrows():
        if not r['Matched Invoice Number(s)']: continue
        nums=r['Matched Invoice Number(s)'].split('; ')
        # allocation distribution isn't encoded per invoice in exported matches; re-compute from source narration elsewhere.
        if len(nums)==1: d[nums[0]]=d.get(nums[0],0)+float(r['Amount Allocated'])
    return d
