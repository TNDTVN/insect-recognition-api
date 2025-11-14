import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from jinja2 import Template
import logging
from ..core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        self.smtp_server = settings.smtp_server
        self.smtp_port = settings.smtp_port
        self.smtp_username = settings.smtp_user
        self.smtp_password = settings.smtp_password
        self.from_email = settings.smtp_user
        self.from_name = "InsectVision Pro"

        logger.info(
            f"SMTP Config: Server={self.smtp_server}, Port={self.smtp_port}")

    async def send_verification_email(self, email: str, verification_token: str, username: str = ""):
        verification_link = f"{settings.frontend_url}/verify-email?token={verification_token}"

        # HTML Template cho email xác minh (giữ nguyên như bạn đã cung cấp)
        html_template = """
        <!DOCTYPE html>
        <html lang="vi">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Xác Minh Tài Khoản - InsectVision Pro</title>
            <style>
                /* Giữ nguyên style như bạn đã cung cấp */
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                body { 
                    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; 
                    background: #f0fdf4;
                    margin: 0; 
                    padding: 20px; 
                    line-height: 1.6;
                    color: #1f2937;
                }
                .container { 
                    max-width: 580px; 
                    margin: 0 auto; 
                    background: white; 
                    border-radius: 20px; 
                    overflow: hidden; 
                    box-shadow: 0 10px 40px rgba(0,0,0,0.08);
                    border: 1px solid #e5e7eb;
                }
                .header { 
                    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                    padding: 50px 40px 40px; 
                    text-align: center; 
                    color: white; 
                }
                .logo {
                    font-size: 32px;
                    font-weight: 800;
                    margin-bottom: 16px;
                }
                .header h1 { 
                    margin: 0; 
                    font-size: 32px; 
                    font-weight: 700;
                    margin-bottom: 12px;
                }
                .header p {
                    margin: 0;
                    opacity: 0.95;
                    font-size: 16px;
                }
                .content { 
                    padding: 50px 40px 40px; 
                    color: #374151;
                }
                .greeting {
                    font-size: 20px;
                    font-weight: 600;
                    color: #111827;
                    margin-bottom: 24px;
                }
                .description {
                    font-size: 16px; 
                    line-height: 1.7;
                    margin-bottom: 32px;
                    color: #6b7280;
                }
                .steps-container {
                    background: #f8fafc;
                    border-radius: 16px;
                    padding: 32px;
                    margin: 40px 0;
                    border: 1px solid #f1f5f9;
                }
                .steps-title {
                    font-size: 18px;
                    font-weight: 600;
                    color: #111827;
                    margin-bottom: 24px;
                    text-align: center;
                }
                .step {
                    display: flex;
                    align-items: center;
                    margin-bottom: 24px;
                }
                .step:last-child {
                    margin-bottom: 0;
                }
                .step-number {
                    background: #10b981;
                    color: white;
                    width: 32px;
                    height: 32px;
                    border-radius: 50%;
                    display: table-cell;
                    vertical-align: middle;
                    text-align: center;
                    font-size: 14px;
                    font-weight: 700;
                    margin-right: 16px;
                    flex-shrink: 0;
                }
                .step-content {
                    flex: 1;
                }
                .step-text {
                    font-size: 15px;
                    line-height: 1.6;
                    color: #4b5563;
                }
                .warning { 
                    background: #fffbeb;
                    color: #92400e; 
                    padding: 24px; 
                    border-radius: 12px; 
                    margin: 32px 0; 
                    font-size: 14px;
                    border: 1px solid #fcd34d;
                }
                .warning strong {
                    display: block;
                    margin-bottom: 8px;
                    font-size: 15px;
                }
                .link-box {
                    background: #f8fafc;
                    border: 1px solid #e5e7eb;
                    border-radius: 12px;
                    padding: 20px;
                    margin: 24px 0;
                    word-break: break-all;
                    font-family: 'SF Mono', 'Monaco', 'Consolas', monospace;
                    font-size: 13px;
                    color: #374151;
                }
                .signature {
                    margin-top: 40px;
                    padding-top: 32px;
                    border-top: 1px solid #f3f4f6;
                }
                .signature p {
                    font-size: 15px;
                    color: #6b7280;
                }
                .footer { 
                    background: #f8fafc; 
                    padding: 32px 40px; 
                    text-align: center; 
                    font-size: 13px; 
                    color: #9ca3af;
                }
                .footer p {
                    margin-bottom: 8px;
                }
                .footer p:last-child {
                    margin-bottom: 0;
                }
                .brand {
                    color: #10b981;
                    font-weight: 600;
                }
                @media (max-width: 600px) {
                    body {
                        padding: 12px;
                    }
                    .container {
                        border-radius: 16px;
                    }
                    .header {
                        padding: 40px 24px 32px;
                    }
                    .header h1 {
                        font-size: 26px;
                    }
                    .content {
                        padding: 32px 24px;
                    }
                    .steps-container {
                        padding: 24px;
                    }
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="logo">🪲 InsectVision Pro</div>
                    <h1>Xác Minh Tài Khoản</h1>
                    <p>Hệ thống nhận dạng côn trùng thông minh</p>
                </div>
                <div class="content">
                    <div class="greeting">
                        Xin chào{% if username %} {{ username }}{% endif %},
                    </div>
                    <div class="description">
                        Cảm ơn bạn đã đăng ký tài khoản tại InsectVision Pro! 
                        Vui lòng nhấp vào nút bên dưới để xác minh địa chỉ email của bạn và kích hoạt tài khoản.
                    </div>
                    <div style="text-align: center; margin: 40px 0;">
                        <a href="{{ verification_link }}" style="display: inline-block; padding: 18px 48px; background: linear-gradient(135deg, #10b981 0%, #059669 100%); color: white !important; text-decoration: none; border-radius: 14px; font-weight: 600; font-size: 16px; box-shadow: 0 6px 20px rgba(16, 185, 129, 0.25); transition: all 0.3s ease; text-align: center; min-width: 220px;">
                            <span style="margin-right: 8px;">✅</span>Xác Minh Email
                        </a>
                    </div>
                    <div class="steps-container">
                        <div class="steps-title">Hướng dẫn thực hiện</div>
                        <div class="step">
                            <div class="step-number">1</div>
                            <div class="step-content">
                                <div class="step-text">Nhấp vào nút "Xác Minh Email" phía trên</div>
                            </div>
                        </div>
                        <div class="step">
                            <div class="step-number">2</div>
                            <div class="step-content">
                                <div class="step-text">Đăng nhập bằng tài khoản của bạn</div>
                            </div>
                        </div>
                        <div class="step">
                            <div class="step-number">3</div>
                            <div class="step-content">
                                <div class="step-text">Bắt đầu sử dụng InsectVision Pro</div>
                            </div>
                        </div>
                    </div>
                    <div class="warning">
                        <strong>Lưu ý quan trọng</strong>
                        Liên kết xác minh này chỉ có hiệu lực trong <strong>24 giờ</strong>. 
                        Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email này.
                    </div>
                    <div>
                        <p style="margin-bottom: 12px; color: #6b7280; font-size: 14px;">
                            Nếu nút trên không hoạt động, bạn có thể sao chép và dán đường link sau vào trình duyệt:
                        </p>
                        <div class="link-box">
                            {{ verification_link }}
                        </div>
                    </div>
                    <div class="signature">
                        <p>
                            <strong>Trân trọng,</strong><br>
                            Đội ngũ hỗ trợ <span class="brand">InsectVision Pro</span>
                        </p>
                    </div>
                </div>
                <div class="footer">
                    <p>© 2025 InsectVision Pro. Hệ thống nhận dạng côn trùng thông minh.</p>
                    <p>Đây là email tự động, vui lòng không trả lời email này.</p>
                    <p>Nếu bạn cần hỗ trợ thêm, vui lòng liên hệ: 0022410169@student.dthu.edu.vn</p>
                </div>
            </div>
        </body>
        </html>
        """

        # Render template với dữ liệu
        html_content = Template(html_template).render(
            verification_link=verification_link,
            username=username,
            token=verification_token
        )

        # Tạo message
        message = MIMEMultipart()
        message['From'] = f"{self.from_name} <{self.from_email}>"
        message['To'] = email
        message['Subject'] = "✅ Xác Minh Tài Khoản - InsectVision Pro"

        # Thêm HTML content
        html_part = MIMEText(html_content, 'html', 'utf-8')
        message.attach(html_part)

        # Gửi email
        await self._send_email(message, email)

    async def send_password_reset_email(self, email: str, reset_token: str, username: str = ""):
        """Gửi email reset password với template tối ưu"""
        reset_link = f"{settings.frontend_url}/reset-password?token={reset_token}"

        # HTML Template cho email đặt lại mật khẩu
        html_template = """
        <!DOCTYPE html>
        <html lang="vi">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Đặt Lại Mật Khẩu - InsectVision Pro</title>
            <style>
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }
                body { 
                    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; 
                    background: #f0fdf4;
                    margin: 0; 
                    padding: 20px; 
                    line-height: 1.6;
                    color: #1f2937;
                }
                .container { 
                    max-width: 580px; 
                    margin: 0 auto; 
                    background: white; 
                    border-radius: 20px; 
                    overflow: hidden; 
                    box-shadow: 0 10px 40px rgba(0,0,0,0.08);
                    border: 1px solid #e5e7eb;
                }
                .header { 
                    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                    padding: 50px 40px 40px; 
                    text-align: center; 
                    color: white; 
                }
                .logo {
                    font-size: 32px;
                    font-weight: 800;
                    margin-bottom: 16px;
                }
                .header h1 { 
                    margin: 0; 
                    font-size: 32px; 
                    font-weight: 700;
                    margin-bottom: 12px;
                }
                .header p {
                    margin: 0;
                    opacity: 0.95;
                    font-size: 16px;
                }
                .content { 
                    padding: 50px 40px 40px; 
                    color: #374151;
                }
                .greeting {
                    font-size: 20px;
                    font-weight: 600;
                    color: #111827;
                    margin-bottom: 24px;
                }
                .description {
                    font-size: 16px; 
                    line-height: 1.7;
                    margin-bottom: 32px;
                    color: #6b7280;
                }
                .steps-container {
                    background: #f8fafc;
                    border-radius: 16px;
                    padding: 32px;
                    margin: 40px 0;
                    border: 1px solid #f1f5f9;
                }
                .steps-title {
                    font-size: 18px;
                    font-weight: 600;
                    color: #111827;
                    margin-bottom: 24px;
                    text-align: center;
                }
                .step {
                    display: flex;
                    align-items: center;
                    margin-bottom: 24px;
                }
                .step:last-child {
                    margin-bottom: 0;
                }
                .step-number {
                    background: #10b981;
                    color: white;
                    width: 32px;
                    height: 32px;
                    border-radius: 50%;
                    display: table-cell;
                    vertical-align: middle;
                    text-align: center;
                    font-size: 14px;
                    font-weight: 700;
                    margin-right: 16px;
                    flex-shrink: 0;
                }
                .step-content {
                    flex: 1;
                }
                .step-text {
                    font-size: 15px;
                    line-height: 1.6;
                    color: #4b5563;
                }
                .warning { 
                    background: #fffbeb;
                    color: #92400e; 
                    padding: 24px; 
                    border-radius: 12px; 
                    margin: 32px 0; 
                    font-size: 14px;
                    border: 1px solid #fcd34d;
                }
                .warning strong {
                    display: block;
                    margin-bottom: 8px;
                    font-size: 15px;
                }
                .link-box {
                    background: #f8fafc;
                    border: 1px solid #e5e7eb;
                    border-radius: 12px;
                    padding: 20px;
                    margin: 24px 0;
                    word-break: break-all;
                    font-family: 'SF Mono', 'Monaco', 'Consolas', monospace;
                    font-size: 13px;
                    color: #374151;
                }
                .signature {
                    margin-top: 40px;
                    padding-top: 32px;
                    border-top: 1px solid #f3f4f6;
                }
                .signature p {
                    font-size: 15px;
                    color: #6b7280;
                }
                .footer { 
                    background: #f8fafc; 
                    padding: 32px 40px; 
                    text-align: center; 
                    font-size: 13px; 
                    color: #9ca3af;
                }
                .footer p {
                    margin-bottom: 8px;
                }
                .footer p:last-child {
                    margin-bottom: 0;
                }
                .brand {
                    color: #10b981;
                    font-weight: 600;
                }
                @media (max-width: 600px) {
                    body {
                        padding: 12px;
                    }
                    .container {
                        border-radius: 16px;
                    }
                    .header {
                        padding: 40px 24px 32px;
                    }
                    .header h1 {
                        font-size: 26px;
                    }
                    .content {
                        padding: 32px 24px;
                    }
                    .steps-container {
                        padding: 24px;
                    }
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <div class="logo">🪲 InsectVision Pro</div>
                    <h1>Đặt Lại Mật Khẩu</h1>
                    <p>Hệ thống nhận dạng côn trùng thông minh</p>
                </div>
                <div class="content">
                    <div class="greeting">
                        Xin chào{% if username %} {{ username }}{% endif %},
                    </div>
                    <div class="description">
                        Bạn đã yêu cầu đặt lại mật khẩu cho tài khoản của mình tại InsectVision Pro. 
                        Vui lòng nhấp vào nút bên dưới để đặt lại mật khẩu của bạn.
                    </div>
                    <div style="text-align: center; margin: 40px 0;">
                        <a href="{{ reset_link }}" style="display: inline-block; padding: 18px 48px; background: linear-gradient(135deg, #10b981 0%, #059669 100%); color: white !important; text-decoration: none; border-radius: 14px; font-weight: 600; font-size: 16px; box-shadow: 0 6px 20px rgba(16, 185, 129, 0.25); transition: all 0.3s ease; text-align: center; min-width: 220px;">
                            <span style="margin-right: 8px;">🔐</span>Đặt Lại Mật Khẩu
                        </a>
                    </div>
                    <div class="steps-container">
                        <div class="steps-title">Hướng dẫn thực hiện</div>
                        <div class="step">
                            <div class="step-number">1</div>
                            <div class="step-content">
                                <div class="step-text">Nhấp vào nút "Đặt Lại Mật Khẩu" phía trên</div>
                            </div>
                        </div>
                        <div class="step">
                            <div class="step-number">2</div>
                            <div class="step-content">
                                <div class="step-text">Nhập mật khẩu mới của bạn</div>
                            </div>
                        </div>
                        <div class="step">
                            <div class="step-number">3</div>
                            <div class="step-content">
                                <div class="step-text">Đăng nhập với mật khẩu mới</div>
                            </div>
                        </div>
                    </div>
                    <div class="warning">
                        <strong>Lưu ý quan trọng</strong>
                        Liên kết đặt lại mật khẩu này chỉ có hiệu lực trong <strong>1 giờ</strong>. 
                        Nếu bạn không thực hiện yêu cầu này, vui lòng bỏ qua email này.
                    </div>
                    <div>
                        <p style="margin-bottom: 12px; color: #6b7280; font-size: 14px;">
                            Nếu nút trên không hoạt động, bạn có thể sao chép và dán đường link sau vào trình duyệt:
                        </p>
                        <div class="link-box">
                            {{ reset_link }}
                        </div>
                    </div>
                    <div class="signature">
                        <p>
                            <strong>Trân trọng,</strong><br>
                            Đội ngũ hỗ trợ <span class="brand">InsectVision Pro</span>
                        </p>
                    </div>
                </div>
                <div class="footer">
                    <p>© 2025 InsectVision Pro. Hệ thống nhận dạng côn trùng thông minh.</p>
                    <p>Đây là email tự động, vui lòng không trả lời email này.</p>
                    <p>Nếu bạn cần hỗ trợ thêm, vui lòng liên hệ: 0022410169@student.dthu.edu.vn</p>
                </div>
            </div>
        </body>
        </html>
        """

        html_content = Template(html_template).render(
            reset_link=reset_link,
            username=username,
            token=reset_token
        )

        message = MIMEMultipart()
        message['From'] = f"{self.from_name} <{self.from_email}>"
        message['To'] = email
        message['Subject'] = "🔐 Đặt Lại Mật Khẩu - InsectVision Pro"

        html_part = MIMEText(html_content, 'html', 'utf-8')
        message.attach(html_part)

        await self._send_email(message, email)

    async def _send_email(self, message, recipient_email: str):
        """Gửi email thông qua SMTP server"""
        try:
            logger.info(
                f"Connecting to SMTP server {self.smtp_server}:{self.smtp_port}")

            if not all([self.smtp_server, self.smtp_username, self.smtp_password]):
                logger.error("SMTP configuration is incomplete")
                raise Exception("SMTP configuration is incomplete")

            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.ehlo()
            server.starttls()
            server.ehlo()

            logger.info(f"Authenticating SMTP user {self.smtp_username}")
            server.login(self.smtp_username, self.smtp_password)

            logger.info(f"Sending email to {recipient_email}")
            server.sendmail(self.from_email, recipient_email,
                            message.as_string())
            logger.info(f"Email sent successfully to {recipient_email}")

        except Exception as e:
            logger.error(
                f"Failed to send email to {recipient_email}: {str(e)}")
            raise Exception(f"Failed to send email: {str(e)}")
        finally:
            try:
                server.quit()
            except:
                pass


email_service = EmailService()
