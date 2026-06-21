# import os, json
# from datetime import datetime
# from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
# import pandas as pd
# import numpy as np
# import plotly.graph_objects as go
# import plotly.express as px
# from plotly.utils import PlotlyJSONEncoder
# from database import SessionLocal
# from models import ExceptionRecord

# from preprocessing import load_and_clean
# from risk_scorer import run_scoring, train_ml_model, ensemble_predict

# from flask_cors import CORS
# from apscheduler.schedulers.background import BackgroundScheduler
# import smtplib
# from email.mime.text import MIMEText

# # Hackathon Mock RBAC Layer Import
# from roles import *

# # Simulated User Context (Modify this string to test alternative permission scopes)
# CURRENT_USER = {
#     "name": "Ahibhruth",
#     "role": "MANAGER" # Switch to "MANAGER", "AUDITOR", or "REQUESTER" to test live
# }

# EMAIL_USER = os.environ.get("EMAIL_USER")
# EMAIL_PASS = os.environ.get("EMAIL_PASS")

# app = Flask(__name__)

# CORS(app, resources={
#     r"/api/*": {
#         "origins": "http://localhost:5173"
#     }
# })
# TODAY = datetime(2026, 4, 15)

# print("[STARTUP] Loading and scoring data...")
# df_master = load_and_clean(
#     "sample_data/exception_registry.csv",
#     "sample_data/exception_labels.csv"
# )
# df_master = run_scoring(df_master)
# ml_model, ml_scaler, _ = train_ml_model(df_master)
# df_master = ensemble_predict(df_master, ml_model, ml_scaler)

# if "workflow_history" not in df_master.columns:
#     df_master["workflow_history"] = "[]"

# print(f"[STARTUP] Done. {len(df_master)} exceptions loaded.")

# DATA_FILE = "sample_data/exception_registry.csv"

# def save_registry():
#     global df_master
#     df_master.to_csv(DATA_FILE, index=False)


# def add_history(exc_id, action, user="System"):
#     global df_master
#     idx = df_master[df_master["exception_id"] == exc_id].index
#     if len(idx) == 0:
#         return

#     current = df_master.loc[idx[0], "workflow_history"]
#     try:
#         history = json.loads(current)
#     except Exception:
#         history = []

#     history.append({
#         "action": action,
#         "user": user,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     })
#     df_master.loc[idx[0], "workflow_history"] = json.dumps(history)
#     save_registry()


# def add_history_db(exc_id, action, user="System"):
#     db = SessionLocal()
#     record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
#     if not record:
#         db.close()
#         return

#     try:
#         history = json.loads(record.workflow_history)
#     except Exception:
#         history = []

#     history.append({
#         "action": action,
#         "user": user,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     })
#     record.workflow_history = json.dumps(history)
#     db.commit()
#     db.close()


# def df_to_dict(df: pd.DataFrame) -> list:
#     out = df.copy()
#     for col in ["start_date", "end_date", "last_review_date"]:
#         if col in out.columns:
#             out[col] = out[col].dt.strftime("%Y-%m-%d")
#     out["alerts"] = out["alerts"].apply(lambda x: x if isinstance(x, list) else [])
#     out = out.replace([np.inf, -np.inf], None)
#     out = out.where(pd.notnull(out), None)
#     return out.to_dict(orient="records")


# def get_filtered_df(req_args) -> pd.DataFrame:
#     df = df_master.copy()
#     status     = req_args.get("status", "")
#     risk       = req_args.get("risk", "")
#     exc_type   = req_args.get("type", "")
#     dept       = req_args.get("department", "")
#     priority   = req_args.get("priority", "")
#     search     = req_args.get("search", "").lower().strip()

#     if status:     df = df[df["status"]     == status]
#     if risk:       df = df[df["risk_level"] == risk]
#     if exc_type:   df = df[df["type"]       == exc_type]
#     if dept:       df = df[df["department"] == dept]
#     if priority:   df = df[df["final_priority"] == priority]
#     if search:
#         mask = (
#             df["exception_id"].str.lower().str.contains(search, na=False) |
#             df["requester"].str.lower().str.contains(search, na=False) |
#             df["justification"].str.lower().str.contains(search, na=False) |
#             df["department"].str.lower().str.contains(search, na=False)
#         )
#         df = df[mask]
#     return df

# # Background scheduler configurations
# def send_email(subject, body, recipient):
#     try:
#         msg = MIMEText(body)
#         msg["Subject"] = subject
#         msg["From"] = EMAIL_USER
#         msg["To"] = recipient

#         with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
#             server.login(EMAIL_USER, EMAIL_PASS)
#             server.send_message(msg)
#     except Exception as e:
#         print(f"[EMAIL ERROR] Failed to send email to {recipient}: {e}")


# def check_expiring_exceptions():
#     db = SessionLocal()
#     today = pd.Timestamp.now().normalize()
#     records = db.query(ExceptionRecord).all()

#     for exc in records:
#         if exc.end_date is None:
#             continue

#         # ---------------------------------------------------------------------
#         # Rule 2: Escalate Long Pending Reviews
#         # ---------------------------------------------------------------------
#         if exc.status == "PENDING_REVIEW" and exc.last_review_date is not None:
#             last_review = pd.to_datetime(exc.last_review_date)
#             days_pending = (today - last_review.normalize()).days
            
#             # Use workflow history check to ensure we only escalate ONCE, not every 30 seconds
#             has_escalated = exc.workflow_history and "ESCALATED_PENDING_REVIEW" in exc.workflow_history
            
#             if days_pending > 30 and not has_escalated:
#                 send_email(
#                     subject="Escalation: Pending Review",
#                     body=f"Exception {exc.exception_id}\nhas been pending review for\n{days_pending} days.",
#                     recipient=os.getenv("EMAIL_USER")
#                 )
#                 add_history_db(exc.exception_id, "ESCALATED_PENDING_REVIEW")
#                 print(f"[ESCALATED] {exc.exception_id}")

#         # ---------------------------------------------------------------------
#         # Rule 3: Policy Review Required (Too many renewals)
#         # ---------------------------------------------------------------------
#         if exc.renewal_count is not None and exc.renewal_count >= 3:
#             # Check workflow history so we don't spam the team every 30 seconds
#             has_policy_flagged = exc.workflow_history and "POLICY_REVIEW_REQUIRED" in exc.workflow_history
            
#             if not has_policy_flagged:
#                 send_email(
#                     subject="Policy Review Required",
#                     body=f"Exception {exc.exception_id}\nhas been renewed {exc.renewal_count} times.\nConsider permanent policy update.",
#                     recipient=os.getenv("EMAIL_USER")
#                 )
#                 add_history_db(exc.exception_id, "POLICY_REVIEW_REQUIRED")
#                 print(f"[POLICY REVIEW] {exc.exception_id} reached {exc.renewal_count} renewals.")

#         # ---------------------------------------------------------------------
#         # Expiry Calculations & Rule 1
#         # ---------------------------------------------------------------------
#         days_left = (pd.to_datetime(exc.end_date).normalize() - today).days

#         # Rule 1: Auto-Revoke Expired Exceptions
#         if days_left < 0 and exc.status != "REVOKED":
#             exc.status = "REVOKED"
#             add_history_db(exc.exception_id, "AUTO_REVOKED")
#             db.commit()  # Flush status change to DB immediately
#             send_email(
#                 subject="Exception Auto Revoked",
#                 body=f"Exception {exc.exception_id}\nhas expired and was automatically revoked.",
#                 recipient=exc.requester_email
#             )
#             print(f"[AUTO REVOKED] {exc.exception_id}")

