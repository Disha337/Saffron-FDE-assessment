from pathlib import Path
import pandas as pd

AS_OF = pd.Timestamp('2026-11-30')

def read_csv(source, required, label):
    df = pd.read_csv(source)
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f'{label}: missing required columns: {missing}')
    return df

def money(x):
    try: return round(float(x), 2)
    except (TypeError, ValueError): return 0.0

def norm(s):
    return ''.join(ch.lower() for ch in str(s or '') if ch.isalnum())

def parse_date(s):
    return pd.to_datetime(s, errors='coerce', dayfirst=True, format='mixed')
