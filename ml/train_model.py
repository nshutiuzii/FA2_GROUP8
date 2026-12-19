"""Alternative reproducible training entry point. The submitted Jupyter notebook is preferred for assessment evidence."""
from pathlib import Path
import os, json
import numpy as np, pandas as pd, joblib
from sqlalchemy import create_engine, URL
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import GroupShuffleSplit, GroupKFold, GridSearchCV
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score, balanced_accuracy_score, accuracy_score

ROOT=Path(__file__).resolve().parents[1]
FEATURES=["semester_1_avg","semester_2_avg","attendance","registered_modules","passed_modules","failed_modules","registered_credits","earned_credits","core_modules_failed","reassessment_modules","previous_repeats","pass_rate","credit_rate","semester_change"]
NUMERIC=FEATURES[:11]
missing_tokens={"","N/A","NA","UNKNOWN","?","-","NULL","NONE","NAN"}

def connect():
    return create_engine(URL.create("mysql+pymysql",username=os.getenv("TRAIN_DB_USER","root"),password=os.getenv("TRAIN_DB_PASSWORD",os.getenv("DB_PASSWORD","")),host=os.getenv("DB_HOST","localhost"),port=int(os.getenv("DB_PORT","3306")),database=os.getenv("TRAIN_DB_NAME","student_promotion_lo2_lab")))