#         # Core Rule: Send Warning Alert 7 Days Prior
#         if days_left == 7 and exc.email_alert_sent != "YES":
#             exc.email_alert_sent = "YES"
#             add_history(exc.exception_id, "EXPIRY_ALERT_SENT")
#             add_history_db(exc.exception_id, "EXPIRY_ALERT_SENT")
#             db.commit()  # Flush tracking state change immediately
#             send_email(
#                 subject="Exception Expiring Soon",
#                 body=f"Exception: {exc.exception_id}\nOwner: {exc.requester}\nExpires in 7 days.",
#                 recipient=exc.requester_email
#             )
#             print(f"[EXPIRY WARNING SENT] {exc.exception_id}")

#     db.close()
# # ── API ENDPOINTS + RBAC SECURITY GUARDS ────────────────────────────────────────

# @app.route("/api/current-user", methods=["GET"])
# def get_current_user():
#     """Endpoint serving mock auth data to frontend layout layers."""
#     return jsonify(CURRENT_USER)


# @app.route("/")
# def index():
#     return render_template("dashboard.html")


# @app.route("/api/summary")
# def api_summary():
#     db = SessionLocal()
#     try:
#         # 1. Base Query setup with Role-Based Access Control (RBAC) scoping
#         query = db.query(ExceptionRecord)
#         if CURRENT_USER["role"] == "REQUESTER":
#             query = query.filter(ExceptionRecord.requester == CURRENT_USER["name"])
        
#         # Pull records into a local collection for straightforward dashboard profiling
#         records = query.all()
        
#         # Fallback to handle empty datasets cleanly
#         if not records:
#             return jsonify({
#                 "total": 0, "active": 0, "expiring_soon": 0, "overdue_not_revoked": 0,
#                 "critical_open": 0, "pending_review": 0, "anomaly_rate": 0.0, "avg_risk_score": 0.0,
#                 "alerts_sent": 0, "auto_revoked": 0, "policy_review": 0,
#                 "by_status": {}, "by_risk": {}, "by_priority": {}, "by_type": {}, "by_dept": {},
#                 "report_date": pd.Timestamp.now().strftime("%Y-%m-%d")
#             })

#         # Convert objects to a temporary internal dictionary layout for smooth evaluation
#         data_list = []
#         for r in records:
#             data_list.append({
#                 "status": r.status or "UNKNOWN",
#                 "risk_level": r.risk_level or "LOW",
#                 "final_priority": r.final_priority or "LOW",
#                 "type": r.type or "OTHER",
#                 "department": r.department or "GENERAL",
#                 "ensemble_score": r.ensemble_score or 0.0,
#                 "end_date": r.end_date,
#                 "workflow_history": r.workflow_history or "",
#                 "renewal_count": r.renewal_count or 0
#             })
            
#         # 2. Re-create the metrics using your target date metrics
#         today = pd.Timestamp.now().date()
        
#         total_count = len(data_list)
#         active_records = [r for r in data_list if r["status"] == "ACTIVE"]
        
#         # Calculate time windows dynamically
#         expiring_30_count = 0
#         overdue_count = 0
#         for r in data_list:
#             if r["end_date"]:
#                 days_left = (r["end_date"] - today).days
#                 if r["status"] == "ACTIVE" and 0 <= days_left <= 30:
#                     expiring_30_count += 1
#                 if days_left < 0 and r["status"] != "REVOKED":
#                     overdue_count += 1

#         critical_open_count = len([
#             r for r in data_list if r["final_priority"] == "CRITICAL" and 
#             r["status"] in ["ACTIVE", "PENDING_REVIEW", "RENEWAL_REQUESTED"]
#         ])
        
#         pending_review_count = len([r for r in data_list if r["status"] == "PENDING_REVIEW"])
#         alerts_sent_count = sum(1 for r in data_list if "EXPIRY_ALERT_SENT" in r["workflow_history"])

#         # ---------------------------------------------------------------------
#         # Rule 4: Dashboard KPI Additions
#         # ---------------------------------------------------------------------
#         auto_revoked_count = len([r for r in data_list if r["status"] == "REVOKED"])
#         policy_review_count = len([r for r in data_list if r["renewal_count"] >= 3])

#         # 3. Value frequency counters for your UI graphical charts
#         def get_counts(field):
#             counts = {}
#             for r in data_list:
#                 counts[r[field]] = counts.get(r[field], 0) + 1
#             return counts

#         # 4. Construct complete JSON response payload
#         summary = {
#             "total":               int(total_count),
#             "active":              int(len(active_records)),
#             "expiring_soon":       int(expiring_30_count),
#             "overdue_not_revoked": int(overdue_count),
#             "critical_open":       int(critical_open_count),
#             "pending_review":      int(pending_review_count),
            
#             # Integrated Metrics
#             "auto_revoked":        int(auto_revoked_count),
#             "policy_review":       int(policy_review_count),
            
#             # Fallbacks mock standard data features if not explicitly mapped out in DB schema
#             "anomaly_rate":        round(sum(1 for r in data_list if r["ensemble_score"] > 0.8) / total_count * 100, 1),
#             "avg_risk_score":      round(sum(r["ensemble_score"] for r in data_list) / total_count, 1),
#             "alerts_sent":         int(alerts_sent_count),
            
#             # Chart Groupings
#             "by_status":           get_counts("status"),
#             "by_risk":             get_counts("risk_level"),
#             "by_priority":         get_counts("final_priority"),
#             "by_type":             get_counts("type"),
#             "by_dept":             get_counts("department"),
#             "report_date":         today.strftime("%Y-%m-%d"),
#         }
        
#         return jsonify(summary)

#     finally:
#         db.close()

# @app.route("/api/exceptions")
# def api_exceptions():
#     df = get_filtered_df(request.args)
    
#     # RBAC Step 6: Restrict standard users to viewing their own submissions
#     if CURRENT_USER["role"] == "REQUESTER":
#         df = df[df["requester"] == CURRENT_USER["name"]]

#     priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
#     df["_sort"] = df["final_priority"].map(priority_order).fillna(4)
#     df = df.sort_values(["_sort", "ensemble_score"], ascending=[True, False])
#     df = df.drop(columns=["_sort"])

#     page     = int(request.args.get("page", 1))
#     per_page = int(request.args.get("per_page", 50))
#     total    = len(df)
#     df_page  = df.iloc[(page-1)*per_page : page*per_page]

#     return jsonify({
#         "total":    total,
#         "page":     page,
#         "per_page": per_page,
#         "pages":    (total + per_page - 1) // per_page,
#         "data":     df_to_dict(df_page),
#     })


# @app.route("/api/exception/<exc_id>")
# def api_exception_detail(exc_id):
#     db = SessionLocal()
#     try:
#         # 1. Fetch record from database instead of df_master
#         exc = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
        
#         if not exc:
#             return jsonify({"error": "Not found"}), 404

#         # 2. Prevent unauthorized data visibility (URL forging safety guard)
#         if CURRENT_USER["role"] == "REQUESTER" and exc.requester != CURRENT_USER["name"]:
#             return jsonify({"error": "Unauthorized View Context"}), 403

#         # 3. Parse JSON-string workflow tracking history safely
#         try:
#             workflow_history = json.loads(exc.workflow_history) if exc.workflow_history else []
#         except Exception:
#             workflow_history = []

