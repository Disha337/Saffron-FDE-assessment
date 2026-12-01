import streamlit as st, pandas as pd, io
from pathlib import Path
from reconciliation import build_bank
from ageing import build_ageing, nagpur_invoices
from vendor_payments import build_vendor_run

st.set_page_config(page_title='Saffron Valley | Finance Control Desk',page_icon='📊',layout='wide')
st.title('Saffron Valley Foods — Finance Control Desk')
st.caption('Read-only reconciliation and recommendation workspace · As of 30 November 2026')
st.warning('Safety boundary: this application cannot initiate payments, post to Tally, or write to an accounting ledger. All outputs are recommendations for human review.')

with st.sidebar:
    st.header('Input files')
    st.caption('Upload CSV statements/masters. For the initial assessment run, use the supplied files in the data/ folder. Branch invoices are included as extracted records.')
    sales_up=st.file_uploader('Sales register CSV',type='csv')
    cust_up=st.file_uploader('Customer master CSV',type='csv')
    cn_up=st.file_uploader('Credit notes CSV',type='csv')
    north_up=st.file_uploader('Northstar bank CSV',type='csv')
    coastal_up=st.file_uploader('Coastal statement CSV (converted)',type='csv',help='PDF source is provided in data/. Convert its transaction table to CSV using the same columns: Date, Particulars, Txn Ref, Debit, Credit.')
    vendor_up=st.file_uploader('Vendor master CSV',type='csv')
    bills_up=st.file_uploader('Open vendor bills CSV',type='csv')
    branch_up=st.file_uploader('Nagpur branch invoice extract CSV',type='csv')
    supplemental_up=st.file_uploader('Supplemental Northstar transactions CSV',type='csv')
    st.caption('Leave an uploader empty to use the bundled source file. Coastal PDF statements must be converted to the displayed CSV schema before upload; the supplied statement is pre-extracted.')

ROOT=Path(__file__).parent/'data'/'data'
def load(upload, path): return pd.read_csv(upload) if upload else pd.read_csv(path)
try:
    sales=load(sales_up,ROOT/'sales_register_tally_export.csv')
    customers=load(cust_up,ROOT/'customer_master.csv')
    credits=load(cn_up,ROOT/'credit_notes.csv')
    north=load(north_up,ROOT/'northstar_bank_current_ac_01-27nov2026.csv')
    vendors=load(vendor_up,ROOT/'vendor_master.csv')
    bills=load(bills_up,ROOT/'ap_open_bills.csv')
    coastal_path=ROOT/'coastal_bank_collections_nov2026.csv'
    if coastal_up: coastal=pd.read_csv(coastal_up)
    elif coastal_path.exists(): coastal=pd.read_csv(coastal_path)
    else: coastal=pd.DataFrame([
      {'Date':'04/11/26','Particulars':'NEFT VIDARBHA TRADING CO NGP87','Txn Ref':'CSB-001','Debit':0,'Credit':46200},
      {'Date':'12/11/26','Particulars':'NEFT RAJHANS DISTRIBUTORS INV 1021','Txn Ref':'CSB-002','Debit':0,'Credit':42000},
      {'Date':'17/11/26','Particulars':'NEFT GANESH WHOLESALE NGP-0089','Txn Ref':'CSB-003','Debit':0,'Credit':55020},
      {'Date':'24/11/26','Particulars':'NEFT PATIL AND SONS NGP-91','Txn Ref':'CSB-004','Debit':0,'Credit':31360},
      {'Date':'28/11/26','Particulars':'NEFT TRF FROM NORTHSTAR A/C SWEEP','Txn Ref':'CSB-005','Debit':0,'Credit':200000},
      {'Date':'30/11/26','Particulars':'NEFT DECCAN RETAIL CHAIN LTD INV 1032','Txn Ref':'CSB-006','Debit':0,'Credit':188820},
    ])
    extra=[
      {'Date':'28/11/2026','Description':'NEFT CR-VIDARBHA TRADING CO-INV0988 REPAY CHQ 004512','Reference':'NSB-019','Deposit':39900,'Withdrawal':0},
      {'Date':'28/11/2026','Description':'NEFT DR-TRF TO COASTAL A/C 004400771122 SWEEP','Reference':'NSB-D028','Deposit':0,'Withdrawal':200000},
      {'Date':'28/11/2026','Description':'RTGS DR-KISAN AGRO OILS-KAO541','Reference':'NSB-D029','Deposit':0,'Withdrawal':190000},
      {'Date':'30/11/2026','Description':'NEFT CR-OM SAI SUPERMARKETS-BAL INV1023 R KULKARNI','Reference':'NSB-020','Deposit':11500,'Withdrawal':0},
    ]
    branch=nagpur_invoices(branch_up) if branch_up else nagpur_invoices(); all_sales=pd.concat([sales.assign(Source='Tally sales register'),branch],ignore_index=True)
    supplemental=pd.read_csv(supplemental_up) if supplemental_up else pd.read_csv(ROOT/'meera_supplemental_northstar.csv')
    extra=supplemental.rename(columns={'Date':'Date','Description':'Description','Reference':'Reference','Deposit':'Deposit','Withdrawal':'Withdrawal'})[['Date','Description','Reference','Deposit','Withdrawal']].to_dict('records')
    matches=build_bank(north,coastal,all_sales,extra,credits)
    ageing=build_ageing(all_sales,customers,credits,matches)
    vendor_run,cash,spendable=build_vendor_run(bills,vendors,north,supplemental)