def main():
    engine=connect()
    raw=pd.read_sql("SELECT * FROM student_year_raw",engine)
    modules=pd.read_sql("SELECT * FROM module_result_raw",engine)
    if raw.empty: raise RuntimeError("student_year_raw is empty; import the supplied SQL dataset first")
    df=raw.copy()
    for c in NUMERIC:
        if c not in df: raise ValueError(f"Required source column missing: {c}")
        v=df[c].astype(str).str.strip().str.upper().replace(list(missing_tokens),np.nan)
        v=v.str.rstrip("%").str.replace(",",".",regex=False)
        df[c]=pd.to_numeric(v,errors="coerce")
    df["student_id"]=df["student_id"].fillna("").astype(str).str.strip().str.upper()
    df["academic_year"]=df["academic_year"].fillna("").astype(str).str.strip()
    df["label"]=df["promotion_decision"].fillna("").astype(str).str.strip().str.upper()
    limits={"semester_1_avg":100,"semester_2_avg":100,"attendance":100,"registered_modules":30,"passed_modules":30,"failed_modules":30,"registered_credits":500,"earned_credits":500,"core_modules_failed":30,"reassessment_modules":30,"previous_repeats":20}
    issues=[]
    for idx,row in df.iterrows():
        why=[]
        if not row.student_id or not row.academic_year: why.append("missing student/year key")
        if row.label not in {"PROMOTED","REPEAT","REVIEW"}: why.append("missing or invalid target label")
        for c,hi in limits.items():
            if pd.isna(row[c]) or not 0<=row[c]<=hi: why.append(f"missing/invalid {c}")
        if not pd.isna(row.registered_modules) and not pd.isna(row.passed_modules) and not pd.isna(row.failed_modules) and row.passed_modules+row.failed_modules!=row.registered_modules: why.append("module counts contradict")
        if not pd.isna(row.earned_credits) and not pd.isna(row.registered_credits) and row.earned_credits>row.registered_credits: why.append("earned credits exceed registered credits")
        if why: issues.append((idx,"; ".join(sorted(set(why)))))
    reason=pd.Series("",index=df.index,dtype=object)
    for idx,why in issues: reason.loc[idx]=why
    # All rows for a student-year with conflicting labels are quarantined.
    key_label_count=df.groupby(["student_id","academic_year"],dropna=False)["label"].nunique()
    bad_keys=set(key_label_count[key_label_count>1].index.tolist())
    conflict=df.apply(lambda r:(r.student_id,r.academic_year) in bad_keys,axis=1)
    reason.loc[conflict]=reason.loc[conflict].apply(lambda x:(x+"; " if x else "")+"conflicting labels for student-year")
    eligible=df[reason.eq("")].copy()
    # Duplicate student-year records with identical target: retain one source row; quarantine extras.
    dup=eligible.duplicated(["student_id","academic_year"],keep="first")
    duplicate_rows=eligible.loc[dup].copy(); duplicate_rows["quarantine_reason"]="duplicate student-year record (identical label)"
    clean=eligible.loc[~dup].copy()
    quarantine=df.loc[~reason.eq("")].copy(); quarantine["quarantine_reason"]=reason.loc[~reason.eq("")]
    quarantine=pd.concat([quarantine,duplicate_rows],ignore_index=True)
    print({"raw_rows":len(raw),"clean_rows":len(clean),"quarantined_rows":len(quarantine),"duplicate_extras":len(duplicate_rows)})
    display_cols=["student_id","academic_year","quarantine_reason"]
    display(quarantine[display_cols].head(30))
    # Keep source raw tables untouched; derived tables are explicitly named.
    clean.to_sql("student_year_clean",engine,if_exists="replace",index=False)
    quarantine.to_sql("student_year_quarantine",engine,if_exists="replace",index=False)
    modules.to_sql("module_result_profile_copy",engine,if_exists="replace",index=False)
    X=clean[NUMERIC].astype(float).copy()
    X["pass_rate"]=X.passed_modules/X.registered_modules.replace(0,np.nan)
    X["credit_rate"]=X.earned_credits/X.registered_credits.replace(0,np.nan)
    X["semester_change"]=X.semester_2_avg-X.semester_1_avg
    y=clean.label.reset_index(drop=True); groups=clean.student_id.reset_index(drop=True); X=X.reset_index(drop=True)
    valid=np.isfinite(X.to_numpy(dtype=float)).all(axis=1)
    if not valid.all():
        # Rows with non-finite engineered ratios are ambiguous for the target and quarantined, not imputed in operational records.
        X=X.loc[valid].reset_index(drop=True); y=y.loc[valid].reset_index(drop=True); groups=groups.loc[valid].reset_index(drop=True)
    if y.nunique()<2 or groups.nunique()<6: raise RuntimeError("Need at least 2 target classes and 6 distinct students for grouped train/test and CV")
    tr,te=next(GroupShuffleSplit(n_splits=1,test_size=.2,random_state=42).split(X,y,groups))
    n_splits=min(5,groups.iloc[tr].nunique())
    cv=GroupKFold(n_splits=n_splits)
    candidates={
      "logistic_regression":(LogisticRegression(max_iter=3000,class_weight="balanced"),{"model__C":[0.1,1,10]}),
      "random_forest":(RandomForestClassifier(class_weight="balanced",random_state=42),{"model__n_estimators":[200],"model__max_depth":[4,8,None],"model__min_samples_leaf":[1,3]}),
      "extra_trees":(ExtraTreesClassifier(class_weight="balanced",random_state=42),{"model__n_estimators":[200],"model__max_depth":[4,8,None],"model__min_samples_leaf":[1,3]}),
      "hist_gradient_boosting":(HistGradientBoostingClassifier(random_state=42),{"model__learning_rate":[.05,.1],"model__max_leaf_nodes":[7,15]})}
    pipe=lambda model:Pipeline([("imputer",SimpleImputer(strategy="median",add_indicator=True)),("scaler",StandardScaler()),("model",model)])
    comparison=[]; best_name=None; best_search=None
    baseline=pipe(DummyClassifier(strategy="most_frequent")); baseline.fit(X.iloc[tr],y.iloc[tr]); bp=baseline.predict(X.iloc[te])
    comparison.append({"model":"majority_baseline","cv_macro_f1":None,"train_macro_f1":f1_score(y.iloc[tr],baseline.predict(X.iloc[tr]),average="macro"),"test_macro_f1":f1_score(y.iloc[te],bp,average="macro")})
    for name,(est,param_grid) in candidates.items():
        search=GridSearchCV(pipe(est),param_grid,cv=cv,scoring="f1_macro",n_jobs=-1,return_train_score=True,refit=True)
        search.fit(X.iloc[tr],y.iloc[tr],groups=groups.iloc[tr])
        fitted=search.best_estimator_; comparison.append({"model":name,"cv_macro_f1":search.best_score_,"train_macro_f1":f1_score(y.iloc[tr],fitted.predict(X.iloc[tr]),average="macro"),"best_params":search.best_params_})
        if best_search is None or search.best_score_>best_search.best_score_: best_name,best_search=name,search
    display(pd.DataFrame(comparison))
    model=best_search.best_estimator_; pred=model.predict(X.iloc[te])
    report=classification_report(y.iloc[te],pred,output_dict=True,zero_division=0)
    metrics={"accuracy":accuracy_score(y.iloc[te],pred),"macro_f1":f1_score(y.iloc[te],pred,average="macro"),"balanced_accuracy":balanced_accuracy_score(y.iloc[te],pred),"confusion_matrix":confusion_matrix(y.iloc[te],pred,labels=sorted(y.unique())).tolist(),"classes":sorted(y.unique()),"class_report":report}
    print("Selected model:",best_name); print(json.dumps(metrics,indent=2))
    evaluation_time=pd.Timestamp.now(tz="UTC")
    model_version=f"v{evaluation_time.strftime('%Y%m%d%H%M%S')}"
    evaluation_date=evaluation_time.isoformat()
    bundle={"model":model,"features":FEATURES,"feature_schema":FEATURES,"version":model_version,"model_version":model_version,"algorithm":best_name,"metrics":metrics,"test_metrics":metrics,"evaluation_date":evaluation_date}
    out=ROOT/"backend"/"model.joblib"; joblib.dump(bundle,out)
    metadata={"model_version":model_version,"algorithm":best_name,"evaluation_date":evaluation_date,"feature_schema":FEATURES,"test_metrics":metrics,"note":"Advisory model; probabilities are not guaranteed calibrated."}
    (ROOT/"backend"/"model_metadata.json").write_text(json.dumps(metadata,indent=2))
    # Reload consistency on held-out records.
    loaded=joblib.load(out)["model"]
    assert np.array_equal(loaded.predict(X.iloc[te]),pred)
    print("Saved and reload-verified:",out)

if __name__=="__main__": main()