#         # 4. Construct complete response payload matching your original format
#         result = {
#             "exception_id": exc.exception_id,
#             "requester": exc.requester,
#             "department": exc.department,
#             "renewal_count": exc.renewal_count,
#             "requester_email": exc.requester_email,
#             "type": exc.type,
#             "justification": exc.justification,
#             "status": exc.status,
#             "risk_level": exc.risk_level,
#             "final_priority": exc.final_priority,
#             "ensemble_score": exc.ensemble_score,
#             "start_date": exc.start_date.isoformat() if exc.start_date else None,
#             "end_date": exc.end_date.isoformat() if exc.end_date else None,
#             "email_alert_sent": exc.email_alert_sent,
#             "workflow_history": workflow_history
#         }

#         return jsonify(result)

#     finally:
#         db.close()  # Clean up database thread connection safely


# @app.route("/api/exception/create", methods=["POST"])
# def create_exception():
#     # RBAC Step 3: Creation Security Gate
#     if not can_create(CURRENT_USER["role"]):
#         return jsonify({"error": "Unauthorized action scope."}), 403

#     global df_master
#     data = request.json
#     requester_email = data.get("requester_email")
#     new_id = f"EXC-{len(df_master)+1:04d}"

#     history = json.dumps([
#         {
#             "action": "CREATED",
#             "user": CURRENT_USER["name"],
#             "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#         }
#     ])

#     row = {
#         "exception_id": new_id,
#         "requester": CURRENT_USER["name"] if CURRENT_USER["role"] == "REQUESTER" else data.get("requester"),
#         "department": data.get("department"),
#         "type": data.get("type"),
#         "justification": data.get("justification"),
#         "status": "PENDING_REVIEW",
#         "risk_level": data.get("risk_level", "MEDIUM"),
#         "final_priority": "MEDIUM",
#         "is_anomaly": 0,
#         "anomaly_type": "NONE",
#         "severity": "LOW",
#         "explanation": "",
#         "ensemble_score": 50,
#         "start_date": pd.to_datetime(data.get("start_date")),
#         "end_date": pd.to_datetime(data.get("end_date")),
#         "alerts": [],
#         "workflow_history": history,
#         "requester_email": data.get("requester_email"),
#     }

#     df_master = pd.concat([df_master, pd.DataFrame([row])], ignore_index=True)
#     save_registry()

#     db = SessionLocal()
#     record = ExceptionRecord(
#         exception_id=new_id,
#         requester=row["requester"],
#         department=data.get("department"),
#         type=data.get("type"),
#         justification=data.get("justification"),
#         status="PENDING_REVIEW",
#         risk_level=data.get("risk_level", "MEDIUM"),
#         final_priority="MEDIUM",
#         ensemble_score=50,
#         start_date=pd.to_datetime(data.get("start_date")).date(),
#         end_date=pd.to_datetime(data.get("end_date")).date(),
#         workflow_history=history,
#         requester_email=requester_email,
#         email_alert_sent="NO",
#     )
#     db.add(record)
#     db.commit()
#     db.close()

#     return jsonify({"message": "Exception created", "exception_id": new_id})

    
# @app.route("/api/exception/<exc_id>/approve", methods=["PUT"])
# def approve_exception(exc_id):
#     # RBAC Step 4: Approval Security Gate
#     if not can_approve(CURRENT_USER["role"]):
#         return jsonify({"error": "Only managers/admins can approve exceptions"}), 403

#     global df_master
#     idx = df_master[df_master["exception_id"] == exc_id].index
#     if len(idx) == 0:
#         return jsonify({"error":"Not found"}),404

#     db = SessionLocal()
#     record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
#     if not record:
#         db.close()
#         return jsonify({"error":"not found"}),404

#     record.status = "ACTIVE"
#     db.commit()
#     db.close()

#     # RBAC Step 10: Logged History Trace
#     add_history(exc_id, "APPROVED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")
#     add_history_db(exc_id, "APPROVED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")

#     return jsonify({"message": "Exception approved"})


# @app.route("/api/exception/<exc_id>/renew", methods=["PUT"])
# def renew_exception(exc_id):
#     global df_master
#     idx = df_master[df_master["exception_id"] == exc_id].index
#     if len(idx) == 0:
#         return jsonify({"error":"Not found"}),404

#     db = SessionLocal()
#     record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
#     record.status = "RENEWAL_REQUESTED"
#     db.commit()
#     db.close()

#     add_history(exc_id, "RENEWAL_REQUESTED", user=CURRENT_USER["name"])
#     add_history_db(exc_id, "RENEWAL_REQUESTED", user=CURRENT_USER["name"])

#     return jsonify({"message": "Renewal requested"})


# @app.route("/api/exception/<exc_id>/revoke", methods=["PUT"])
# def revoke_exception(exc_id):
#     # RBAC Step 5: Revocation Security Gate
#     if not can_revoke(CURRENT_USER["role"]):
#         return jsonify({"error": "Only administrators can revoke active exceptions"}), 403

#     global df_master
#     idx = df_master[df_master["exception_id"] == exc_id].index
#     if len(idx) == 0:
#         return jsonify({"error":"Not found"}),404

#     db = SessionLocal()
#     record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
#     record.status = "REVOKED"
#     db.commit()
#     db.close()

#     # RBAC Step 10: Logged History Trace
#     add_history(exc_id, "REVOKED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")
#     add_history_db(exc_id, "REVOKED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")

#     return jsonify({"message": "Exception revoked"})


# # ── CHARTS AND REMAINING SYSTEM ROUTES ───────────────────────────────────
# @app.route("/api/charts/risk_heatmap")
# def chart_risk_heatmap():
#     pivot = df_master.groupby(["department","type"])["ensemble_score"].mean().unstack(fill_value=0)
#     fig = px.imshow(
#         pivot,
#         color_continuous_scale="RdYlGn_r",
#         title="Average Risk Score: Department × Exception Type",
#         labels={"color": "Avg Risk Score"},
#         aspect="auto"
#     )
#     fig.update_layout(
#         font=dict(family="Poppins, sans-serif", size=11),
#         margin=dict(l=10, r=10, t=50, b=10),
#         paper_bgcolor="white",
#         plot_bgcolor="white",
#     )
#     return json.dumps(fig, cls=PlotlyJSONEncoder)

# @app.route("/api/charts/status_donut")
# def chart_status_donut():
#     counts = df_master["status"].value_counts()
#     colors = {"ACTIVE": "#22c55e", "EXPIRED": "#ef4444", "REVOKED": "#6b7280", "PENDING_REVIEW": "#f59e0b", "RENEWAL_REQUESTED": "#3b82f6"}
#     fig = go.Figure(go.Pie(
#         labels=counts.index.tolist(),
#         values=counts.values.tolist(),
#         hole=0.55,
#         marker_colors=[colors.get(s, "#94a3b8") for s in counts.index],
#         textinfo="percent+label",
#     ))
#     fig.update_layout(title="Exception Status Distribution", font=dict(family="Poppins, sans-serif", size=11), showlegend=False, margin=dict(l=10, r=10, t=50, b=10))
#     return json.dumps(fig, cls=PlotlyJSONEncoder)

