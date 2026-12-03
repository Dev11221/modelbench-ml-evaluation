import pandas as pd
from fastapi import HTTPException
MAX_ROWS=100_000
MAX_COLUMNS=250
def read_csv(path):
    try:
        df=pd.read_csv(path)
    except Exception as exc:
        raise HTTPException(422,f"Could not parse CSV: {exc}")
    if df.empty: raise HTTPException(422,"CSV must contain at least one data row")
    if len(df)>MAX_ROWS or len(df.columns)>MAX_COLUMNS: raise HTTPException(413,"Dataset exceeds the processing limit (100,000 rows, 250 columns)")
    if df.columns.duplicated().any(): raise HTTPException(422,"Column names must be unique")
    if len(df.columns)<2: raise HTTPException(422,"CSV needs a feature column and a target column")
    return df
def profile(df):
    return {"rows":len(df),"columns":len(df.columns),"duplicates":int(df.duplicated().sum()),"column_metadata":[{"name":str(c),"dtype":str(df[c].dtype),"missing":int(df[c].isna().sum()),"unique":int(df[c].nunique(dropna=True))} for c in df.columns]}
def preview(df,limit=10):
    sample=df.head(limit)
    rows=sample.astype(object).where(pd.notna(sample),None).to_dict(orient="records")
    return {"columns":[str(c) for c in df.columns],"rows":rows}
