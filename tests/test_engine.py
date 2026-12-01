from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1]))
import pandas as pd
from reconciliation import build_bank
from ageing import build_ageing, nagpur_invoices
from vendor_payments import build_vendor_run

DATA=Path(__file__).parents[1]/'data'/'data'

def load_inputs():
    sales=pd.read_csv(DATA/'sales_register_tally_export.csv').assign(Source='Tally sales register')
    customers=pd.read_csv(DATA/'customer_master.csv')
    credits=pd.read_csv(DATA/'credit_notes.csv')
    north=pd.read_csv(DATA/'northstar_bank_current_ac_01-27nov2026.csv')
    coastal=pd.read_csv(DATA/'coastal_bank_collections_nov2026.csv')
    vendors=pd.read_csv(DATA/'vendor_master.csv')
    bills=pd.read_csv(DATA/'ap_open_bills.csv')
    supplemental=pd.read_csv(DATA/'meera_supplemental_northstar.csv')
    all_sales=pd.concat([sales,nagpur_invoices()],ignore_index=True)
    extra=supplemental[['Date','Description','Reference','Deposit','Withdrawal']].to_dict('records')
    return sales,customers,credits,north,coastal,vendors,bills,supplemental,all_sales,extra

def test_all_november_credits_and_classifications():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    result=build_bank(north,coastal,all_sales,extra,credits)
    assert len(result)==26
    assert (result['Bank Reference']=='NSB-005').sum()==1
    assert result.loc[result['Bank Reference']=='NSB-005','Match Status'].iloc[0]=='Reversed'
    assert result.loc[result['Bank Reference']=='NSB-019','Matched Invoice Number(s)'].iloc[0]=='INV-0988'
    assert result.loc[result['Bank Reference']=='CSB-005','Match Status'].iloc[0]=='Internal transfer'

def test_duplicate_invoice_and_credit_note_treatment():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    matches=build_bank(north,coastal,all_sales,extra,credits)
    ageing=build_ageing(all_sales,customers,credits,matches)
    assert (ageing['Invoice Number']=='INV-1027').sum()==1
    inv1020=ageing[ageing['Invoice Number']=='INV-1020'].iloc[0]
    assert inv1020['Approved Credit Notes']==11200
    inv0995=ageing[ageing['Invoice Number']=='INV-0995'].iloc[0]
    assert inv0995['Approved Credit Notes']==105000  # Meera approved CN-0042 by email on 1-Dec

def test_partial_receipt_and_changed_input_recalculation():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    baseline=build_bank(north,coastal,all_sales,extra,credits)
    csb3=baseline[baseline['Bank Reference']=='CSB-003'].iloc[0]
    assert csb3['Match Status']=='Partial'
    assert csb3['Unallocated Amount']==0
    changed=coastal.copy(); changed.loc[changed['Txn Ref']=='CSB-003','Credit']=50000
    recalculated=build_bank(north,changed,all_sales,extra,credits)
    new= recalculated[recalculated['Bank Reference']=='CSB-003'].iloc[0]
    assert new['Deposit Amount']==50000
    assert new['Amount Allocated']==50000

def test_vendor_reserve_and_read_only_status():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    result,cash,spendable=build_vendor_run(bills,vendors,north,supp)
    assert round(cash,2)==1860750.55
    assert round(spendable,2)==860750.55
    assert result['Execution Status'].str.contains('NOT INITIATED').all()
    assert set(['B-508','B-509']).issubset(set(result[result['Recommendation']=='Hold for review']['Bill Number']))

def test_missing_approval_and_both_bank_sources_are_handled():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    matches=build_bank(north,coastal,all_sales,extra,credits)
    assert set(matches['Bank'])=={'Northstar','Coastal'}
    assert matches.loc[matches['Bank Reference']=='CSB-005','Match Status'].iloc[0]=='Internal transfer'
    vendor_run,_,_=build_vendor_run(bills,vendors,north,supp)
    b510=vendor_run[vendor_run['Bill Number']=='B-510'].iloc[0]
    assert b510['Approval Status']=='Not approved'
    assert b510['Recommendation']=='Hold for review'


def test_meera_email_approval_applies_cn0042_only_to_metro_invoice():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    cn42=credits[credits['CN No']=='CN-0042'].iloc[0]
    assert cn42['Approved By'].startswith('Meera Iyer')
    assert cn42['Approval Status']=='Approved'
    assert cn42['Previous Approval Status'].startswith('Unapproved')
    assert cn42['Approval Updated On']=='2026-12-01'
    matches=build_bank(north,coastal,all_sales,extra,credits)
    ageing=build_ageing(all_sales,customers,credits,matches)
    metro=ageing[ageing['Invoice Number']=='INV-0995'].iloc[0]
    assert metro['Approved Credit Notes']==105000
    assert metro['Outstanding Balance']==0
    assert credits.loc[credits['CN No']=='CN-0041','Approved By'].iloc[0]=='R. Shah (Sales Head)'
    assert credits.loc[credits['CN No']=='CN-0043','Approved By'].iloc[0]=='R. Shah (Sales Head)'
    audit=pd.read_csv(DATA/'credit_note_approval_audit.csv')
    assert len(audit)==1 and audit.iloc[0]['Credit Note']=='CN-0042' and audit.iloc[0]['New Status']=='Approved'

def test_sharma_claim_reconciles_but_high_risk_hold_remains():
    sales,customers,credits,north,coastal,vendors,bills,supp,all_sales,extra=load_inputs()
    result,_,_=build_vendor_run(bills,vendors,north,supp)
    sharma=result[result['Vendor']=='Sharma Packaging'].iloc[0]
    assert sharma['Bill Number']=='B-506'
    assert sharma['Claimed Outstanding']==164000
    assert sharma['Verified Open Bills']==262000
    assert sharma['Claim vs Verified Difference']==-98000
    assert sharma['Bank Detail Risk']=='HIGH RISK'
    assert 'NOT VERIFIED' in sharma['Bank Detail Verification Status']
    assert sharma['Recommendation'].startswith('HOLD')
    assert 'NOT INITIATED' in sharma['Execution Status']