# @app.route("/api/charts/priority_bar")
# def chart_priority_bar():
#     counts = df_master["final_priority"].value_counts().reindex(["CRITICAL","HIGH","MEDIUM","LOW"], fill_value=0)
#     colors = ["#dc2626","#f97316","#f59e0b","#22c55e"]
#     fig = go.Figure(go.Bar(x=counts.index.tolist(), y=counts.values.tolist(), marker_color=colors, text=counts.values.tolist(), textposition="outside"))
#     fig.update_layout(title="Exceptions by Risk Priority", font=dict(family="Poppins, sans-serif", size=11), yaxis_title="Count", plot_bgcolor="white", margin=dict(l=10, r=10, t=50, b=10))
#     return json.dumps(fig, cls=PlotlyJSONEncoder)

# @app.route("/api/charts/timeline")
# def chart_timeline():
#     df = df_master.copy()
#     df["month"] = df["start_date"].dt.to_period("M").astype(str)
#     monthly = df.groupby("month").size().reset_index(name="count")
#     fig = go.Figure(go.Scatter(x=monthly["month"], y=monthly["count"], mode="lines+markers", line=dict(color="#1a56db", width=2), marker=dict(size=6), fill="tozeroy", fillcolor="rgba(26,86,219,0.08)"))
#     fig.update_layout(title="Exception Creation Timeline", font=dict(family="Poppins, sans-serif", size=11), xaxis_title="Month", yaxis_title="Exceptions Created", plot_bgcolor="white", margin=dict(l=10, r=10, t=50, b=10))
#     return json.dumps(fig, cls=PlotlyJSONEncoder)

# @app.route("/api/charts/score_distribution")
# def chart_score_distribution():
#     fig = go.Figure(go.Histogram(x=df_master["ensemble_score"], nbinsx=20, marker_color="#1a56db", opacity=0.8))
#     fig.add_vline(x=20, line_dash="dash", line_color="#22c55e",  annotation_text="LOW/MEDIUM")
#     fig.add_vline(x=45, line_dash="dash", line_color="#f59e0b",  annotation_text="MEDIUM/HIGH")
#     fig.add_vline(x=70, line_dash="dash", line_color="#ef4444",  annotation_text="HIGH/CRITICAL")
#     fig.update_layout(title="Risk Score Distribution", font=dict(family="Poppins, sans-serif", size=11), xaxis_title="Ensemble Risk Score (0–100)", yaxis_title="Count", plot_bgcolor="white", margin=dict(l=10, r=10, t=50, b=10))
#     return json.dumps(fig, cls=PlotlyJSONEncoder)

# @app.route("/api/alerts")
# def api_alerts():
#     if CURRENT_USER["role"] == "REQUESTER":
#         df = df_master[df_master["requester"] == CURRENT_USER["name"]].copy()
#     else:
#         df = df_master

#     expiring = df[df["expiring_soon"] == 1].copy()
#     overdue  = df[df["is_overdue"] == 1].copy()
#     critical = df[(df["final_priority"] == "CRITICAL") & (df["status"].isin(["ACTIVE","PENDING_REVIEW"]))].copy()

#     def build_alert_list(sub, alert_type, msg_fn):
#         rows = []
#         for _, r in sub.iterrows():
#             rows.append({
#                 "exception_id": r["exception_id"],
#                 "type":         r["type"],
#                 "requester":    r["requester"],
#                 "department":   r["department"],
#                 "alert_type":   alert_type,
#                 "message":      msg_fn(r),
#                 "severity":     r["final_priority"],
#                 "end_date":     r["end_date"].strftime("%Y-%m-%d"),
#             })
#         return rows

#     alerts = (
#         build_alert_list(expiring, "EXPIRING_SOON", lambda r: f"Expires in {-int(r['days_since_expiry'])} days") +
#         build_alert_list(overdue,  "OVERDUE", lambda r: f"Overdue by {int(r['days_since_expiry'])} days — not revoked") +
#         build_alert_list(critical, "CRITICAL_RISK", lambda r: f"Critical risk score: {r['ensemble_score']}")
#     )
#     seen = set()
#     unique = []
#     for a in alerts:
#         if a["exception_id"] not in seen:
#             seen.add(a["exception_id"])
#             unique.append(a)
#     return jsonify({"count": len(unique), "alerts": unique[:50]})

# @app.route("/api/report/audit")
# def api_audit_report():
#     if CURRENT_USER["role"] == "REQUESTER":
#         return jsonify({"report": "Access Denied: Requesters do not possess systemic compilation authority."}), 403

#     df = df_master.copy()
#     today_str = TODAY.strftime("%Y-%m-%d")
#     active   = df[df["status"] == "ACTIVE"]
#     high     = df[df["final_priority"].isin(["HIGH","CRITICAL"])]
#     medium   = df[df["final_priority"] == "MEDIUM"]
#     low      = df[df["final_priority"] == "LOW"]
#     expiring = df[df["expiring_soon"] == 1]
#     overdue  = df[df["is_overdue"] == 1]
#     top_risky = df[df["final_priority"] == "CRITICAL"].nlargest(5, "ensemble_score")

#     lines = [
#         "EXCEPTION PORTFOLIO SUMMARY", "=" * 40, f"Report Date : {today_str}",
#         f"Time Range  : {df['start_date'].min().strftime('%Y-%m-%d')} to {today_str}", "",
#         "EXECUTIVE SUMMARY", f"Total Active Exceptions      : {len(active)}",
#         f"  - CRITICAL/HIGH Risk       : {len(high)} (requires immediate attention)",
#         f"  - MEDIUM Risk              : {len(medium)}", f"  - LOW Risk                 : {len(low)}", "",
#         f"Expiring This Month          : {len(expiring)}", f"Expired (Not Revoked)        : {len(overdue)} (should be closed)", "",
#         "BREAKDOWN BY TYPE"
#     ]
#     for t, cnt in df["type"].value_counts().items():
#         base_risk = {"admin_access":"HIGH","encryption_waiver":"HIGH","data_access_exception":"HIGH","firewall_rule_open":"MEDIUM","password_policy_waiver":"MEDIUM","network_access_exception":"MEDIUM","dev_environment_access":"LOW"}.get(t, "MEDIUM")
#         lines.append(f"  {t.replace('_',' ').title():<35}: {cnt:>4} ({base_risk} RISK)")
    
#     lines.append("")
#     lines.append("TOP HIGH-RISK EXCEPTIONS")
#     for i, (_, row) in enumerate(top_risky.iterrows(), 1):
#         age = (TODAY - row["start_date"]).days
#         lines.append(f"  {i}. {row['exception_id']} — {row['type'].replace('_',' ').title()} ({row['requester']}) — {age} DAYS OLD — Score: {row['ensemble_score']}")
    
#     lines.append("")
#     lines.append("RECOMMENDATIONS")
#     risk_map = {"admin_access": "Restrict to specific systems", "encryption_waiver": "Re-evaluate encryption requirements", "data_access_exception": "Implement data loss prevention", "firewall_rule_open": "Apply IP whitelisting", "password_policy_waiver": "Use passwordless authentication"}
#     for _, row in top_risky.iterrows():
#         recommendation = risk_map.get(row['type'], "Review and justify continued need")
#         lines.append(f"  → {row['exception_id']}: {recommendation}")
    
