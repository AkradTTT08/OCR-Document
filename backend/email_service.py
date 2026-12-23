import os
import smtplib
import logging
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Tuple
from dotenv import dotenv_values

logger = logging.getLogger(__name__)


def _resolve_gmail_credentials() -> Tuple[str, str]:
    """
    Resolves GMAIL_USER and GMAIL_APP_PASSWORD safely:
    1. Prefer non-empty OS/Docker environment variables.
    2. Fallback to backend/.env and project-root .env ONLY if empty (never clobber valid Docker env vars).
    """
    gmail_user = (os.environ.get('GMAIL_USER') or '').strip()
    gmail_app_password = (os.environ.get('GMAIL_APP_PASSWORD') or '').strip()

    candidate_envs = [
        os.path.join(os.path.dirname(__file__), '.env'),
        os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env'),
    ]
    for env_path in candidate_envs:
        if gmail_user and gmail_app_password:
            break
        if os.path.exists(env_path):
            try:
                vals = dotenv_values(env_path)
                if not gmail_user and (vals.get('GMAIL_USER') or '').strip():
                    gmail_user = vals['GMAIL_USER'].strip()
                if not gmail_app_password and (vals.get('GMAIL_APP_PASSWORD') or '').strip():
                    gmail_app_password = vals['GMAIL_APP_PASSWORD'].strip()
            except Exception:
                pass

    # Strip spaces Google displays in 16-char App Passwords (e.g. "abcd efgh ijkl mnop")
    gmail_app_password = gmail_app_password.replace(' ', '')
    return gmail_user, gmail_app_password


