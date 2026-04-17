from celery_app import celery
from models import db, Student, PlacementDrive, Application, Company
from datetime import datetime, timedelta
import csv
import os
import smtplib
import requests
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
from flask import current_app

load_dotenv()


def send_email(subject, html_body, to_email):
    """Send an email via SMTP (MailHog on localhost:1025 for dev)."""
    smtp_server = os.getenv('SMTP_SERVER', 'localhost')
    smtp_port = int(os.getenv('SMTP_PORT', 1025))
    smtp_user = os.getenv('SMTP_USERNAME', '')
    smtp_pass = os.getenv('SMTP_PASSWORD', '')
    from_email = smtp_user or 'noreply@placement.com'

    msg = MIMEMultipart('alternative')
    msg['Subject'] = subject
    msg['From'] = from_email
    msg['To'] = to_email
    msg.attach(MIMEText(html_body, 'html'))

    try:
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            if smtp_user and smtp_pass:
                server.starttls()
                server.login(smtp_user, smtp_pass)
            server.sendmail(from_email, to_email, msg.as_string())
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print(f"Failed to send email: {e}")
        return False


@celery.task(bind=True)
def send_daily_reminders(self):
    """Send daily reminders to students about upcoming deadlines via Google Chat webhook."""

    tomorrow = datetime.now().date() + timedelta(days=1)
    upcoming_drives = PlacementDrive.query.filter(
        PlacementDrive.status == 'approved',
        PlacementDrive.application_deadline == tomorrow
    ).all()

    if not upcoming_drives:
        return "No upcoming deadlines"

    for drive in upcoming_drives:
        message = (
            f"⏰ *Reminder:* Application deadline for *{drive.job_title}* "
            f"at *{drive.company.company_name}* is tomorrow!"
        )

        webhook_url = os.getenv('GOOGLE_CHAT_WEBHOOK')
        if webhook_url and 'YOUR_SPACE' not in webhook_url:
            try:
                requests.post(webhook_url, json={'text': message})
            except Exception as e:
                print(f"Webhook error: {e}")

        print(f"Reminder sent for drive: {drive.job_title}")

    return f"Reminders sent for {len(upcoming_drives)} drives"


@celery.task(bind=True)
def generate_monthly_report(self):
    """Generate monthly placement activity report and email it to admin."""

    today = datetime.now()
    first_day_this_month = today.replace(day=1)
    last_month_end = first_day_this_month - timedelta(days=1)
    last_month_start = last_month_end.replace(day=1)

    drives_conducted = PlacementDrive.query.filter(
        PlacementDrive.created_at >= last_month_start,
        PlacementDrive.created_at <= last_month_end,
        PlacementDrive.status == 'approved'
    ).count()

    applications = Application.query.filter(
        Application.application_date >= last_month_start,
        Application.application_date <= last_month_end
    ).all()

    students_applied = len(set(a.student_id for a in applications))
    students_selected = Application.query.filter(
        Application.application_date >= last_month_start,
        Application.application_date <= last_month_end,
        Application.status == 'selected'
    ).count()

    period = last_month_start.strftime('%B %Y')

    html_report = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Monthly Placement Report – {period}</title>
  <style>
    body {{ font-family: Arial, sans-serif; color: #333; padding: 20px; }}
    h1 {{ color: #2c3e50; }}
    h2 {{ color: #7f8c8d; font-size: 1rem; }}
    table {{ border-collapse: collapse; width: 400px; margin-top: 20px; }}
    th, td {{ border: 1px solid #ccc; padding: 10px 16px; text-align: left; }}
    th {{ background: #2c3e50; color: #fff; }}
    tr:nth-child(even) {{ background: #f9f9f9; }}
    .footer {{ margin-top: 30px; font-size: 0.85rem; color: #aaa; }}
  </style>
</head>
<body>
  <h1>📊 Monthly Placement Activity Report</h1>
  <h2>Period: {period}</h2>
  <table>
    <tr><th>Metric</th><th>Count</th></tr>
    <tr><td>Drives Conducted</td><td>{drives_conducted}</td></tr>
    <tr><td>Unique Students Applied</td><td>{students_applied}</td></tr>
    <tr><td>Students Selected</td><td>{students_selected}</td></tr>
    <tr><td>Total Applications</td><td>{len(applications)}</td></tr>
  </table>
  <p class="footer">Generated on {today.strftime('%d %B %Y at %H:%M')} by Placement Portal</p>
</body>
</html>"""

    report_dir = os.path.join(current_app.instance_path, 'reports')
    os.makedirs(report_dir, exist_ok=True)
    report_path = os.path.join(report_dir, f'report_{today.strftime("%Y%m")}.html')
    with open(report_path, 'w') as f:
        f.write(html_report)

    admin_email = os.getenv('ADMIN_EMAIL', 'admin@placement.com')
    send_email(
        subject=f"Placement Portal – Monthly Report ({period})",
        html_body=html_report,
        to_email=admin_email
    )

    print(f"Monthly report generated and emailed: {report_path}")
    return f"Report generated: {report_path}"


@celery.task(bind=True)
def export_applications_csv(self, student_id):
    """Export student's application history as CSV and notify via email."""

    student = Student.query.get(student_id)
    if not student:
        return None

    applications = Application.query.filter_by(student_id=student_id).all()

    export_dir = os.path.join(current_app.instance_path, 'exports')
    os.makedirs(export_dir, exist_ok=True)

    filename = f'applications_{student_id}_{datetime.now().strftime("%Y%m%d%H%M%S")}.csv'
    filepath = os.path.join(export_dir, filename)

    with open(filepath, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['Student ID', 'Company Name', 'Drive Title', 'Application Status', 'Application Date'])
        for app in applications:
            writer.writerow([
                student.id,
                app.drive.company.company_name,
                app.drive.job_title,
                app.status,
                app.application_date.strftime('%Y-%m-%d')
            ])

    return filename