#     lines.append("")
#     lines.append("NEXT AUDIT READINESS")
#     pct_approved = round((df["status"].isin(["ACTIVE","RENEWAL_REQUESTED","PENDING_REVIEW"]).sum() / len(df)) * 100, 1)
#     lines.append(f"  All {len(df)} exceptions documented\n  {pct_approved}% have approvals recorded\n  {len(overdue)} exceptions not revoked after expiry\n  {len(expiring)} exceptions due for renewal decision\n\nFRAMEWORK COMPLIANCE STATUS\n  NIST AC-2  : Account Management — tracked across all exceptions\n  GDPR Art.25: Data Protection by Design — waivers documented\n  CIS Ctrl 1 : Asset Inventory — 100% exception coverage")

#     return jsonify({"report": "\n".join(lines)})

# @app.route("/api/filters/options")
# def api_filter_options():
#     return jsonify({
#         "statuses":        sorted(df_master["status"].unique().tolist()),
#         "risk_levels": ["CRITICAL","HIGH","MEDIUM","LOW"],
#         "types":       sorted(df_master["type"].unique().tolist()),
#         "departments": sorted(df_master["department"].unique().tolist()),
#         "priorities":  ["CRITICAL","HIGH","MEDIUM","LOW"],
#     })

# if __name__ == '__main__':
#     app.run(debug=True, port=5000)

import os, json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.utils import PlotlyJSONEncoder
from database import SessionLocal
from models import ExceptionRecord

from preprocessing import load_and_clean
from risk_scorer import run_scoring, train_ml_model, ensemble_predict

from flask_cors import CORS
from apscheduler.schedulers.background import BackgroundScheduler
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv
load_dotenv()

# Hackathon Mock RBAC Layer Import
from roles import *

# Simulated User Context (Modify this string to test alternative permission scopes)
CURRENT_USER = {
    "name": "Ahibhruth",
    "role": "MANAGER" # Switch to "MANAGER", "AUDITOR", or "REQUESTER" to test live
}

EMAIL_USER = os.environ.get("EMAIL_USER")
EMAIL_PASS = os.environ.get("EMAIL_PASS")

app = Flask(__name__)

CORS(app, resources={
    r"/api/*": {
        "origins": "http://localhost:5173"
    }
})
TODAY = datetime(2026, 4, 15)

print("[STARTUP] Loading and scoring data...")
df_master = load_and_clean(
    "sample_data/exception_registry.csv",
    "sample_data/exception_labels.csv"
)
df_master = run_scoring(df_master)
ml_model, ml_scaler, _ = train_ml_model(df_master)
df_master = ensemble_predict(df_master, ml_model, ml_scaler)

if "workflow_history" not in df_master.columns:
    df_master["workflow_history"] = "[]"

print(f"[STARTUP] Done. {len(df_master)} exceptions loaded.")

DATA_FILE = "sample_data/exception_registry.csv"

def save_registry():
    global df_master
    df_master.to_csv(DATA_FILE, index=False)


