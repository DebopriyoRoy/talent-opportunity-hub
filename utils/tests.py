"""
Tests for utils package functionality.
"""

from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase

from utils.email_service import EmailService

User = get_user_model()


class EmailServiceTestCase(TestCase):
    """Test cases for EmailService functionality."""

    def setUp(self):
        """Set up test data."""
        self.test_email = "test@example.com"
        self.test_user = User(
            username="testuser",
            email=self.test_email,
            first_name="Test",
            last_name="User",
        )
        self.verification_url = "https://example.com/verify/token123"

    @patch("utils.email_service.render_to_string")
    @patch("utils.email_service.EmailMultiAlternatives")
    def test_send_template_email_success(self, mock_email_class, mock_render):
        """Test successful template email sending."""
        # Setup mocks
        mock_render.side_effect = ["<html>Test</html>", "Test content"]
        mock_msg = Mock()
        mock_msg.send.return_value = 1
        mock_email_class.return_value = mock_msg

        # Test the method
        result = EmailService.send_template_email(
            to=[self.test_email],
            subject="Test Subject",
            html_template="test/email.html",
            context={"name": "Test"},
            text_template="test/email.txt",
        )

        # Verify results
        self.assertTrue(result)
        mock_email_class.assert_called_once_with(
            subject="Test Subject",
            body="Test content",
            from_email=None,
            to=[self.test_email],
        )
        mock_msg.attach_alternative.assert_called_once_with(
            "<html>Test</html>", "text/html"
        )
        mock_msg.send.assert_called_once_with(fail_silently=False)

    @patch("utils.email_service.render_to_string")
    @patch("utils.email_service.strip_tags")
    @patch("utils.email_service.EmailMultiAlternatives")
    def test_send_template_email_auto_text(
        self, mock_email_class, mock_strip_tags, mock_render
    ):
        """Test template email with auto-generated text version."""
        # Setup mocks
        mock_render.return_value = "<html>Test</html>"
        mock_strip_tags.return_value = "Test"
        mock_msg = Mock()
        mock_msg.send.return_value = 1
        mock_email_class.return_value = mock_msg

        # Test the method (no text_template provided)
        result = EmailService.send_template_email(
            to=[self.test_email],
            subject="Test Subject",
            html_template="test/email.html",
            context={"name": "Test"},
        )

        # Verify results
        self.assertTrue(result)
        mock_strip_tags.assert_called_once_with("<html>Test</html>")
        mock_email_class.assert_called_once_with(
            subject="Test Subject", body="Test", from_email=None, to=[self.test_email]
        )

    @patch("utils.email_service.logger")
    def test_send_template_email_no_recipients(self, mock_logger):
        """Test handling of empty recipient list."""
        result = EmailService.send_template_email(
            to=[], subject="Test Subject", html_template="test/email.html", context={}
        )

        self.assertFalse(result)
        mock_logger.warning.assert_called_once_with(
            "No recipients provided for email: %s", "Test Subject"
        )

    @patch("utils.email_service.render_to_string")
    @patch("utils.email_service.EmailMultiAlternatives")
    @patch("utils.email_service.logger")
    def test_send_template_email_failure(
        self, mock_logger, mock_email_class, mock_render
    ):
        """Test handling of email sending failure."""
        # Setup mocks to raise exception
        mock_render.return_value = "<html>Test</html>"
        mock_msg = Mock()
        mock_msg.send.side_effect = Exception("SMTP Error")
        mock_email_class.return_value = mock_msg

        # Test the method
        result = EmailService.send_template_email(
            to=[self.test_email],
            subject="Test Subject",
            html_template="test/email.html",
            context={},
        )

        # Verify results
        self.assertFalse(result)
        mock_logger.error.assert_called_once_with(
            "Failed to send email - Subject: '%s', Recipients: [%s], Error: %s",
            "Test Subject",
            self.test_email,
            "SMTP Error",
            exc_info=True,
        )

    @patch.object(EmailService, "send_template_email")
    def test_send_verification_email_success(self, mock_send_template):
        """Test successful verification email sending."""
        mock_send_template.return_value = True

        result = EmailService.send_verification_email(
            email=self.test_email,
            user=self.test_user,
            verification_url=self.verification_url,
        )

        self.assertTrue(result)
        mock_send_template.assert_called_once_with(
            to=[self.test_email],
            subject="Verify your Talent Opportunity Hub account",
            html_template="web/emails/verification_email.html",
            context={"user": self.test_user, "verification_url": self.verification_url},
        )

    @patch.object(EmailService, "send_template_email")
    def test_send_verification_email_failure(self, mock_send_template):
        """Test verification email sending failure."""
        mock_send_template.return_value = False

        result = EmailService.send_verification_email(
            email=self.test_email,
            user=self.test_user,
            verification_url=self.verification_url,
        )

        self.assertFalse(result)

    @patch.object(EmailService, "send_template_email")
    @patch("utils.email_service.logger")
    def test_resend_verification_email_success(self, mock_logger, mock_send_template):
        """Test successful verification email resending."""
        mock_send_template.return_value = True

        result = EmailService.resend_verification_email(
            email=self.test_email,
            user=self.test_user,
            verification_url=self.verification_url,
        )

        self.assertTrue(result)
        mock_logger.info.assert_called_once_with(
            "Successfully resent verification email to %s", self.test_email
        )

    @patch.object(EmailService, "send_template_email")
    @patch("utils.email_service.logger")
    def test_resend_verification_email_failure(self, mock_logger, mock_send_template):
        """Test verification email resending failure."""
        mock_send_template.return_value = False

        result = EmailService.resend_verification_email(
            email=self.test_email,
            user=self.test_user,
            verification_url=self.verification_url,
        )

        self.assertFalse(result)
        mock_logger.warning.assert_called_once_with(
            "Failed to resend verification email to %s", self.test_email
        )

    @patch("utils.email_service.render_to_string")
    @patch("utils.email_service.EmailMultiAlternatives")
    def test_multiple_recipients(self, mock_email_class, mock_render):
        """Test sending email to multiple recipients."""
        recipients = ["test1@example.com", "test2@example.com"]
        mock_render.return_value = "<html>Test</html>"
        mock_msg = Mock()
        mock_msg.send.return_value = 2
        mock_email_class.return_value = mock_msg

        result = EmailService.send_template_email(
            to=recipients,
            subject="Test Subject",
            html_template="test/email.html",
            context={},
        )

        self.assertTrue(result)
        mock_email_class.assert_called_once_with(
            subject="Test Subject",
            body="Test",  # strip_tags result
            from_email=None,
            to=recipients,
        )

    @patch("utils.email_service.render_to_string")
    @patch("utils.email_service.EmailMultiAlternatives")
    def test_custom_from_email(self, mock_email_class, mock_render):
        """Test sending email with custom from address."""
        custom_from = "custom@example.com"
        mock_render.return_value = "<html>Test</html>"
        mock_msg = Mock()
        mock_msg.send.return_value = 1
        mock_email_class.return_value = mock_msg

        result = EmailService.send_template_email(
            to=[self.test_email],
            subject="Test Subject",
            html_template="test/email.html",
            context={},
            from_email=custom_from,
        )

        self.assertTrue(result)
        mock_email_class.assert_called_once_with(
            subject="Test Subject",
            body="Test",
            from_email=custom_from,
            to=[self.test_email],
        )
