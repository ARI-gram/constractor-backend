# companies/email_utils.py
"""
Email utilities for sending company and user credentials
"""
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


def send_company_admin_credentials(
    company_name: str,
    admin_email: str,
    admin_name: str,
    temporary_password: str,
    subscription_plan: str = None
) -> bool:
    """
    Send email with admin credentials for a newly created company

    Args:
        company_name: Name of the company
        admin_email: Email address of the admin
        admin_name: Full name of the admin
        temporary_password: Temporary password generated
        subscription_plan: Optional subscription plan name

    Returns:
        bool: True if email sent successfully, False otherwise
    """

    subject = f'Welcome to SiteTrust - Your Company Account is Ready'

    login_url = f'{settings.FRONTEND_URL}/login'
    support_email = settings.DEFAULT_FROM_EMAIL

    # Create HTML email content
    html_message = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px 10px 0 0;
                text-align: center;
            }}
            .content {{
                background: #ffffff;
                padding: 30px;
                border: 1px solid #e0e0e0;
                border-radius: 0 0 10px 10px;
            }}
            .credentials-box {{
                background: #f8f9fa;
                border-left: 4px solid #667eea;
                padding: 20px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .credential-item {{
                margin: 10px 0;
            }}
            .credential-label {{
                font-weight: bold;
                color: #666;
                display: inline-block;
                width: 120px;
            }}
            .credential-value {{
                color: #333;
                font-family: monospace;
                background: #fff;
                padding: 5px 10px;
                border-radius: 3px;
                display: inline-block;
            }}
            .button {{
                display: inline-block;
                background: #667eea;
                color: white;
                padding: 15px 30px;
                text-decoration: none;
                border-radius: 5px;
                margin: 20px 0;
                font-weight: bold;
            }}
            .warning {{
                background: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 15px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .footer {{
                text-align: center;
                color: #666;
                font-size: 12px;
                margin-top: 30px;
                padding-top: 20px;
                border-top: 1px solid #e0e0e0;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>🎉 Welcome to SiteTrust!</h1>
            <p>Your inventory management system is ready</p>
        </div>
        
        <div class="content">
            <p>Hello {admin_name},</p>
            
            <p>Great news! Your company <strong>{company_name}</strong> has been successfully set up on SiteTrust.</p>
            
            {f'<p>You have been enrolled in the <strong>{subscription_plan}</strong> plan.</p>' if subscription_plan else ''}
            
            <div class="credentials-box">
                <h3>🔑 Your Login Credentials</h3>
                <div class="credential-item">
                    <span class="credential-label">Email:</span>
                    <span class="credential-value">{admin_email}</span>
                </div>
                <div class="credential-item">
                    <span class="credential-label">Password:</span>
                    <span class="credential-value">{temporary_password}</span>
                </div>
            </div>
            
            <div class="warning">
                <strong>⚠️ Important Security Notice:</strong><br>
                This is a temporary password. For security reasons, you will be required to change it upon your first login.
            </div>
            
            <div style="text-align: center;">
                <a href="{login_url}" class="button">Login to Your Account</a>
            </div>
            
            <h3>🚀 Getting Started</h3>
            <ol>
                <li>Click the login button above or visit <a href="{login_url}">{login_url}</a></li>
                <li>Enter your email and temporary password</li>
                <li>Create a new secure password</li>
                <li>Start managing your inventory!</li>
            </ol>
            
            <h3>📚 What You Can Do</h3>
            <ul>
                <li>Manage inventory items and stock levels</li>
                <li>Create and manage multiple sites/warehouses</li>
                <li>Track stock movements between locations</li>
                <li>Add team members and manage permissions</li>
                <li>Generate reports and analytics</li>
            </ul>
            
            <p>If you have any questions or need assistance, please don't hesitate to reach out to our support team at <a href="mailto:{support_email}">{support_email}</a>.</p>
            
            <p>We're excited to have you on board!</p>
            
            <p>Best regards,<br>
            <strong>The SiteTrust Team</strong></p>
        </div>
        
        <div class="footer">
            <p>This email contains sensitive information. Please keep your credentials secure.</p>
            <p>&copy; 2025 SiteTrust. All rights reserved.</p>
        </div>
    </body>
    </html>
    """

    # Create plain text version
    plain_message = f"""
Welcome to SiteTrust!

Hello {admin_name},

Your company {company_name} has been successfully set up on SiteTrust.
{f'You have been enrolled in the {subscription_plan} plan.' if subscription_plan else ''}

YOUR LOGIN CREDENTIALS:
Email: {admin_email}
Password: {temporary_password}

IMPORTANT: This is a temporary password. You will be required to change it upon your first login.

GETTING STARTED:
1. Visit {login_url}
2. Enter your email and temporary password
3. Create a new secure password
4. Start managing your inventory!

WHAT YOU CAN DO:
- Manage inventory items and stock levels
- Create and manage multiple sites/warehouses
- Track stock movements between locations
- Add team members and manage permissions
- Generate reports and analytics

If you have any questions, contact us at {support_email}

Best regards,
The SiteTrust Team

---
This email contains sensitive information. Please keep your credentials secure.
© 2025 SiteTrust. All rights reserved.
    """

    try:
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[admin_email],
            html_message=html_message,
            fail_silently=False,
        )

        logger.info(f"✅ Successfully sent credentials email to {admin_email}")
        return True

    except Exception as e:
        logger.error(
            f"❌ Failed to send credentials email to {admin_email}: {str(e)}")
        return False


def send_user_invitation(
    user_email: str,
    user_name: str,
    company_name: str,
    temporary_password: str,
    invited_by: str
) -> bool:
    """
    Send email invitation to a newly created user

    Args:
        user_email: Email address of the new user
        user_name: Full name of the user
        company_name: Name of the company
        temporary_password: Temporary password generated
        invited_by: Name of the person who created the account

    Returns:
        bool: True if email sent successfully, False otherwise
    """

    subject = f'You\'ve been invited to {company_name} on SiteTrust'

    login_url = f'{settings.FRONTEND_URL}/login'
    support_email = settings.DEFAULT_FROM_EMAIL

    html_message = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 30px;
                border-radius: 10px 10px 0 0;
                text-align: center;
            }}
            .content {{
                background: #ffffff;
                padding: 30px;
                border: 1px solid #e0e0e0;
                border-radius: 0 0 10px 10px;
            }}
            .credentials-box {{
                background: #f8f9fa;
                border-left: 4px solid #667eea;
                padding: 20px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .credential-item {{
                margin: 10px 0;
            }}
            .credential-label {{
                font-weight: bold;
                color: #666;
                display: inline-block;
                width: 120px;
            }}
            .credential-value {{
                color: #333;
                font-family: monospace;
                background: #fff;
                padding: 5px 10px;
                border-radius: 3px;
                display: inline-block;
            }}
            .button {{
                display: inline-block;
                background: #667eea;
                color: white;
                padding: 15px 30px;
                text-decoration: none;
                border-radius: 5px;
                margin: 20px 0;
                font-weight: bold;
            }}
            .warning {{
                background: #fff3cd;
                border-left: 4px solid #ffc107;
                padding: 15px;
                margin: 20px 0;
                border-radius: 5px;
            }}
            .footer {{
                text-align: center;
                color: #666;
                font-size: 12px;
                margin-top: 30px;
                padding-top: 20px;
                border-top: 1px solid #e0e0e0;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>👋 You've Been Invited!</h1>
            <p>Join {company_name} on SiteTrust</p>
        </div>
        
        <div class="content">
            <p>Hello {user_name},</p>
            
            <p><strong>{invited_by}</strong> has invited you to join <strong>{company_name}</strong> on SiteTrust - an inventory management system.</p>
            
            <div class="credentials-box">
                <h3>🔑 Your Login Credentials</h3>
                <div class="credential-item">
                    <span class="credential-label">Email:</span>
                    <span class="credential-value">{user_email}</span>
                </div>
                <div class="credential-item">
                    <span class="credential-label">Password:</span>
                    <span class="credential-value">{temporary_password}</span>
                </div>
            </div>
            
            <div class="warning">
                <strong>⚠️ Important Security Notice:</strong><br>
                This is a temporary password. You will be required to change it upon your first login.
            </div>
            
            <div style="text-align: center;">
                <a href="{login_url}" class="button">Login Now</a>
            </div>
            
            <h3>🚀 Next Steps</h3>
            <ol>
                <li>Click the login button above</li>
                <li>Enter your credentials</li>
                <li>Set a new secure password</li>
                <li>Start collaborating with your team!</li>
            </ol>
            
            <p>If you have any questions, please reach out to our support team at <a href="mailto:{support_email}">{support_email}</a>.</p>
            
            <p>Looking forward to having you on the platform!</p>
            
            <p>Best regards,<br>
            <strong>The SiteTrust Team</strong></p>
        </div>
        
        <div class="footer">
            <p>This email contains sensitive information. Please keep your credentials secure.</p>
            <p>&copy; 2025 SiteTrust. All rights reserved.</p>
        </div>
    </body>
    </html>
    """

    plain_message = f"""
You've Been Invited to {company_name}!

Hello {user_name},

{invited_by} has invited you to join {company_name} on SiteTrust - an inventory management system.

YOUR LOGIN CREDENTIALS:
Email: {user_email}
Password: {temporary_password}

IMPORTANT: This is a temporary password. You will be required to change it upon your first login.

NEXT STEPS:
1. Visit {login_url}
2. Enter your credentials
3. Set a new secure password
4. Start collaborating with your team!

If you have any questions, contact us at {support_email}

Best regards,
The SiteTrust Team

---
This email contains sensitive information. Please keep your credentials secure.
© 2025 SiteTrust. All rights reserved.
    """

    try:
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user_email],
            html_message=html_message,
            fail_silently=False,
        )

        logger.info(f"✅ Successfully sent invitation email to {user_email}")
        return True

    except Exception as e:
        logger.error(
            f"❌ Failed to send invitation email to {user_email}: {str(e)}")
        return False
