from app.ml.trainer import train_models
import pandas as pd

def test_multiclass_pipeline_handles_missing_numeric_and_categorical_features():
    rows=[]
    for label in ('alpha','beta','gamma'):
        for i in range(12):
            rows.append({'measurement':float(i) if i!=0 else None,'group':None if i==1 else ('x' if i%2 else 'y'),'target':label})
    results=train_models(pd.DataFrame(rows),'target',['Logistic Regression','Decision Tree','Random Forest'],.25,42)
    assert len(results)==3
    for run in results:
        assert len(run['confusion_matrix'])==3
        assert run['metrics']['accuracy']>=0
        assert 'roc_auc_macro_ovr' in run['metrics']
        assert run['roc_data'] and len(run['roc_data']['curves'])==3
        assert run['class_labels']==['alpha','beta','gamma']
