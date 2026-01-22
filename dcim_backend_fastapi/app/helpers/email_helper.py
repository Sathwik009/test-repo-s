"""
Email helper utilities for sending SMTP notifications from the DCIM backend.
"""
from email.message import EmailMessage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import Iterable, List, Optional, Sequence, Tuple
import smtplib

from app.core.config import settings
from app.core.logger import app_logger


def _normalize_recipients(recipients: Sequence[Optional[str]]) -> List[str]:
    """Filter out empty recipients and return a unique list."""
    seen = set()
    normalized: List[str] = []
    for recipient in recipients:
        if recipient and recipient not in seen:
            normalized.append(recipient)
            seen.add(recipient)
    return normalized


def send_email(
    subject: str,
    body: str,
    recipients: Sequence[Optional[str]],
    attachments: Optional[List[Tuple[bytes, str, str]]] = None,
) -> None:
    """
    Send a plain-text email via configured SMTP settings with optional attachments.

    Args:
        subject: Email subject line.
        body: Plain-text body.
        recipients: Iterable of recipient email addresses (duplicates/empties removed).
        attachments: Optional list of tuples (file_bytes, filename, content_type).
    """
    to_addresses = _normalize_recipients(recipients)
    if not to_addresses:
        app_logger.warning("Email send skipped because no recipients were provided.")
        return

    if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
        app_logger.warning("SMTP settings missing (host/from). Cannot send email.")
        return

    # Use MIMEMultipart if we have attachments, otherwise use EmailMessage
    if attachments:
        message = MIMEMultipart()
        message["Subject"] = subject
        message["From"] = settings.SMTP_FROM_EMAIL
        message["To"] = ", ".join(to_addresses)
        message.attach(MIMEText(body, "plain"))
        
        # Add attachments
        for file_bytes, filename, content_type in attachments:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(file_bytes)
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f'attachment; filename= "{filename}"',
            )
            message.attach(part)
    else:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = settings.SMTP_FROM_EMAIL
        message["To"] = ", ".join(to_addresses)
        message.set_content(body)

    try:
        if settings.SMTP_USE_SSL:
            smtp_class = smtplib.SMTP_SSL
        else:
            smtp_class = smtplib.SMTP

        with smtp_class(
            host=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            timeout=settings.SMTP_TIMEOUT,
        ) as smtp:
            if not settings.SMTP_USE_SSL and settings.SMTP_USE_TLS:
                smtp.starttls()

            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)

            smtp.send_message(message)
            app_logger.info(
                "Sent email",
                extra={"subject": subject, "recipients": to_addresses, "attachments": len(attachments) if attachments else 0},
            )
    except Exception:
        app_logger.exception("Failed to send email via SMTP")


def format_bulk_upload_report(
    job_id: str,
    summary: Optional[dict],
    results: Iterable[dict],
    failure_reason: Optional[str] = None,
) -> str:
    """
    Build a human-readable report body for a bulk upload job.
    """
    lines = [
        f"Bulk upload job {job_id} has completed processing.",
    ]

    if failure_reason:
        lines.append("")
        lines.append("Status: FAILED")
        lines.append(f"Reason: {failure_reason}")
    elif summary:
        lines.append("")
        lines.append("Status: COMPLETED")
        lines.append(f"Entity: {summary.get('entity')}")
        lines.append(f"Total rows: {summary.get('total_rows')}")
        # For multi-entity types, show total_rows as processed rows (actual CSV rows)
        # For single entity types, show the processed count
        processed_count = summary.get('total_rows', summary.get('processed', 0))
        lines.append(f"Processed rows: {processed_count}")
        lines.append(f"Successful rows: {summary.get('success')}")
        lines.append(f"Failed rows: {summary.get('errors')}")
        if summary.get("unprocessed") is not None and summary.get("unprocessed") > 0:
            lines.append(f"Unprocessed rows: {summary.get('unprocessed')}")
        if summary.get("aborted"):
            lines.append("Processing stopped early because skip_errors was disabled.")

    # Removed "Row results:" section - details are in the attached CSV file

    return "\n".join(lines)


def send_bulk_upload_report(
    job_id: str,
    summary: Optional[dict],
    results: Iterable[dict],
    recipients: Sequence[Optional[str]],
    failure_reason: Optional[str] = None,
    error_csv_bytes: Optional[bytes] = None,
) -> None:
    """
    Format and send the standard bulk upload report email with optional error CSV attachment.
    
    Args:
        job_id: Job identifier
        summary: Summary dictionary with processing statistics
        results: Iterable of row processing results
        recipients: Email recipients
        failure_reason: Optional failure reason if job failed
        error_csv_bytes: Optional CSV file bytes containing error rows
    """
    entity_name = summary.get("entity", "entities") if summary else "entities"
    subject = f"DCIM Bulk Upload Report | Job {job_id}"
    body = format_bulk_upload_report(
        job_id=job_id,
        summary=summary,
        results=results,
        failure_reason=failure_reason,
    )
    
    # Add note about error report attachment and prepare attachments if present
    attachments = None
    if error_csv_bytes:
        body += "\n\n"
        body += "An error report CSV file has been attached containing all rows that encountered errors during processing."
        filename = f"bulk_upload_errors_{job_id}.csv"
        attachments = [(error_csv_bytes, filename, "text/csv")]
    
    send_email(subject=subject, body=body, recipients=recipients, attachments=attachments)

