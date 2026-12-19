# Technical Report — Student Promotion Decision Support System

## 1. Problem and objective

The college's historical academic records contain missing values, inconsistent text, duplicate student-year rows, invalid ranges and contradictory totals. The system prepares an analysis dataset, compares supervised classifiers and deploys a secure advisory prediction service. It does not enact academic regulations automatically.

## 2. Two-database architecture

- `student_promotion_lo2_lab`: imported lecturer-supplied training schema. The notebook reads raw `student_year_raw` and `module_result_raw` and writes separate derived quality tables. Raw tables are not updated.
- `student_promotion_deployment`: operational application database. It stores authenticated accounts, student profiles, HoD-created modules, unique module enrollments, official marks, dated attendance, predictions, approvals and audit logs.

The web API refuses to start a database connection if the configured deployment database name equals the training database name.

## 3. Data quality and feature engineering

The notebook profiles both raw tables, normalizes numeric values and category labels, detects missing keys and targets, invalid score/credit ranges, contradictory module totals, conflicting student-year labels and duplicate records. Unfixable or ambiguous rows are written to quarantine tables with reasons. Numeric missingness flags are retained in the derived clean dataset. The model excludes names, gender, age, fees balance, arbitrary identifiers, target labels and post-decision timestamps.

The engineered model features are semester 1 and semester 2 averages, attendance, registered/passed/failed modules, registered/earned credits, failed core modules, reassessments, previous repeats, pass rate, credit completion rate and semester change. Imputation is inside the scikit-learn Pipeline and therefore fitted inside grouped training folds only. Live operational records are never imputed; missing mandatory live values block inference.

## 4. Model development and evaluation

The notebook compares a majority baseline and four classifiers: Logistic Regression, Random Forest, Extra Trees and HistGradientBoosting. It uses student-grouped train/test splitting and GroupKFold hyperparameter search to reduce student leakage. The final selected estimator is evaluated once on the untouched hold-out set. The notebook reports accuracy, macro-F1, balanced accuracy, confusion matrix, class-level precision/recall/F1 and support. It saves the preprocessing pipeline and estimator together in `backend/model.joblib` with feature schema and metadata.

Run the notebook against the supplied local MySQL training dataset before submission. This report deliberately does not claim new metric values because the notebook has not been executed against your local MySQL instance in this build environment.

## 5. Deployment and approval governance

The workflow is: HoD creates module and assigns lecturer → student registers → lecturer records attendance and CAT/SA → lecturer submits → HoD verifies and forwards → Registrar or Administrator runs prediction → Registrar confirms or returns → Administrator approves a justified official outcome and publishes → student sees only own published marks and decision.

The backend enforces each transition. In particular, the Administrator approval endpoint checks that the prediction is Registrar-confirmed and current. The UI alone is not trusted. Marks, registrations, attendance and relevant academic-history changes invalidate unapproved or previously published recommendations so they must be rerun and re-reviewed.

## 6. Security and ethics

Passwords are scrypt-hashed; routes use role-based authorization; POST requests require CSRF tokens; SQL is parameterized; sessions are HttpOnly; secrets are read from an uncommitted `.env`; actions are written to audit logs. Student pages query only the authenticated student's records and hide marks/recommendations until publication. Model outputs are advisory, class scores may not be calibrated probabilities, and the institution must apply its official regulations and human appeal process.

## 7. Known validation boundary

Static Python parsing and frontend JSX parsing were completed for this generated project. A complete live integration test still requires your local MySQL databases, model retraining in your Python environment, frontend dependency installation and role-by-role execution of the acceptance checklist in the README.
