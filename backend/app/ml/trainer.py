import time
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix, roc_auc_score, roc_curve, auc
ALGORITHMS={"Logistic Regression":LogisticRegression(max_iter=1000),"Decision Tree":DecisionTreeClassifier(random_state=42),"Random Forest":RandomForestClassifier(n_estimators=120,random_state=42,n_jobs=-1)}
def train_models(df,target,algorithms,test_size=.2,random_state=42):
    if target not in df.columns: raise ValueError("Target column does not exist")
    data=df.dropna(subset=[target]).copy(); y=data.pop(target)
    if y.nunique()<2: raise ValueError("Target must contain at least two classes")
    if y.nunique()>50: raise ValueError("Target has more than 50 classes; classification is limited to 50")
    if len(data)<10: raise ValueError("At least 10 complete target rows are required")
    enc=LabelEncoder(); y=enc.fit_transform(y.astype(str)); counts=np.bincount(y)
    stratify=y if counts.min()>=2 and int(round(len(y)*test_size))>=len(counts) and len(y)-int(round(len(y)*test_size))>=len(counts) else None
    X_train,X_test,y_train,y_test=train_test_split(data,y,test_size=test_size,random_state=random_state,stratify=stratify)
    numeric=data.select_dtypes(include=[np.number]).columns.tolist(); categorical=[c for c in data.columns if c not in numeric]
    results=[]; n_classes=len(enc.classes_)
    for name in algorithms:
        if name not in ALGORITHMS: raise ValueError(f"Unsupported algorithm: {name}")
        transformers=[]
        if numeric: transformers.append(("numeric",Pipeline([("imputer",SimpleImputer(strategy="median",keep_empty_features=True)),("scale",StandardScaler())]),numeric))
        if categorical: transformers.append(("categorical",Pipeline([("imputer",SimpleImputer(strategy="most_frequent",keep_empty_features=True)),("encode",OneHotEncoder(handle_unknown="ignore",max_categories=100))]),categorical))
        prep=ColumnTransformer(transformers,remainder="drop")
        estimator=clone(ALGORITHMS[name])
        pipe=Pipeline([("preprocess",prep),("classifier",estimator)])
        start=time.perf_counter(); pipe.fit(X_train,y_train); elapsed=time.perf_counter()-start
        pred=pipe.predict(X_test); metrics={"accuracy":float(accuracy_score(y_test,pred)),"precision_macro":float(precision_score(y_test,pred,average="macro",zero_division=0)),"precision_weighted":float(precision_score(y_test,pred,average="weighted",zero_division=0)),"recall_macro":float(recall_score(y_test,pred,average="macro",zero_division=0)),"recall_weighted":float(recall_score(y_test,pred,average="weighted",zero_division=0)),"f1_macro":float(f1_score(y_test,pred,average="macro",zero_division=0)),"f1_weighted":float(f1_score(y_test,pred,average="weighted",zero_division=0))}
        cm=confusion_matrix(y_test,pred,labels=range(n_classes)).tolist(); roc=None
        try:
            probs=pipe.predict_proba(X_test)
            if n_classes==2:
                metrics["roc_auc"]=float(roc_auc_score(y_test,probs[:,1])); fpr,tpr,_=roc_curve(y_test,probs[:,1]); roc={"curves":[{"label":str(enc.classes_[1]),"fpr":fpr.tolist(),"tpr":tpr.tolist()}]}
            else:
                # Macro one-vs-rest; classes absent from this test split make AUC undefined.
                if set(np.unique(y_test))==set(range(n_classes)):
                    per=[]; curves=[]
                    for i,label in enumerate(enc.classes_):
                        fpr,tpr,_=roc_curve((y_test==i).astype(int),probs[:,i]); per.append(auc(fpr,tpr)); curves.append({"label":str(label),"fpr":fpr.tolist(),"tpr":tpr.tolist()})
                    metrics["roc_auc_macro_ovr"]=float(np.mean(per)); roc={"curves":curves}
        except (ValueError,AttributeError): pass
        importance=None
        model=pipe.named_steps["classifier"]
        if hasattr(model,"feature_importances_"):
            try:
                names=pipe.named_steps["preprocess"].get_feature_names_out(); vals=model.feature_importances_; importance=sorted([{"feature":str(f),"importance":float(v)} for f,v in zip(names,vals)],key=lambda x:x["importance"],reverse=True)[:20]
            except Exception: importance=None
        results.append({"algorithm":name,"metrics":metrics,"confusion_matrix":cm,"class_labels":[str(x) for x in enc.classes_],"roc_data":roc,"feature_importance":importance,"training_time":float(elapsed)})
    return results