except Exception as e:
    st.error(f'Input validation failed: {e}'); st.stop()

c1,c2,c3,c4=st.columns(4)
c1.metric('November bank credits',f"{len(matches):,}")
c2.metric('Matched / partial',f"{matches['Match Status'].isin(['Matched','Partial']).sum():,}")
c3.metric('Receivables outstanding',f"₹{ageing['Outstanding Balance'].sum():,.0f}")
c4.metric('Northstar cash estimate',f"₹{cash:,.0f}")

t1,t2,t3=st.tabs(['Bank reconciliation','Receivables ageing','Vendor recommendations'])
with t1:
    st.subheader('Every November bank credit')
    st.dataframe(matches,use_container_width=True,hide_index=True)
    st.download_button('Download matches.csv',matches.to_csv(index=False).encode(),file_name='matches.csv',mime='text/csv')
with t2:
    st.subheader('Invoice-level receivables')
    st.caption('Credit notes are deducted only when Approved By is populated. Shared-GSTIN customer terms are not inferred.')
    st.dataframe(ageing,use_container_width=True,hide_index=True)
    st.download_button('Download ageing.csv',ageing.to_csv(index=False).encode(),file_name='ageing.csv',mime='text/csv')
with t3:
    st.subheader('Friday payment-run recommendations')
    st.write(f'Estimated Northstar balance after supplied transactions: ₹{cash:,.2f} · Minimum reserve: ₹10,00,000 · Indicative amount above reserve: ₹{spendable:,.2f}')
    sharma = vendor_run[vendor_run['Vendor'].eq('Sharma Packaging')]
    if not sharma.empty:
        sr = sharma.iloc[0]
        st.subheader('Sharma Packaging — claim and bank verification')
        m1, m2, m3 = st.columns(3)
        m1.metric('Vendor claimed outstanding', f"₹{float(sr['Claimed Outstanding']):,.0f}")
        m2.metric('Verified open bill balance', f"₹{float(sr['Verified Open Bills']):,.0f}")
        m3.metric('Claim difference', f"₹{float(sr['Claim vs Verified Difference']):,.0f}")
        st.error('HIGH RISK — bank-detail change NOT VERIFIED. Do not use emailed bank details. Independently confirm through a previously trusted contact channel. Payment remains on hold.')
        st.caption(f"Verification status: {sr['Bank Detail Verification Status']}")
        st.caption(f"Recommendation: {sr['Recommendation']} · Reason: {sr['Reason']}")
    st.dataframe(vendor_run,use_container_width=True,hide_index=True)
    st.download_button('Download friday_payment_run.csv',vendor_run.to_csv(index=False).encode(),file_name='friday_payment_run.csv',mime='text/csv')