def add_history(exc_id, action, user="System"):
    global df_master
    idx = df_master[df_master["exception_id"] == exc_id].index
    if len(idx) == 0:
        return

    current = df_master.loc[idx[0], "workflow_history"]
    try:
        history = json.loads(current)
    except Exception:
        history = []

    history.append({
        "action": action,
        "user": user,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    df_master.loc[idx[0], "workflow_history"] = json.dumps(history)
    save_registry()


def add_history_db(exc_id, action, user="System"):
    db = SessionLocal()
    record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
    if not record:
        db.close()
        return

    try:
        history = json.loads(record.workflow_history)
    except Exception:
        history = []

    history.append({
        "action": action,
        "user": user,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    record.workflow_history = json.dumps(history)
    db.commit()
    db.close()


def df_to_dict(df: pd.DataFrame) -> list:
    out = df.copy()
    for col in ["start_date", "end_date", "last_review_date"]:
        if col in out.columns:
            out[col] = out[col].dt.strftime("%Y-%m-%d")
    out["alerts"] = out["alerts"].apply(lambda x: x if isinstance(x, list) else [])
    out = out.replace([np.inf, -np.inf], None)
    out = out.where(pd.notnull(out), None)
    return out.to_dict(orient="records")


def get_filtered_df(req_args) -> pd.DataFrame:
    df = df_master.copy()
    status     = req_args.get("status", "")
    risk       = req_args.get("risk", "")
    exc_type   = req_args.get("type", "")
    dept       = req_args.get("department", "")
    priority   = req_args.get("priority", "")
    search     = req_args.get("search", "").lower().strip()

    if status:     df = df[df["status"]     == status]
    if risk:       df = df[df["risk_level"] == risk]
    if exc_type:   df = df[df["type"]       == exc_type]
    if dept:       df = df[df["department"] == dept]
    if priority:   df = df[df["final_priority"] == priority]
    if search:
        mask = (
            df["exception_id"].str.lower().str.contains(search, na=False) |
            df["requester"].str.lower().str.contains(search, na=False) |
            df["justification"].str.lower().str.contains(search, na=False) |
            df["department"].str.lower().str.contains(search, na=False)
        )
        df = df[mask]
    return df


def send_email(subject, body, recipient):
    if not EMAIL_USER or not EMAIL_PASS:
        print(f"[EMAIL SKIP] EMAIL_USER/EMAIL_PASS not set. Would have sent '{subject}' to {recipient}")
        return
    if not recipient:
        print(f"[EMAIL SKIP] No recipient for '{subject}'")
        return
    try:
        msg = MIMEText(body)
        msg["Subject"] = subject
        msg["From"] = EMAIL_USER
        msg["To"] = recipient

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            server.send_message(msg)
        print(f"[EMAIL SENT] '{subject}' → {recipient}")
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send '{subject}' to {recipient}: {e}")


def check_expiring_exceptions():
    print("[SCHEDULER] check_expiring_exceptions() running...")
    db = SessionLocal()
    try:
        today = pd.Timestamp.now().normalize()
        records = db.query(ExceptionRecord).all()
        print(f"[SCHEDULER] Checking {len(records)} records...")

        for exc in records:
            if exc.end_date is None:
                continue

            # ── Rule 2: Escalate Long Pending Reviews ────────────────────────
            last_review_date = getattr(exc, "last_review_date", None)
            if exc.status == "PENDING_REVIEW" and last_review_date is not None:
                last_review = pd.to_datetime(last_review_date)
                days_pending = (today - last_review.normalize()).days

                has_escalated = exc.workflow_history and "ESCALATED_PENDING_REVIEW" in exc.workflow_history

                if days_pending > 30 and not has_escalated:
                    send_email(
                        subject="[GRC] Escalation: Pending Review Overdue",
                        body=f"Exception {exc.exception_id} has been pending review for {days_pending} days.\nPlease take action immediately.",
                        recipient=EMAIL_USER  # escalate to admin
                    )
                    add_history_db(exc.exception_id, "ESCALATED_PENDING_REVIEW")
                    print(f"[ESCALATED] {exc.exception_id} — pending {days_pending} days")

            # ── Rule 3: Policy Review Required (Too many renewals) ────────────
            if exc.renewal_count is not None and exc.renewal_count >= 3:
                has_policy_flagged = exc.workflow_history and "POLICY_REVIEW_REQUIRED" in exc.workflow_history

                if not has_policy_flagged:
                    send_email(
                        subject="[GRC] Policy Review Required",
                        body=f"Exception {exc.exception_id} has been renewed {exc.renewal_count} times.\nConsider replacing with a permanent policy update.",
                        recipient=EMAIL_USER  # notify admin
                    )
                    add_history_db(exc.exception_id, "POLICY_REVIEW_REQUIRED")
                    print(f"[POLICY REVIEW] {exc.exception_id} — {exc.renewal_count} renewals")

            # ── Expiry Calculations ───────────────────────────────────────────
            days_left = (pd.to_datetime(exc.end_date).normalize() - today).days

            # Rule 1: Auto-Revoke Expired Exceptions
            if days_left < 0 and exc.status not in ("REVOKED", "EXPIRED"):
                exc.status = "REVOKED"
                db.commit()
                add_history_db(exc.exception_id, "AUTO_REVOKED")
                send_email(
                    subject="[GRC] Exception Auto-Revoked",
                    body=f"Exception {exc.exception_id} expired on {exc.end_date} and has been automatically revoked.",
                    recipient=exc.requester_email or EMAIL_USER
                )
                print(f"[AUTO REVOKED] {exc.exception_id}")

            # Core Rule: Send Warning Alert 7 Days Before Expiry
            elif 0 <= days_left <= 7 and exc.email_alert_sent != "YES":
                exc.email_alert_sent = "YES"
                db.commit()
                add_history_db(exc.exception_id, "EXPIRY_ALERT_SENT")
                send_email(
                    subject="[GRC] Exception Expiring Soon",
                    body=(
                        f"Exception: {exc.exception_id}\n"
                        f"Owner:     {exc.requester}\n"
                        f"Expires:   {exc.end_date} ({days_left} day(s) remaining)\n\n"
                        f"Please renew or allow it to auto-revoke."
                    ),
                    recipient=exc.requester_email
                )
                print(f"[EXPIRY WARNING] {exc.exception_id} — {days_left} days left → alert sent to {exc.requester_email}")

    except Exception as e:
        print(f"[SCHEDULER ERROR] {e}")
    finally:
        db.close()


# ── API ENDPOINTS + RBAC SECURITY GUARDS ────────────────────────────────────────

@app.route("/api/current-user", methods=["GET"])
def get_current_user():
    return jsonify(CURRENT_USER)


@app.route("/")
def index():
    return render_template("dashboard.html")


@app.route("/api/summary")
def api_summary():
    db = SessionLocal()
    try:
        query = db.query(ExceptionRecord)
        if CURRENT_USER["role"] == "REQUESTER":
            query = query.filter(ExceptionRecord.requester == CURRENT_USER["name"])

        records = query.all()

        if not records:
            return jsonify({
                "total": 0, "active": 0, "expiring_soon": 0, "overdue_not_revoked": 0,
                "critical_open": 0, "pending_review": 0, "anomaly_rate": 0.0, "avg_risk_score": 0.0,
                "alerts_sent": 0, "auto_revoked": 0, "policy_review": 0,
                "by_status": {}, "by_risk": {}, "by_priority": {}, "by_type": {}, "by_dept": {},
                "report_date": pd.Timestamp.now().strftime("%Y-%m-%d")
            })

        data_list = []
        for r in records:
            data_list.append({
                "status": r.status or "UNKNOWN",
                "risk_level": r.risk_level or "LOW",
                "final_priority": r.final_priority or "LOW",
                "type": r.type or "OTHER",
                "department": r.department or "GENERAL",
                "ensemble_score": r.ensemble_score or 0.0,
                "end_date": r.end_date,
                "workflow_history": r.workflow_history or "",
                "renewal_count": r.renewal_count or 0
            })

        today = pd.Timestamp.now().date()
        total_count = len(data_list)
        active_records = [r for r in data_list if r["status"] == "ACTIVE"]

        expiring_30_count = 0
        overdue_count = 0
        for r in data_list:
            if r["end_date"]:
                days_left = (r["end_date"] - today).days
                if r["status"] == "ACTIVE" and 0 <= days_left <= 30:
                    expiring_30_count += 1
                if days_left < 0 and r["status"] != "REVOKED":
                    overdue_count += 1

        critical_open_count = len([
            r for r in data_list if r["final_priority"] == "CRITICAL" and
            r["status"] in ["ACTIVE", "PENDING_REVIEW", "RENEWAL_REQUESTED"]
        ])

        pending_review_count = len([r for r in data_list if r["status"] == "PENDING_REVIEW"])
        alerts_sent_count = sum(1 for r in data_list if "EXPIRY_ALERT_SENT" in r["workflow_history"])
        auto_revoked_count = len([r for r in data_list if r["status"] == "REVOKED"])
        policy_review_count = len([r for r in data_list if r["renewal_count"] >= 3])

        def get_counts(field):
            counts = {}
            for r in data_list:
                counts[r[field]] = counts.get(r[field], 0) + 1
            return counts

        summary = {
            "total":               int(total_count),
            "active":              int(len(active_records)),
            "expiring_soon":       int(expiring_30_count),
            "overdue_not_revoked": int(overdue_count),
            "critical_open":       int(critical_open_count),
            "pending_review":      int(pending_review_count),
            "auto_revoked":        int(auto_revoked_count),
            "policy_review":       int(policy_review_count),
            "anomaly_rate":        round(sum(1 for r in data_list if r["ensemble_score"] > 0.8) / total_count * 100, 1),
            "avg_risk_score":      round(sum(r["ensemble_score"] for r in data_list) / total_count, 1),
            "alerts_sent":         int(alerts_sent_count),
            "by_status":           get_counts("status"),
            "by_risk":             get_counts("risk_level"),
            "by_priority":         get_counts("final_priority"),
            "by_type":             get_counts("type"),
            "by_dept":             get_counts("department"),
            "report_date":         today.strftime("%Y-%m-%d"),
        }

        return jsonify(summary)

    finally:
        db.close()


@app.route("/api/exceptions")
def api_exceptions():
    df = get_filtered_df(request.args)

    if CURRENT_USER["role"] == "REQUESTER":
        df = df[df["requester"] == CURRENT_USER["name"]]

    priority_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    df["_sort"] = df["final_priority"].map(priority_order).fillna(4)
    df = df.sort_values(["_sort", "ensemble_score"], ascending=[True, False])
    df = df.drop(columns=["_sort"])

    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    total    = len(df)
    df_page  = df.iloc[(page-1)*per_page : page*per_page]

    return jsonify({
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    (total + per_page - 1) // per_page,
        "data":     df_to_dict(df_page),
    })


@app.route("/api/exception/<exc_id>")
def api_exception_detail(exc_id):
    db = SessionLocal()
    try:
        exc = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()

        if not exc:
            return jsonify({"error": "Not found"}), 404

        if CURRENT_USER["role"] == "REQUESTER" and exc.requester != CURRENT_USER["name"]:
            return jsonify({"error": "Unauthorized View Context"}), 403

        try:
            workflow_history = json.loads(exc.workflow_history) if exc.workflow_history else []
        except Exception:
            workflow_history = []

        result = {
            "exception_id":    exc.exception_id,
            "requester":       exc.requester,
            "department":      exc.department,
            "renewal_count":   exc.renewal_count,
            "requester_email": exc.requester_email,
            "type":            exc.type,
            "justification":   exc.justification,
            "status":          exc.status,
            "risk_level":      exc.risk_level,
            "final_priority":  exc.final_priority,
            "ensemble_score":  exc.ensemble_score,
            "start_date":      exc.start_date.isoformat() if exc.start_date else None,
            "end_date":        exc.end_date.isoformat() if exc.end_date else None,
            "email_alert_sent": exc.email_alert_sent,
            "workflow_history": workflow_history
        }

        return jsonify(result)

    finally:
        db.close()


@app.route("/api/exception/create", methods=["POST"])
def create_exception():
    if not can_create(CURRENT_USER["role"]):
        return jsonify({"error": "Unauthorized action scope."}), 403

    global df_master
    data = request.json
    requester_email = data.get("requester_email")
    new_id = f"EXC-{len(df_master)+1:04d}"

    history = json.dumps([{
        "action": "CREATED",
        "user": CURRENT_USER["name"],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }])

    row = {
        "exception_id":   new_id,
        "requester":      CURRENT_USER["name"] if CURRENT_USER["role"] == "REQUESTER" else data.get("requester"),
        "department":     data.get("department"),
        "type":           data.get("type"),
        "justification":  data.get("justification"),
        "status":         "PENDING_REVIEW",
        "risk_level":     data.get("risk_level", "MEDIUM"),
        "final_priority": "MEDIUM",
        "is_anomaly":     0,
        "anomaly_type":   "NONE",
        "severity":       "LOW",
        "explanation":    "",
        "ensemble_score": 50,
        "start_date":     pd.to_datetime(data.get("start_date")),
        "end_date":       pd.to_datetime(data.get("end_date")),
        "alerts":         [],
        "workflow_history": history,
        "requester_email": requester_email,
    }

    df_master = pd.concat([df_master, pd.DataFrame([row])], ignore_index=True)
    save_registry()

    db = SessionLocal()
    record = ExceptionRecord(
        exception_id=new_id,
        requester=row["requester"],
        department=data.get("department"),
        type=data.get("type"),
        justification=data.get("justification"),
        status="PENDING_REVIEW",
        risk_level=data.get("risk_level", "MEDIUM"),
        final_priority="MEDIUM",
        ensemble_score=50,
        start_date=pd.to_datetime(data.get("start_date")).date(),
        end_date=pd.to_datetime(data.get("end_date")).date(),
        workflow_history=history,
        requester_email=requester_email,
        email_alert_sent="NO",
    )
    db.add(record)
    db.commit()
    db.close()

    return jsonify({"message": "Exception created", "exception_id": new_id})


@app.route("/api/exception/<exc_id>/approve", methods=["PUT"])
def approve_exception(exc_id):
    if not can_approve(CURRENT_USER["role"]):
        return jsonify({"error": "Only managers/admins can approve exceptions"}), 403

    global df_master
    idx = df_master[df_master["exception_id"] == exc_id].index
    if len(idx) == 0:
        return jsonify({"error": "Not found"}), 404

    db = SessionLocal()
    record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
    if not record:
        db.close()
        return jsonify({"error": "not found"}), 404

    record.status = "ACTIVE"
    db.commit()
    db.close()

    add_history(exc_id, "APPROVED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")
    add_history_db(exc_id, "APPROVED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")

    return jsonify({"message": "Exception approved"})


@app.route("/api/exception/<exc_id>/renew", methods=["PUT"])
def renew_exception(exc_id):
    global df_master
    idx = df_master[df_master["exception_id"] == exc_id].index
    if len(idx) == 0:
        return jsonify({"error": "Not found"}), 404

    db = SessionLocal()
    record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
    record.status = "RENEWAL_REQUESTED"
    db.commit()
    db.close()

    add_history(exc_id, "RENEWAL_REQUESTED", user=CURRENT_USER["name"])
    add_history_db(exc_id, "RENEWAL_REQUESTED", user=CURRENT_USER["name"])

    return jsonify({"message": "Renewal requested"})


@app.route("/api/exception/<exc_id>/revoke", methods=["PUT"])
def revoke_exception(exc_id):
    if not can_revoke(CURRENT_USER["role"]):
        return jsonify({"error": "Only administrators can revoke active exceptions"}), 403

    global df_master
    idx = df_master[df_master["exception_id"] == exc_id].index
    if len(idx) == 0:
        return jsonify({"error": "Not found"}), 404

    db = SessionLocal()
    record = db.query(ExceptionRecord).filter(ExceptionRecord.exception_id == exc_id).first()
    record.status = "REVOKED"
    db.commit()
    db.close()

    add_history(exc_id, "REVOKED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")
    add_history_db(exc_id, "REVOKED", user=f"{CURRENT_USER['name']} ({CURRENT_USER['role']})")

    return jsonify({"message": "Exception revoked"})


# ── CHARTS ───────────────────────────────────────────────────────────────────────

@app.route("/api/charts/risk_heatmap")
def chart_risk_heatmap():
    pivot = df_master.groupby(["department","type"])["ensemble_score"].mean().unstack(fill_value=0)
    fig = px.imshow(
        pivot,
        color_continuous_scale="RdYlGn_r",
        title="Average Risk Score: Department × Exception Type",
        labels={"color": "Avg Risk Score"},
        aspect="auto"
    )
    fig.update_layout(font=dict(family="Poppins, sans-serif", size=11), margin=dict(l=10,r=10,t=50,b=10), paper_bgcolor="white", plot_bgcolor="white")
    return json.dumps(fig, cls=PlotlyJSONEncoder)


@app.route("/api/charts/status_donut")
def chart_status_donut():
    counts = df_master["status"].value_counts()
    colors = {"ACTIVE":"#22c55e","EXPIRED":"#ef4444","REVOKED":"#6b7280","PENDING_REVIEW":"#f59e0b","RENEWAL_REQUESTED":"#3b82f6"}
    fig = go.Figure(go.Pie(
        labels=counts.index.tolist(), values=counts.values.tolist(), hole=0.55,
        marker_colors=[colors.get(s,"#94a3b8") for s in counts.index], textinfo="percent+label"
    ))
    fig.update_layout(title="Exception Status Distribution", font=dict(family="Poppins, sans-serif", size=11), showlegend=False, margin=dict(l=10,r=10,t=50,b=10))
    return json.dumps(fig, cls=PlotlyJSONEncoder)


@app.route("/api/charts/priority_bar")
def chart_priority_bar():
    counts = df_master["final_priority"].value_counts().reindex(["CRITICAL","HIGH","MEDIUM","LOW"], fill_value=0)
    fig = go.Figure(go.Bar(x=counts.index.tolist(), y=counts.values.tolist(), marker_color=["#dc2626","#f97316","#f59e0b","#22c55e"], text=counts.values.tolist(), textposition="outside"))
    fig.update_layout(title="Exceptions by Risk Priority", font=dict(family="Poppins, sans-serif", size=11), yaxis_title="Count", plot_bgcolor="white", margin=dict(l=10,r=10,t=50,b=10))
    return json.dumps(fig, cls=PlotlyJSONEncoder)


@app.route("/api/charts/timeline")
def chart_timeline():
    df = df_master.copy()
    df["month"] = df["start_date"].dt.to_period("M").astype(str)
    monthly = df.groupby("month").size().reset_index(name="count")
    fig = go.Figure(go.Scatter(x=monthly["month"], y=monthly["count"], mode="lines+markers", line=dict(color="#1a56db",width=2), marker=dict(size=6), fill="tozeroy", fillcolor="rgba(26,86,219,0.08)"))
    fig.update_layout(title="Exception Creation Timeline", font=dict(family="Poppins, sans-serif", size=11), xaxis_title="Month", yaxis_title="Exceptions Created", plot_bgcolor="white", margin=dict(l=10,r=10,t=50,b=10))
    return json.dumps(fig, cls=PlotlyJSONEncoder)


@app.route("/api/charts/score_distribution")
def chart_score_distribution():
    fig = go.Figure(go.Histogram(x=df_master["ensemble_score"], nbinsx=20, marker_color="#1a56db", opacity=0.8))
    fig.add_vline(x=20, line_dash="dash", line_color="#22c55e", annotation_text="LOW/MEDIUM")
    fig.add_vline(x=45, line_dash="dash", line_color="#f59e0b", annotation_text="MEDIUM/HIGH")
    fig.add_vline(x=70, line_dash="dash", line_color="#ef4444", annotation_text="HIGH/CRITICAL")
    fig.update_layout(title="Risk Score Distribution", font=dict(family="Poppins, sans-serif", size=11), xaxis_title="Ensemble Risk Score (0–100)", yaxis_title="Count", plot_bgcolor="white", margin=dict(l=10,r=10,t=50,b=10))
    return json.dumps(fig, cls=PlotlyJSONEncoder)


@app.route("/api/alerts")
def api_alerts():
    if CURRENT_USER["role"] == "REQUESTER":
        df = df_master[df_master["requester"] == CURRENT_USER["name"]].copy()
    else:
        df = df_master

    expiring = df[df["expiring_soon"] == 1].copy()
    overdue  = df[df["is_overdue"] == 1].copy()
    critical = df[(df["final_priority"] == "CRITICAL") & (df["status"].isin(["ACTIVE","PENDING_REVIEW"]))].copy()

    def build_alert_list(sub, alert_type, msg_fn):
        rows = []
        for _, r in sub.iterrows():
            rows.append({
                "exception_id": r["exception_id"],
                "type":         r["type"],
                "requester":    r["requester"],
                "department":   r["department"],
                "alert_type":   alert_type,
                "message":      msg_fn(r),
                "severity":     r["final_priority"],
                "end_date":     r["end_date"].strftime("%Y-%m-%d"),
            })
        return rows

    alerts = (
        build_alert_list(expiring, "EXPIRING_SOON", lambda r: f"Expires in {-int(r['days_since_expiry'])} days") +
        build_alert_list(overdue,  "OVERDUE",       lambda r: f"Overdue by {int(r['days_since_expiry'])} days — not revoked") +
        build_alert_list(critical, "CRITICAL_RISK", lambda r: f"Critical risk score: {r['ensemble_score']}")
    )
    seen = set()
    unique = []
    for a in alerts:
        if a["exception_id"] not in seen:
            seen.add(a["exception_id"])
            unique.append(a)
    return jsonify({"count": len(unique), "alerts": unique[:50]})


@app.route("/api/report/audit")
def api_audit_report():
    if CURRENT_USER["role"] == "REQUESTER":
        return jsonify({"report": "Access Denied: Requesters do not possess systemic compilation authority."}), 403

    df = df_master.copy()
    today_str = TODAY.strftime("%Y-%m-%d")
    active   = df[df["status"] == "ACTIVE"]
    high     = df[df["final_priority"].isin(["HIGH","CRITICAL"])]
    medium   = df[df["final_priority"] == "MEDIUM"]
    low      = df[df["final_priority"] == "LOW"]
    expiring = df[df["expiring_soon"] == 1]
    overdue  = df[df["is_overdue"] == 1]
    top_risky = df[df["final_priority"] == "CRITICAL"].nlargest(5, "ensemble_score")

    lines = [
        "EXCEPTION PORTFOLIO SUMMARY", "=" * 40, f"Report Date : {today_str}",
        f"Time Range  : {df['start_date'].min().strftime('%Y-%m-%d')} to {today_str}", "",
        "EXECUTIVE SUMMARY",
        f"Total Active Exceptions      : {len(active)}",
        f"  - CRITICAL/HIGH Risk       : {len(high)} (requires immediate attention)",
        f"  - MEDIUM Risk              : {len(medium)}",
        f"  - LOW Risk                 : {len(low)}", "",
        f"Expiring This Month          : {len(expiring)}",
        f"Expired (Not Revoked)        : {len(overdue)} (should be closed)", "",
        "BREAKDOWN BY TYPE"
    ]
    for t, cnt in df["type"].value_counts().items():
        base_risk = {"admin_access":"HIGH","encryption_waiver":"HIGH","data_access_exception":"HIGH","firewall_rule_open":"MEDIUM","password_policy_waiver":"MEDIUM","network_access_exception":"MEDIUM","dev_environment_access":"LOW"}.get(t,"MEDIUM")
        lines.append(f"  {t.replace('_',' ').title():<35}: {cnt:>4} ({base_risk} RISK)")

    lines += ["", "TOP HIGH-RISK EXCEPTIONS"]
    for i, (_, row) in enumerate(top_risky.iterrows(), 1):
        age = (TODAY - row["start_date"]).days
        lines.append(f"  {i}. {row['exception_id']} — {row['type'].replace('_',' ').title()} ({row['requester']}) — {age} DAYS OLD — Score: {row['ensemble_score']}")

    lines += ["", "RECOMMENDATIONS"]
    risk_map = {"admin_access":"Restrict to specific systems","encryption_waiver":"Re-evaluate encryption requirements","data_access_exception":"Implement data loss prevention","firewall_rule_open":"Apply IP whitelisting","password_policy_waiver":"Use passwordless authentication"}
    for _, row in top_risky.iterrows():
        lines.append(f"  → {row['exception_id']}: {risk_map.get(row['type'], 'Review and justify continued need')}")

    lines += [
        "", "NEXT AUDIT READINESS",
        f"  All {len(df)} exceptions documented",
        f"  {round((df['status'].isin(['ACTIVE','RENEWAL_REQUESTED','PENDING_REVIEW']).sum() / len(df)) * 100, 1)}% have approvals recorded",
        f"  {len(overdue)} exceptions not revoked after expiry",
        f"  {len(expiring)} exceptions due for renewal decision",
        "", "FRAMEWORK COMPLIANCE STATUS",
        "  NIST AC-2  : Account Management — tracked across all exceptions",
        "  GDPR Art.25: Data Protection by Design — waivers documented",
        "  CIS Ctrl 1 : Asset Inventory — 100% exception coverage"
    ]

    return jsonify({"report": "\n".join(lines)})


@app.route("/api/filters/options")
def api_filter_options():
    return jsonify({
        "statuses":    sorted(df_master["status"].unique().tolist()),
        "risk_levels": ["CRITICAL","HIGH","MEDIUM","LOW"],
        "types":       sorted(df_master["type"].unique().tolist()),
        "departments": sorted(df_master["department"].unique().tolist()),
        "priorities":  ["CRITICAL","HIGH","MEDIUM","LOW"],
    })


# ── TEST EMAIL ROUTE (remove before production) ──────────────────────────────────
@app.route("/test-email")
def test_email():
    send_email(
        subject="[GRC] Test Email",
        body="Scheduler and SMTP are working correctly.",
        recipient=EMAIL_USER
    )
    return "Test email sent — check your inbox and Flask logs."


# ── SCHEDULER STARTUP ────────────────────────────────────────────────────────────
scheduler = BackgroundScheduler()
scheduler.add_job(
    func=check_expiring_exceptions,
    trigger="interval",
    seconds=30,
    id="expiry_check",
    replace_existing=True
)
scheduler.start()
print("[SCHEDULER] Started — running every 30 seconds.")

import atexit
atexit.register(lambda: scheduler.shutdown(wait=False))


if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)  # use_reloader=False prevents double scheduler