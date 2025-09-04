"""
Email service for sending emails with consistent logging and error handling.
"""

import logging
from typing import Any

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


class EmailService:
    """Centralized service for sending emails with consistent patterns."""

    @staticmethod
    def send_template_email(
        to: list[str],
        subject: str,
        html_template: str,
        context: dict[str, Any],
        text_template: str | None = None,
        from_email: str | None = None,
    ) -> bool:
        """
        Send a template-based email with both HTML and text versions.

        Args:
            to: List of recipient email addresses
            subject: Email subject line
            html_template: Path to HTML template
            context: Template context variables
            text_template: Optional path to text template (auto-generated if None)
            from_email: Optional sender email (uses default if None)

        Returns:
            bool: True if email was sent successfully, False otherwise
        """
        if not to:
            logger.warning("No recipients provided for email: %s", subject)
            return False

        try:
            # Render HTML content
            html_body = render_to_string(html_template, context)

            # Use provided text template or generate from HTML
            if text_template:
                text_body = str(render_to_string(text_template, context))
            else:
                text_body = strip_tags(html_body)

            # Create email message
            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_body,
                from_email=from_email,
                to=to,
            )
            msg.attach_alternative(html_body, "text/html")

            # Send email
            sent_count = msg.send(fail_silently=False)

            # Log success
            recipients_str = ", ".join(to)
            logger.info(
                "Email sent successfully - Subject: '%s', Recipients: [%s], Count: %d",
                subject,
                recipients_str,
                sent_count,
            )

            return sent_count > 0

        except Exception as exc:
            recipients_str = ", ".join(to)
            logger.error(
                "Failed to send email - Subject: '%s', Recipients: [%s], Error: %s",
                subject,
                recipients_str,
                str(exc),
                exc_info=True,
            )
            return False

    @classmethod
    def send_verification_email(
        cls, email: str, user: Any, verification_url: str
    ) -> bool:
        """
        Send account verification email to a new user.

        Args:
            email: Recipient email address
            user: User instance
            verification_url: URL for account verification

        Returns:
            bool: True if email was sent successfully
        """
        logger.debug("Preparing verification email for %s", email)

        return cls.send_template_email(
            to=[email],
            subject="Verify your Talent Opportunity Hub account",
            html_template="web/emails/verification_email.html",
            context={"user": user, "verification_url": verification_url},
        )

    @classmethod
    def resend_verification_email(
        cls, email: str, user: Any, verification_url: str
    ) -> bool:
        """
        Resend account verification email.

        Args:
            email: Recipient email address
            user: User instance
            verification_url: URL for account verification

        Returns:
            bool: True if email was sent successfully
        """
        logger.debug("Resending verification email for %s", email)

        success = cls.send_template_email(
            to=[email],
            subject="Verify your Talent Opportunity Hub account",
            html_template="web/emails/verification_email.html",
            context={"user": user, "verification_url": verification_url},
        )

        if success:
            logger.info("Successfully resent verification email to %s", email)
        else:
            logger.warning("Failed to resend verification email to %s", email)

        return success
