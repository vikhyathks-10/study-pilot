import smtplib
import os

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import date
from dotenv import load_dotenv

load_dotenv()


def send_daily_nudge(rows, recipient_email):

    today = date.today().isoformat()

    today_tasks = [
        r for r in rows
        if r["date"] == today
    ]

    if not today_tasks:
        print("⚠️ No tasks found for today.")
        return

    # Read values from .env
    sender_email = os.getenv("GMAIL_USER")
    app_password = os.getenv("GMAIL_PASSWORD")

    # Debug checks
    print("Sender Email:", sender_email)
    print("Recipient Email:", recipient_email)
    print("Password Found:", app_password is not None)

    if not sender_email:
        raise ValueError(
            "GMAIL_USER not found in .env"
        )

    if not app_password:
        raise ValueError(
            "GMAIL_PASSWORD not found in .env"
        )

    table_rows = "".join(
        f"""
        <tr>
            <td>{r.get('subject', '')}</td>
            <td>{r.get('topic', '')}</td>
            <td>{r.get('minutes', 0)} min</td>
            <td>{r.get('notes', '')}</td>
        </tr>
        """
        for r in today_tasks
    )

    total_mins = sum(
        r.get("minutes", 0)
        for r in today_tasks
    )

    html = f"""
    <html>
    <body>

        <h2>📚 StudyPilot - {today}</h2>

        <table border="1" cellpadding="6" cellspacing="0">

            <tr>
                <th>Subject</th>
                <th>Topic</th>
                <th>Time</th>
                <th>Notes</th>
            </tr>

            {table_rows}

        </table>

        <p>
            <strong>
                Total today: {total_mins} minutes
            </strong>
        </p>

        <p>
            Stay consistent.
            See you tomorrow! 🚀
        </p>

    </body>
    </html>
    """

    msg = MIMEMultipart("alternative")

    msg["Subject"] = (
        f"StudyPilot - Your plan for {today}"
    )

    msg["From"] = sender_email
    msg["To"] = recipient_email

    msg.attach(
        MIMEText(html, "html")
    )

    with smtplib.SMTP(
        "smtp.gmail.com",
        587
    ) as server:

        server.starttls()

        server.login(
            sender_email,
            app_password
        )

        server.sendmail(
            sender_email,
            recipient_email,
            msg.as_string()
        )

    print(
        f"✅ Nudge sent successfully to "
        f"{recipient_email}"
    )

