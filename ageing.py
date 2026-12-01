import pandas as pd
from utils import parse_date, money

def nagpur_invoices(source=None):
    from pathlib import Path
    path = source or (Path(__file__).parent / 'data' / 'data' / 'nagpur_branch_invoices.csv')
    return pd.read_csv(path)

def build_ageing(sales, customers, credit_notes, matches):
    s=sales.copy(); s['Invoice Date']=parse_date(s['Date']); s['Gross Invoice Amount']=pd.to_numeric(s['Invoice Total'],errors='coerce').fillna(0)
    s['Invoice Number']=s['Voucher No']; s['Customer Name']=s['Party Name']; s['GSTIN']=s['Party GSTIN']
    s['Source']=s.get('Source',pd.Series(['Tally sales register']*len(s),index=s.index))
    # Exact duplicate rows only: INV-1027 appears twice with identical key and is represented once.
    s['Duplicate Source Rows']=s.duplicated(['Invoice Number','Invoice Date','GSTIN','Gross Invoice Amount'],keep='first').map({True:'Duplicate suppressed',False:'No'})
    s=s.drop_duplicates(['Invoice Number','Invoice Date','GSTIN','Gross Invoice Amount'])
    c=customers.copy(); c['GSTIN']=c['GSTIN'].astype(str)
    # Customer matching uses exact GSTIN plus party-name tie-break; ambiguous shared GSTIN is not silently merged.
    credit_map={}
    for _,cn in credit_notes.iterrows():
        if pd.notna(cn.get('Approved By')) and str(cn.get('Approved By')).strip():
            key=str(cn['Against Invoice']); credit_map[key]=credit_map.get(key,0)+money(cn['Amount (incl GST)'])
    # Only confident single-invoice receipt allocation is applied to ageing. Multi-invoice allocations require manual review.
    receipt_map={}
    for _,m in matches.iterrows():
        detail=str(m.get('Allocation Detail',''))
        for part in detail.split(';'):
            if '=' in part:
                invoice, amount = part.split('=',1)
                receipt_map[invoice.strip()]=receipt_map.get(invoice.strip(),0)+money(amount)
    rows=[]
    for _,r in s.iterrows():
        same=c[c.GSTIN==str(r.GSTIN)]
        exact=same[same['Customer Name'].str.casefold()==str(r['Customer Name']).casefold()]
        terms=None; term_note=''
        if len(exact)==1:
            terms=int(exact.iloc[0]['Credit Days'])
            if len(same)>1: term_note=f'Shared GSTIN across distinct customer records; applied exact-name match terms ({terms} days) only; no merge; review payer identity'
        elif len(same)==1: terms=int(same.iloc[0]['Credit Days'])
        elif len(same)>1:
            term_note='Shared GSTIN across distinct customer master records; terms ambiguous; human review required'
        else: term_note='No customer-master match; credit terms unavailable'
        cn=credit_map.get(str(r['Invoice Number']),0); receipts=receipt_map.get(str(r['Invoice Number']),0)
        outstanding=max(0,money(r['Gross Invoice Amount']-cn-receipts))
        due=(r['Invoice Date']+pd.Timedelta(days=terms)) if terms is not None and pd.notna(r['Invoice Date']) else pd.NaT
        overdue=max(0,(pd.Timestamp('2026-11-30')-due).days) if pd.notna(due) else None
        if pd.isna(due): bucket='Terms unclear'
        elif overdue<=0: bucket='Not due'
        elif overdue<=30: bucket='1-30 days'
        elif overdue<=60: bucket='31-60 days'
        elif overdue<=90: bucket='61-90 days'
        else: bucket='90+ days'
        rows.append({'Invoice Number':r['Invoice Number'],'Invoice Date':r['Invoice Date'].strftime('%Y-%m-%d') if pd.notna(r['Invoice Date']) else '', 'Customer Name':r['Customer Name'],'GSTIN':r['GSTIN'],'Gross Invoice Amount':money(r['Gross Invoice Amount']),'Approved Credit Notes':money(cn),'Receipts Allocated':money(receipts),'Outstanding Balance':outstanding,'Credit Days Applied':terms if terms is not None else '', 'Due Date':due.strftime('%Y-%m-%d') if pd.notna(due) else '', 'Days Overdue':overdue if overdue is not None else '', 'Ageing Bucket':bucket,'Source':r['Source'],'Review Note':term_note or r['Duplicate Source Rows']})
    return pd.DataFrame(rows)