def send_qa_report_detailed(
    recipient_email: str,
    doc_type: str,
    filename: str,
    report_content: str,
    excel_download_url: str = '',
    exit_criteria_eval: dict = None,
    excel_file_path: str = None,
) -> Tuple[bool, str]:
    """
    Sends a QA Consult report via Gmail SMTP (587 STARTTLS with automatic 465 SSL fallback).
    Returns (success: bool, error_message: str).
    """
    gmail_user, gmail_app_password = _resolve_gmail_credentials()

    if not gmail_user or not gmail_app_password:
        err = "ยังไม่ได้ตั้งค่า GMAIL_USER หรือ GMAIL_APP_PASSWORD ในไฟล์ .env ของเซิร์ฟเวอร์"
        logger.error(err)
        return False, err

    if not recipient_email:
        err = "ไม่พบอีเมลผู้รับ (Recipient email is empty)"
        logger.error(err)
        return False, err

    doc_type_str = ', '.join(doc_type) if isinstance(doc_type, list) else str(doc_type or 'Document')
    to_list = [e.strip() for e in str(recipient_email).split(',') if e.strip()]
    if not to_list:
        return False, "รูปแบบอีเมลผู้รับไม่ถูกต้อง"

    try:
        msg = MIMEMultipart()
        msg['From'] = gmail_user
        msg['To'] = ', '.join(to_list)
        msg['Subject'] = f"Spectra QA: รายงานผลการตรวจสอบเอกสาร {filename} ({doc_type_str})"

        # Load PNG logo (broad email client compatibility, with SVG fallback)
        public_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'svelte-app', 'public')
        png_path = os.path.join(public_dir, 'spectra-logo.png')
        svg_path = os.path.join(public_dir, 'spectra-favicon.svg')
        logo_html = ''
        logo_part = None
        try:
            if os.path.exists(png_path):
                with open(png_path, 'rb') as f:
                    logo_data = f.read()
                logo_part = MIMEBase('image', 'png')
                logo_part.set_payload(logo_data)
                encoders.encode_base64(logo_part)
                logo_part.add_header('Content-ID', '<spectra_logo>')
                logo_part.add_header('Content-Disposition', 'inline', filename='spectra-logo.png')
                logo_html = '<img src="cid:spectra_logo" alt="Spectra QA Logo" style="width: 42px; height: 42px; vertical-align: middle; margin-right: 12px; border-radius: 10px; border: 1px solid rgba(168, 85, 247, 0.35);">'
            elif os.path.exists(svg_path):
                with open(svg_path, 'rb') as f:
                    svg_data = f.read()
                logo_part = MIMEBase('image', 'svg+xml')
                logo_part.set_payload(svg_data)
                encoders.encode_base64(logo_part)
                logo_part.add_header('Content-ID', '<spectra_logo>')
                logo_part.add_header('Content-Disposition', 'inline', filename='spectra-favicon.svg')
                logo_html = '<img src="cid:spectra_logo" alt="Spectra QA Logo" style="width: 40px; height: 40px; vertical-align: middle; margin-right: 12px; border-radius: 8px;">'
        except Exception as e:
            logger.warning(f"Could not load logo for email: {e}")

        # Exit Criteria HTML Section
        exit_criteria_html = ''
        if exit_criteria_eval:
            status = exit_criteria_eval.get('status') or 'INCOMPLETE'
            score = exit_criteria_eval.get('score_percentage', 0)
            passed_cnt = exit_criteria_eval.get('passed_items', 0)
            failed_cnt = exit_criteria_eval.get('failed_items', 0)
            na_cnt = exit_criteria_eval.get('na_items', 0)
            
            badge_bg = '#64748B'
            badge_text = 'INCOMPLETE (ตรวจไม่ครบ — ยังสรุปว่าผ่านไม่ได้)'
            if status == 'PASSED':
                badge_bg = '#10B981'
                badge_text = 'PASSED (ผ่านบริบูรณ์)'
            elif str(status).startswith('UNVERIFIED'):
                badge_bg = '#64748B'
                badge_text = 'UNVERIFIED (ประเมินโดย AI ฝั่ง MCP client — ยังไม่ใช่ผลยืนยันจาก Spectra)'
            elif status == 'CONDITIONAL_PASSED':
                badge_bg = '#F59E0B'
                badge_text = 'CONDITIONAL PASSED (ผ่านแบบมีเงื่อนไข)'
            elif status == 'REJECTED':
                badge_bg = '#EF4444'
                badge_text = 'REJECTED (ไม่ผ่าน - ต้องส่งตรวจใหม่)'

            failed_items_html = ''
            failed_list = [i for i in exit_criteria_eval.get('items', []) if i.get('status') == 'FAIL']
            if failed_list:
                failed_items_html += '<div style="margin-top: 12px; text-align: left;"><strong style="color: #991b1b;">⚠️ รายการที่ไม่ผ่านเกณฑ์ (Failed Checklist Items):</strong><ul style="margin: 8px 0; padding-left: 20px;">'
                for fi in failed_list:
                    failed_items_html += f"""
                        <li style="margin-bottom: 6px; color: #4b5563;">
                            <strong style="color: #b91c1C;">[{fi.get('item_code')}] {fi.get('category')}</strong> ({fi.get('severity')}): {fi.get('question_text')}<br>
                            <span style="font-size: 12px; color: #6b7280;">📌 {fi.get('remarks')}</span>
                        </li>
                    """
                failed_items_html += '</ul></div>'
            elif status == 'PASSED':
                failed_items_html = '<p style="margin: 8px 0 0 0; color: #065f46; font-size: 13px;">✅ เอกสารผ่านเกณฑ์มาตรฐานครบทุกรายการ ไม่พบข้อผิดพลาดรุนแรง</p>'

            exit_criteria_html = f"""
                <div style="margin: 20px 0; padding: 20px; background: #ffffff; border: 1px solid #e5e7eb; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.05);">
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #f3f4f6; padding-bottom: 12px; margin-bottom: 12px;">
                        <h3 style="margin: 0; font-size: 16px; color: #1f2937;">📋 ผลการประเมิน Exit Criteria Review Gate</h3>
                        <span style="display: inline-block; padding: 6px 14px; background: {badge_bg}; color: white; border-radius: 20px; font-weight: bold; font-size: 13px;">{badge_text}</span>
                    </div>
                    <p style="margin: 4px 0; font-size: 14px; color: #4b5563;">
                        คะแนนความสมบูรณ์: <strong style="color: #4f46e5;">{score}%</strong> (ผ่าน {passed_cnt} ข้อ / ไม่ผ่าน {failed_cnt} ข้อ / ข้าม {na_cnt} ข้อ / ประเมินไม่ได้ {exit_criteria_eval.get('unknown_items', 0)} ข้อ)
                    </p>
                    <p style="margin: 4px 0; font-size: 13px; color: #6b7280; italic;">
                        {exit_criteria_eval.get('summary_remarks', '')}
                    </p>
                    {failed_items_html}
                </div>
            """

        # Excel download section
        excel_section = ''
        if excel_download_url:
            excel_section = f"""
                <div style="margin: 20px 0; padding: 20px; background: linear-gradient(135deg, #7c3aed15, #3b82f615); border: 1px solid #7c3aed30; border-radius: 12px; text-align: center;">
                    <p style="margin: 0 0 12px 0; font-size: 14px; color: #555;">📊 รายงาน QA Report (Excel) แนบในอีเมลและพร้อมดาวน์โหลด</p>
                    <a href="{excel_download_url}" 
                       style="display: inline-block; padding: 12px 32px; background: linear-gradient(135deg, #7c3aed, #6d28d9); color: white; text-decoration: none; border-radius: 8px; font-weight: 600; font-size: 14px; box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);">
                        ⬇️ ดาวน์โหลด Excel QA Report (พร้อม Sheet Exit Criteria)
                    </a>
                    <p style="margin: 10px 0 0 0; font-size: 12px; color: #999;">หรือเปิดดูไฟล์แนบ .xlsx ด้านล่างอีเมลฉบับนี้</p>
                </div>
            """

        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ padding: 20px; }}
                .header {{ background-color: #7c3aed; color: white; padding: 16px 20px; border-radius: 8px 8px 0 0; }}
                .content {{ background-color: #f9fafb; padding: 20px; border: 1px solid #e5e7eb; border-radius: 0 0 8px 8px; }}
                pre {{ white-space: pre-wrap; font-family: inherit; background: #ffffff; padding: 15px; border-radius: 8px; border: 1px solid #e5e7eb; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    {logo_html}
                    <h2 style="display: inline-block; vertical-align: middle; margin: 0;">Spectra QA Consult & Exit Criteria Report</h2>
                </div>
                <div class="content">
                    <p>เรียนผู้ใช้งาน,</p>
                    <p>ระบบ Spectra QA ได้ทำการตรวจสอบเอกสาร <b>{filename}</b> ประเภท <b>{doc_type}</b> เรียบร้อยแล้ว</p>
                    
                    {exit_criteria_html}
                    {excel_section}
                    
                    <hr style="border: 0; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    <h4 style="margin: 0 0 10px 0; color: #374151;">📝 รายงานผลการวิเคราะห์ QA Consult (Detailed Findings):</h4>
                    <pre>{report_content}</pre>
                    <hr style="border: 0; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                    <p><small style="color: #9ca3af;">สร้างโดย Spectra QA Intelligent Analysis System | Powered by Gemini AI</small></p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_content, 'html'))
        if logo_part:
            msg.attach(logo_part)

        # Resolve and attach Excel file directly
        target_excel_path = None
        if excel_file_path and os.path.exists(excel_file_path):
            target_excel_path = excel_file_path
        elif excel_download_url:
            url_path = urllib.parse.unquote(urllib.parse.urlparse(excel_download_url).path)
            base_fname = os.path.basename(url_path)
            for cand_dir in (
                os.path.join(os.path.dirname(os.path.dirname(__file__)), 'reports'),
                os.path.join(os.path.dirname(__file__), 'reports'),
            ):
                candidate_path = os.path.join(cand_dir, base_fname)
                if os.path.exists(candidate_path):
                    target_excel_path = candidate_path
                    break

        if target_excel_path and os.path.exists(target_excel_path):
            try:
                with open(target_excel_path, 'rb') as ef:
                    excel_data = ef.read()
                excel_attachment_part = MIMEBase('application', 'vnd.openxmlformats-officedocument.spreadsheetml.sheet')
                excel_attachment_part.set_payload(excel_data)
                encoders.encode_base64(excel_attachment_part)
                attach_filename = os.path.basename(target_excel_path)
                excel_attachment_part.add_header('Content-Disposition', 'attachment', filename=attach_filename)
                msg.attach(excel_attachment_part)
                logger.info(f"Attached Excel report to email: {attach_filename}")
            except Exception as ef_err:
                logger.warning(f"Could not attach Excel file to email: {ef_err}")

        text = msg.as_string()

        # Send email: Try Gmail SMTP 587 (STARTTLS) first, auto-fallback to 465 (SMTP_SSL)
        logger.info(f"Connecting to Gmail SMTP to send email to {to_list}...")
        last_err = None
        for mode in ("starttls_587", "ssl_465"):
            server = None
            try:
                if mode == "starttls_587":
                    server = smtplib.SMTP('smtp.gmail.com', 587, timeout=15)
                    server.ehlo()
                    server.starttls()
                    server.ehlo()
                else:
                    server = smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=15)
                    server.ehlo()
                server.login(gmail_user, gmail_app_password)
                server.sendmail(gmail_user, to_list, text)
                server.quit()
                logger.info(f"Successfully sent QA report to {to_list} via {mode}")
                return True, ""
            except smtplib.SMTPAuthenticationError as auth_err:
                logger.error(f"Gmail SMTP Authentication failed: {auth_err}")
                return False, "ยืนยันตัวตน Gmail ไม่สำเร็จ (GMAIL_USER หรือ GMAIL_APP_PASSWORD ไม่ถูกต้อง/หมดอายุ กรุณาสร้าง App Password 16 หลักใหม่ใน Google Account)"
            except Exception as smtp_err:
                last_err = smtp_err
                logger.warning(f"Gmail SMTP attempt ({mode}) failed: {smtp_err}")
                try:
                    if server:
                        server.quit()
                except Exception:
                    pass

        err_msg = f"เชื่อมต่อเซิร์ฟเวอร์อีเมล Gmail ไม่สำเร็จ (ลองทั้งพอร์ต 587 และ 465 แล้ว): {last_err}"
        logger.error(err_msg)
        return False, err_msg
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}", exc_info=True)
        return False, f"เกิดข้อผิดพลาดขณะสร้างหรือส่งอีเมล: {e}"


def send_qa_report(
    recipient_email: str,
    doc_type: str,
    filename: str,
    report_content: str,
    excel_download_url: str = '',
    exit_criteria_eval: dict = None,
    excel_file_path: str = None,
) -> bool:
    """Backward-compatible wrapper returning bool."""
    ok, _ = send_qa_report_detailed(
        recipient_email=recipient_email,
        doc_type=doc_type,
        filename=filename,
        report_content=report_content,
        excel_download_url=excel_download_url,
        exit_criteria_eval=exit_criteria_eval,
        excel_file_path=excel_file_path,
    )
    return ok

