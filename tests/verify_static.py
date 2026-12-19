"""Static contract checks; these are not a replacement for live MySQL acceptance tests."""
from pathlib import Path
import ast, json
ROOT=Path(__file__).resolve().parents[1]
for file in [ROOT/'backend/app.py', ROOT/'backend/create_admin.py', ROOT/'ml/train_model.py']:
    ast.parse(file.read_text(encoding='utf-8'))
notebook=json.loads((ROOT/'ml/train.ipynb').read_text(encoding='utf-8'))
for index,cell in enumerate(notebook['cells']):
    if cell['cell_type']=='code': ast.parse(''.join(cell['source']))
app=(ROOT/'backend/app.py').read_text(encoding='utf-8')
schema=(ROOT/'backend/deploy.sql').read_text(encoding='utf-8')
table=(ROOT/'frontend/src/Table.jsx').read_text(encoding='utf-8')
score_utils=(ROOT/'frontend/src/classScores.js').read_text(encoding='utf-8')
pages=(ROOT/'frontend/src/pages.js').read_text(encoding='utf-8')
frontend_app=(ROOT/'frontend/src/App.jsx').read_text(encoding='utf-8')
model_info=(ROOT/'frontend/src/ModelInfo.jsx').read_text(encoding='utf-8')
training=(ROOT/'ml/train_model.py').read_text(encoding='utf-8')
model_metadata=json.loads((ROOT/'backend/model_metadata.json').read_text(encoding='utf-8'))
bootstrap=(ROOT/'backend/create_admin.py').read_text(encoding='utf-8')
checks={
 'five roles': all(f"'{role}'" in schema for role in ['admin','registrar','lecturer','hod','student']),
 'separate deployment database': 'student_promotion_deployment' in schema and 'student_promotion_lo2_lab' not in schema,
 'enrollment relationship': 'CREATE TABLE IF NOT EXISTS enrollments' in schema,
 'attendance sessions and records': 'CREATE TABLE IF NOT EXISTS attendance_sessions' in schema and 'CREATE TABLE IF NOT EXISTS attendance_records' in schema,
 'CAT/SA constraints': 'cat BETWEEN 0 AND 40' in schema and 'sa BETWEEN 0 AND 60' in schema,
 'lecturer attendance endpoint': '@action("/attendance/save","lecturer")' in app,
 'registrar confirmation endpoint': '@action("/predictions/review","registrar")' in app,
 'admin approval endpoint': '@action("/predictions/approve","admin")' in app,
 'approval gate requires registrar confirmation': 'p["status"]!="CONFIRMED" or not p["registrar_confirmed_by"]' in app,
 'student dashboard includes audited published decisions even if legacy status is stale': "status='PUBLISHED'" in app and 'registrar_confirmed_at IS NOT NULL' in app and 'admin_approved_at IS NOT NULL' in app and 'published_at IS NOT NULL' in app,
 'marks entry includes attendance date and status': '["cat","sa","session_date","attendance_status"]' in app,
 'mark and attendance save in one transaction': 'INSERT INTO attendance_records(session_id,enrollment_id,status,marked_by)' in app and 'transaction(work); return "Draft marks and attendance saved together"' in app,
 'mark submission blocked without attendance': 'if not r["attendance_recorded"]' in app,
 'HOD has an explicit forwarding action': '"Forward to both"' in app and 'both Registrar and Administrator' in app,
 'tables show actions present on non-first rows': 'rows.flatMap(r=>Object.keys(r))' in table and "k==='action'" in table,
 'prediction tables include every student latest status': 'def student_dashboard_rows()' in app and 'LEFT JOIN predictions p ON p.id=(' in app and 'MAX(p2.id)' in app,
 'latest predictions are listed once per student': 'LEFT JOIN predictions p ON p.id=(' in app and 'ORDER BY s.reg_no"""' in app,
 'admin overview prioritizes predictions and has a dedicated student page': "blocks:['Predictions and approval','HoD-forwarded marks']" in pages and "id:'students',label:'Students'" in pages and "blocks:['Students']" in pages,
 'admin student roster explains repeat history and batch prediction': 'verified prior academic history' in pages and '"repeats","reassessments","department"' in app and 'Run batch predictions' in app,
 'student dashboard query includes department': 's.reassessments,u.department' in app and 'JOIN users u ON u.id=s.user_id' in app,
 'registrar overview prioritizes pending prediction review': "blocks:['Predictions for Registrar review','HoD-forwarded marks']" in pages,
 'registrar prediction overview has batch control': '("Predictions for Registrar review",predictions,form("/predictions/run","Run batch predictions"' in app,
 'registrar guidance explains prediction and confirmation actions': 'Run a prediction for one student or the batch' in pages and 'Confirm recommendation and Return recommendation' in pages and 'Only the Administrator can approve and publish' in pages,
 'attendance blockers identify module and session date': 'AS missing_entries' in app and 'GROUP_CONCAT(CASE WHEN ss.id IS NOT NULL AND ar.id IS NULL' in app and 'Attendance is incomplete: {incomplete} attendance {entry} {verb} missing{detail_text}' in app,
 'registrar student directory shows validated semester summaries': '"semester_summary_status": "VALIDATED"' in app and '"semester_1_average"' in app and '"semester_2_average"' in app,
 'unscorable prediction batch reports readiness without a bad-request response': 'if not done: return {"ok":False,"msg":"NOT_SCORED - " + text}' in app and 'result.get("ok") is False' in app,
 'password fields have an accessible visibility toggle': "aria-label={showPassword?'Hide password':'Show password'}" in (ROOT/'frontend/src/ActionForm.jsx').read_text(encoding='utf-8') and "showPassword?'text':'password'" in (ROOT/'frontend/src/ActionForm.jsx').read_text(encoding='utf-8'),
 'prediction review displays saved module marks and attendance': 'def prediction_module_rows(prediction):' in app and 'p["module_marks"] = prediction_module_rows(full)' in app and "k==='module_marks'" in table and 'CAT {mark.cat ??' in table,
 'approval defaults to model outcome but keeps options editable': 'defaults=defaults' in app and 'form.defaults?.[field]' in (ROOT/'frontend/src/ActionForm.jsx').read_text(encoding='utf-8'),
 'admin can approve without manually reselecting the model outcome': 'f.get("official_decision") or p.get("model_outcome")' in app and "required={field!=='official_decision'}" in (ROOT/'frontend/src/ActionForm.jsx').read_text(encoding='utf-8') and 'model recommendation ${form.defaults[field]} preselected' in (ROOT/'frontend/src/ActionForm.jsx').read_text(encoding='utf-8'),
 'student results are the landing page': pages.index("{id:'results',label:'My results'") < pages.index("{id:'register',label:'Register modules'"),
 'student pending results are visible with registered module status': "'Results pending publication','My registrations'" in pages and 'r.status AS mark_status' in app and 'readiness_status=readiness(u[\"id\"])' in app,
 'published decisions are not invalidated by input changes': "status IN ('PENDING','CONFIRMED','PUBLISHED')" not in app and "status IN ('PENDING','CONFIRMED')" in app,
 'repair migration restores only fully approved publications': all(field in (ROOT/'backend/migrations/004_restore_published_decisions.sql').read_text(encoding='utf-8') for field in ['official_decision IS NOT NULL','registrar_confirmed_by IS NOT NULL','admin_approved_by IS NOT NULL','published_at IS NOT NULL']),
 'model metadata loads with the saved model': 'MODEL_METADATA_PATH' in app and '"test_metrics": test_metrics' in app and 'get_model()["metadata"]' in app,
 'active metadata sidecar has the required governance fields': all(key in model_metadata for key in ['model_version','algorithm','evaluation_date','feature_schema','test_metrics']),
 'training exports complete model governance metadata': '"model_version":model_version' in training and '"evaluation_date":evaluation_date' in training and '"feature_schema":FEATURES' in training and '"test_metrics":metrics' in training,
 'staff prediction tables display model version': 'p.model_version' in app and "k==='model_version'?'Model Version'" in table,
 'staff dashboards show model metadata': "['admin','registrar'].includes(user.role)" in frontend_app and 'Active model' in model_info and 'Feature schema' in model_info and 'Test metrics' in model_info,
 'model version and changed inputs mark predictions stale': 'saved_version != active_version' in app and 'current_hash != pred.get("input_hash")' in app and 'prediction_freshness' in app,
 'registrar and student dashboards refresh automatically': "['admin','registrar','student'].includes(role)" in frontend_app and 'setInterval' in frontend_app,
 'prediction audit stores only a batch summary': 'Prediction batch: {len(done)} scored; {len(bad)} not scored' in app and 'Prediction batch: {json.dumps(results' not in app,
 'notifications are accessible to assistive technology': "aria-live={notice.ok?'polite':'assertive'}" in frontend_app,
 'students receive no model metadata or predictions': 'if role in {"admin", "registrar"}' in app and 'Published model recommendation' not in app and 'Published official decision' in app and "'Published model recommendation'" not in pages,
 'prediction scores normalize legacy and current formats': 'def normalize_class_scores(raw_scores):' in app and 'legacy_scores' in app,
 'prediction scores render circles from serialized and normalized formats': 'className="score-circle"' in table and "normalizeClassScores(value)" in table and 'JSON.parse(scores)' in score_utils and 'legacy_scores' in score_utils,
 'published student view includes per-module marks and attendance': '"Published module results",marks,None' in app and 'attendance_rate' in app and 'm.semester' in app and 'm.credits' in app,
 'repeat decision identifies candidate modules': 'def repeat_module_rows(marks, module_ids):' in app and 'configured 50-point threshold' in app,
 'first admin bootstrap creates its department': 'INSERT IGNORE INTO departments(name)' in bootstrap,
 'staff accounts require an existing department': 'department=validate_department(department)' in app,
 'student account creation uses Registrar department': 'department=validate_department(u["department"])' in app,
}
for label,ok in checks.items(): print(('PASS' if ok else 'FAIL'),label)
if not all(checks.values()): raise SystemExit(1)
print('Static checks passed. Live MySQL, model, browser and role-flow tests remain required.')
