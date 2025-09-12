# Security Review and Implementation Guide
## Talent Opportunity Hub

*Date: 2025-09-05*  
*Review Type: Comprehensive Security Audit*

---

## Executive Summary

This document provides a comprehensive security review of the Talent Opportunity Hub Django application, identifying security issues, explaining their importance, and providing detailed implementation guidance. Issues are categorized by severity: Critical (🔴), Important (🟡), and Recommended (🟢).

---

## 🔴 Critical Security Issues

### 1. Missing HTTP Method Restrictions

#### Current State
Views that handle form submissions accept both GET and POST requests without explicit restrictions. For example:
- `register_student()` - processes registration on both GET and POST
- `resend_verification()` - handles email resend on both GET and POST

#### Why This Is Important
- **CSRF Bypass Risk**: Without method restrictions, attackers could potentially bypass CSRF protection
- **Unintended Side Effects**: GET requests should be idempotent (no side effects), but currently can trigger state changes
- **RESTful Violations**: Breaks HTTP semantic conventions where GET = read, POST = write
- **Cache Poisoning**: GET requests with side effects can be cached, causing unexpected behavior

#### Correct Implementation

```python
from django.views.decorators.http import require_POST, require_http_methods, require_GET

# For views that only display data
@require_GET
def home(request: HttpRequest) -> HttpResponse:
    return render(request, "web/home.html")

# For views that only handle form submissions
@require_POST
@login_required
def process_form(request: HttpRequest) -> HttpResponse:
    # Process POST data only
    form = MyForm(request.POST)
    if form.is_valid():
        # Process form
        pass
    return redirect('success')

# For views that handle both GET (display) and POST (submit)
@require_http_methods(["GET", "POST"])
def register_student(request: HttpRequest) -> HttpResponse:
    if request.method == "POST":
        form = RegisterStudentForm(request.POST)
        if form.is_valid():
            # Process registration
            pass
    else:
        form = RegisterStudentForm()
    return render(request, "auth/register_student.html", {"form": form})
```

#### Implementation Checklist
- [ ] Add `@require_http_methods(["GET", "POST"])` to: `register_student`, `resend_verification`
- [ ] Add `@require_GET` to: `home`, `terms`, `privacy`, `check_email`, `verify_email`, `verify_email_signed`
- [ ] Add `@require_POST` to any AJAX endpoints when created
- [ ] Review all views to ensure appropriate method restrictions

---

### 2. Missing Rate Limiting for Authentication

#### Current State
No rate limiting exists on:
- Login attempts (unlimited password guessing)
- Registration attempts (potential spam/DoS)
- Password reset requests (email bombing)
- Email verification resends (only basic 5-minute cooldown)

#### Why This Is Important
- **Brute Force Attacks**: Attackers can attempt unlimited passwords
- **Account Enumeration**: Rapid testing can reveal valid usernames/emails
- **Resource Exhaustion**: Spam registrations can overwhelm database and email services
- **Email Bombing**: Attackers can flood victims with reset/verification emails
- **Compliance**: Many security frameworks require rate limiting (OWASP, PCI-DSS)

#### Correct Implementation

**Recommended: Django-Axes (Comprehensive Security Solution)**

Django-axes provides a robust, production-ready solution for authentication security with features like:
- Automatic account locking after failed attempts
- IP-based and username-based tracking
- Admin interface for managing locked accounts
- Detailed logging and signals for custom handling
- CAPTCHA integration support
- Customizable lockout responses

```python
# Install: uv add django-axes

# settings.py
INSTALLED_APPS = [
    ...
    'axes',
]

MIDDLEWARE = [
    ...
    'axes.middleware.AxesMiddleware',  # Must be after AuthenticationMiddleware
]

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesBackend',  # This should be the first backend
    'django.contrib.auth.backends.ModelBackend',
    'core.auth_backends.EmailOrUsernameBackend',  # Your custom backend
]

# Django-Axes Configuration
AXES_FAILURE_LIMIT = 5  # Lock after 5 failed attempts
AXES_COOLOFF_TIME = timedelta(hours=1)  # Lockout duration
AXES_LOCK_OUT_BY_COMBINATION_USER_AND_IP = True  # Most secure
AXES_RESET_ON_SUCCESS = True  # Reset attempt counter on successful login
AXES_ENABLE_ACCESS_FAILURE_LOG = True  # Log all failures to database
AXES_LOCKOUT_TEMPLATE = 'auth/account_locked.html'  # Custom lockout page
AXES_LOCKOUT_CALLABLE = 'utils.security.handle_user_lockout'  # Custom handler

# Advanced Configuration Options
AXES_FAILURE_LIMIT_PER_USERNAME = 3  # Per-username limit (more strict)
AXES_FAILURE_LIMIT_PER_IP = 10  # Per-IP limit (less strict)
AXES_COOLOFF_TIME_PER_USERNAME = timedelta(hours=2)  # Username cooloff
AXES_COOLOFF_TIME_PER_IP = timedelta(minutes=30)  # IP cooloff

# Whitelist trusted IPs (e.g., office network)
AXES_IP_WHITELIST = ['192.168.1.0/24']  # Don't lock these IPs

# Use behind proxy/load balancer
AXES_PROXY_COUNT = 1  # Number of proxies
AXES_META_PRECEDENCE_ORDER = [
    'HTTP_X_FORWARDED_FOR',
    'X_FORWARDED_FOR',
    'REMOTE_ADDR',
]

# Enable CAPTCHA after N failures (requires django-captcha)
AXES_CAPTCHA_AFTER_FAILURES = 3

# Integration with cache (faster than database)
AXES_CACHE = 'axes'  # Use specific cache
CACHES = {
    'axes': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': 'redis://127.0.0.1:6379/2',
    }
}

# Security notifications
AXES_LOCK_OUT_EMAIL = True  # Email user when locked
AXES_EMAIL_SUBJECT = 'Account Security Alert - Talent Opportunity Hub'
```

```python
# utils/security.py - Custom lockout handler
import logging
from django.core.mail import send_mail
from django.template.loader import render_to_string
from axes.signals import user_locked_out

logger = logging.getLogger('security')

def handle_user_lockout(request, credentials, *args, **kwargs):
    """Custom handler for account lockouts"""
    
    # Log the lockout
    logger.warning(
        f"Account locked: {credentials.get('username', 'unknown')} "
        f"from IP: {request.META.get('REMOTE_ADDR')}"
    )
    
    # Send security alert to user (if email available)
    username = credentials.get('username', '')
    if username:
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.filter(
                username__iexact=username
            ).first() or User.objects.filter(
                email__iexact=username
            ).first()
            
            if user and user.email:
                context = {
                    'user': user,
                    'ip_address': request.META.get('REMOTE_ADDR'),
                    'timestamp': timezone.now(),
                    'unlock_time': timezone.now() + timedelta(hours=1),
                }
                
                message = render_to_string(
                    'emails/security_lockout.html',
                    context
                )
                
                send_mail(
                    'Security Alert: Account Locked',
                    message,
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=True,
                )
        except Exception as e:
            logger.error(f"Failed to send lockout email: {e}")
    
    # Return custom response
    from django.shortcuts import render
    return render(request, 'auth/account_locked.html', {
        'cooloff_time': settings.AXES_COOLOFF_TIME,
        'support_email': settings.SUPPORT_EMAIL,
    })

# Connect to signals for monitoring
from axes.signals import user_locked_out
from django.dispatch import receiver

@receiver(user_locked_out)
def log_user_lockout(sender, request, username, ip_address, **kwargs):
    """Log lockout events for security monitoring"""
    log_security_event(
        SecurityEvent.ACCOUNT_LOCKED,
        request=request,
        level='WARNING',
        username=username,
        ip_address=ip_address,
    )
```

```html
<!-- templates/auth/account_locked.html -->
{% extends "web/base.html" %}
{% load static %}

{% block title %}Account Temporarily Locked{% endblock %}

{% block content %}
<div class="container mt-5">
    <div class="row justify-content-center">
        <div class="col-md-6">
            <div class="card border-danger">
                <div class="card-header bg-danger text-white">
                    <h4 class="mb-0">
                        <i class="bi bi-shield-lock"></i>
                        Account Temporarily Locked
                    </h4>
                </div>
                <div class="card-body">
                    <div class="alert alert-warning">
                        <i class="bi bi-exclamation-triangle"></i>
                        <strong>Too many failed login attempts</strong>
                    </div>
                    
                    <p>Your account has been temporarily locked for security reasons due to multiple failed login attempts.</p>
                    
                    <p><strong>What you can do:</strong></p>
                    <ul>
                        <li>Wait {{ cooloff_time }} before trying again</li>
                        <li>Reset your password if you've forgotten it</li>
                        <li>Contact support if you believe this is an error</li>
                    </ul>
                    
                    <div class="mt-4">
                        <a href="{% url 'password_reset' %}" class="btn btn-primary">
                            Reset Password
                        </a>
                        <a href="mailto:{{ support_email }}" class="btn btn-outline-secondary">
                            Contact Support
                        </a>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
{% endblock %}
```

**Additional Rate Limiting for Other Views**

For non-authentication views that still need rate limiting (registration, API endpoints), use django-ratelimit in combination:

```python
# Install: uv add django-ratelimit

from django_ratelimit.decorators import ratelimit

# Rate limit registration (prevent spam)
@ratelimit(key='ip', rate='3/h', method='POST')
@require_http_methods(["GET", "POST"])
def register_student(request: HttpRequest) -> HttpResponse:
    was_limited = getattr(request, 'limited', False)
    if was_limited:
        messages.error(request, "Too many registration attempts. Please try again later.")
        return redirect('web:register_student')
    # ... rest of registration logic

# Rate limit password reset (prevent email bombing)
@ratelimit(key='ip', rate='3/h', method='POST')
@ratelimit(key='post:email', rate='2/h', method='POST')
class CustomPasswordResetView(PasswordResetView):
    def dispatch(self, request, *args, **kwargs):
        if getattr(request, 'limited', False):
            messages.error(request, "Too many password reset requests. Please try again later.")
            return redirect('password_reset')
        return super().dispatch(request, *args, **kwargs)

# Rate limit email verification resend
@ratelimit(key='ip', rate='5/h', method='POST')
@ratelimit(key='post:email', rate='3/d', method='POST')
def resend_verification(request: HttpRequest) -> HttpResponse:
    if getattr(request, 'limited', False):
        messages.error(request, "Too many verification requests. Please try again later.")
        return redirect('login')
    # ... rest of resend logic
```

#### Implementation Checklist
- [ ] Install django-axes: `uv add django-axes`
- [ ] Configure django-axes in settings.py with middleware and backends
- [ ] Set appropriate failure limits (5 attempts recommended)
- [ ] Configure cooloff periods (1 hour for username, 30 min for IP)
- [ ] Create custom lockout template (auth/account_locked.html)
- [ ] Implement custom lockout handler for email notifications
- [ ] Set up IP whitelist for trusted networks if needed
- [ ] Configure proxy settings if behind load balancer
- [ ] Install django-ratelimit for non-auth rate limiting: `uv add django-ratelimit`
- [ ] Add rate limiting to registration (3/hour per IP)
- [ ] Add rate limiting to password reset (3/hour per IP, 2/hour per email)
- [ ] Configure email verification resend limits (5/hour per IP, 3/day per email)
- [ ] Set up Redis cache for better performance (optional)
- [ ] Test lockout functionality and email notifications
- [ ] Configure admin interface to manage locked accounts
- [ ] Consider implementing CAPTCHA integration (django-recaptcha2)

---

### 3. Insufficient View Protection

#### Current State
Several views that potentially modify data or access sensitive information lack proper protection:
- Email verification views are public (appropriate but needs review)
- Check email view has no protection (displays user email)
- No explicit permission checks beyond basic authentication

#### Why This Is Important
- **Data Exposure**: Unprotected views can leak sensitive information
- **Unauthorized Modifications**: Users might access/modify data they shouldn't
- **Privilege Escalation**: Missing permission checks enable unauthorized access
- **Compliance**: PIPEDA and privacy laws require proper access controls

#### Correct Implementation

```python
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from functools import wraps

# Custom decorator for role-based access
def require_role(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            
            user_role = getattr(request.user, 'role', None)
            if user_role not in allowed_roles:
                raise PermissionDenied("You don't have permission to access this page.")
            
            return view_func(request, *args, **kwargs)
        return wrapped_view
    return decorator

# Custom decorator for verified users only
def require_verified_email(view_func):
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        
        if not request.user.is_active:
            messages.error(request, "Please verify your email address first.")
            return redirect('web:resend_verification')
        
        return view_func(request, *args, **kwargs)
    return wrapped_view

# Apply to views
@login_required
@require_verified_email
@require_role('student')
@never_cache
def student_dashboard(request: HttpRequest) -> HttpResponse:
    # Only verified students can access
    ...

@login_required
@require_verified_email
@require_role('employer')
@never_cache
def employer_dashboard(request: HttpRequest) -> HttpResponse:
    # Only verified employers can access
    # Additional check for employer approval status
    if not request.user.employer_profile.is_approved:
        return render(request, 'web/employer_pending_approval.html')
    ...

# Protect sensitive data display
@login_required
def check_email(request: HttpRequest) -> HttpResponse:
    email = request.GET.get("email")
    # Verify the email belongs to the current user
    if email and email.lower() != request.user.email.lower():
        raise PermissionDenied("You can only view your own email confirmation.")
    return render(request, "auth/check_email.html", {"email": email})
```

#### Implementation Checklist
- [ ] Create custom decorators for role-based access control
- [ ] Add `@require_verified_email` to features requiring verified accounts
- [ ] Implement `@require_role()` decorator for role-specific views
- [ ] Add ownership checks for user-specific data access
- [ ] Review all views for appropriate protection levels
- [ ] Add permission checks for data modification operations
- [ ] Log unauthorized access attempts

---

## 🟡 Important Security Enhancements

### 4. AJAX/HTMX CSRF Protection

#### Current State
- HTMX is included in templates but no CSRF configuration for AJAX
- Future AJAX implementations would lack CSRF protection
- No JavaScript CSRF token handling setup

#### Why This Is Important
- **CSRF Attacks**: AJAX requests without tokens are vulnerable to CSRF
- **Modern UI Requirements**: HTMX/AJAX increasingly used for dynamic interfaces
- **API Security**: Future API endpoints need CSRF protection
- **Framework Consistency**: Django expects CSRF tokens on all state-changing requests

#### Correct Implementation

**For HTMX (already in use):**

```html
<!-- In base template, configure HTMX to send CSRF token -->
<meta name="csrf-token" content="{{ csrf_token }}">
<script>
  document.body.addEventListener('htmx:configRequest', (event) => {
    event.detail.headers['X-CSRFToken'] = document.querySelector('[name=csrf-token]').content;
  });
</script>

<!-- HTMX requests will now include CSRF token automatically -->
<button hx-post="{% url 'web:update_profile' %}"
        hx-target="#profile"
        hx-swap="outerHTML">
  Update Profile
</button>
```

**For Standard AJAX/Fetch:**

```javascript
// utils/csrf.js - CSRF token utility
function getCSRFToken() {
    const token = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
    if (token) return token;
    
    // Fallback to cookie
    const cookieValue = document.cookie
        .split('; ')
        .find(row => row.startsWith('csrftoken='))
        ?.split('=')[1];
    return cookieValue || '';
}

// Configure fetch globally
const originalFetch = window.fetch;
window.fetch = function(...args) {
    let [resource, config] = args;
    
    // Add CSRF token to all non-GET requests
    if (config && config.method && config.method !== 'GET') {
        config.headers = {
            ...config.headers,
            'X-CSRFToken': getCSRFToken(),
        };
    }
    
    return originalFetch(resource, config);
};

// Example usage
fetch('/api/update-profile/', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
})
.then(response => response.json())
.then(data => console.log(data));
```

**For jQuery (if used):**

```javascript
// Configure jQuery AJAX globally
$.ajaxSetup({
    beforeSend: function(xhr, settings) {
        if (!(/^(GET|HEAD|OPTIONS|TRACE)$/.test(settings.type)) && !this.crossDomain) {
            xhr.setRequestHeader("X-CSRFToken", getCSRFToken());
        }
    }
});
```

#### Implementation Checklist
- [ ] Add CSRF meta tag to base template
- [ ] Configure HTMX to include CSRF token in requests
- [ ] Create JavaScript CSRF utility functions
- [ ] Test AJAX requests with CSRF validation
- [ ] Document CSRF handling for future developers
- [ ] Add CSRF error handling with user-friendly messages

---

### 5. Content Security Policy (CSP)

#### Current State
- No CSP headers configured
- Inline scripts and styles allowed
- No protection against XSS via injected scripts
- External resource loading unrestricted

#### Why This Is Important
- **XSS Prevention**: CSP is the most effective defense against XSS attacks
- **Data Exfiltration**: Prevents unauthorized data transmission to external sites
- **Malicious Scripts**: Blocks execution of injected malicious code
- **Compliance**: Required by many security standards and frameworks
- **Defense in Depth**: Additional layer beyond input sanitization

#### Correct Implementation

```python
# Install: uv add django-csp

# settings.py
INSTALLED_APPS = [
    ...
    'csp',
]

MIDDLEWARE = [
    ...
    'csp.middleware.CSPMiddleware',  # Add after SecurityMiddleware
]

# Development CSP (more permissive for debugging)
if DEBUG:
    CSP_DEFAULT_SRC = ["'self'"]
    CSP_SCRIPT_SRC = ["'self'", "'unsafe-inline'", "'unsafe-eval'", 
                      "https://cdn.jsdelivr.net", "https://unpkg.com"]
    CSP_STYLE_SRC = ["'self'", "'unsafe-inline'", 
                     "https://cdn.jsdelivr.net", "https://fonts.googleapis.com"]
    CSP_FONT_SRC = ["'self'", "https://fonts.gstatic.com", "https://cdn.jsdelivr.net"]
    CSP_IMG_SRC = ["'self'", "data:", "https:"]
    CSP_CONNECT_SRC = ["'self'"]
    CSP_FRAME_ANCESTORS = ["'none'"]
    CSP_REPORT_URI = "/csp-report/"
    CSP_REPORT_ONLY = True  # Only report, don't block in dev

# Production CSP (strict)
else:
    # Use nonce-based approach for inline scripts
    CSP_INCLUDE_NONCE_IN = ['script-src', 'style-src']
    CSP_DEFAULT_SRC = ["'none'"]
    CSP_SCRIPT_SRC = ["'self'", "https://cdn.jsdelivr.net/npm/"]
    CSP_STYLE_SRC = ["'self'", "https://cdn.jsdelivr.net/npm/"]
    CSP_FONT_SRC = ["'self'", "https://cdn.jsdelivr.net/npm/"]
    CSP_IMG_SRC = ["'self'", "data:", "https:"]
    CSP_CONNECT_SRC = ["'self'"]
    CSP_FRAME_ANCESTORS = ["'none'"]
    CSP_BASE_URI = ["'self'"]
    CSP_FORM_ACTION = ["'self'"]
    CSP_REPORT_URI = "/csp-report/"

# Template usage with nonce
```

```html
<!-- base.html -->
{% load csp %}
<!DOCTYPE html>
<html>
<head>
    <!-- External resources (allowed by CSP) -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
    
    <!-- Inline styles with nonce -->
    <style nonce="{{ request.csp_nonce }}">
        .custom-style { color: blue; }
    </style>
</head>
<body>
    <!-- External scripts (allowed by CSP) -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
    
    <!-- Inline scripts with nonce -->
    <script nonce="{{ request.csp_nonce }}">
        console.log('This inline script is allowed with nonce');
    </script>
</body>
</html>
```

```python
# views.py - CSP report endpoint
import json
import logging

csp_logger = logging.getLogger('csp.reports')

@require_POST
@csrf_exempt  # CSP reports don't include CSRF tokens
def csp_report(request):
    """Handle CSP violation reports"""
    try:
        report = json.loads(request.body)
        csp_logger.warning(f"CSP Violation: {report}")
        
        # In production, you might want to:
        # - Send to monitoring service (Sentry, etc.)
        # - Store in database for analysis
        # - Alert on repeated violations
        
    except json.JSONDecodeError:
        csp_logger.error("Invalid CSP report received")
    
    return HttpResponse(status=204)  # No content response

# urls.py
urlpatterns = [
    ...
    path('csp-report/', csp_report, name='csp_report'),
]
```

#### Implementation Checklist
- [ ] Install django-csp package
- [ ] Configure CSP middleware
- [ ] Set up development CSP (report-only mode)
- [ ] Configure production CSP (enforce mode)
- [ ] Replace inline scripts/styles with external files or nonces
- [ ] Set up CSP violation reporting endpoint
- [ ] Monitor CSP reports and adjust policy as needed
- [ ] Test thoroughly to ensure no legitimate resources are blocked

---

### 6. Security Headers Enhancement

#### Current State
- Basic security headers from Django's SecurityMiddleware
- Missing advanced headers like Permissions-Policy
- HSTS not enforced in production
- No Referrer-Policy configured

#### Why This Is Important
- **Browser Security**: Modern browsers use headers to enforce security policies
- **Privacy Protection**: Controls data leakage via referrer and permissions
- **MITM Prevention**: HSTS prevents protocol downgrade attacks
- **Feature Control**: Permissions-Policy restricts browser feature access
- **Industry Standards**: Expected by security auditors and penetration testers

#### Correct Implementation

```python
# settings-prod.py

# HSTS (HTTP Strict Transport Security)
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True  # Allow inclusion in browser HSTS preload list

# Additional Security Headers via django-security-headers
# Install: uv add django-security-headers

MIDDLEWARE = [
    ...
    'security_headers.middleware.SecurityHeadersMiddleware',
]

# Configure security headers
SECURITY_HEADERS = {
    'REFERRER_POLICY': 'strict-origin-when-cross-origin',
    'PERMISSIONS_POLICY': {
        'geolocation': [],  # Disable geolocation
        'camera': [],       # Disable camera
        'microphone': [],   # Disable microphone
        'payment': [],      # Disable payment APIs
        'usb': [],         # Disable USB access
    },
    'CROSS_ORIGIN_OPENER_POLICY': 'same-origin',
    'CROSS_ORIGIN_EMBEDDER_POLICY': 'require-corp',
    'CROSS_ORIGIN_RESOURCE_POLICY': 'same-origin',
}

# Alternative: Manual implementation without package
class SecurityHeadersMiddleware:
    """Add security headers to all responses"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Referrer Policy
        response['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        
        # Permissions Policy (Feature Policy replacement)
        response['Permissions-Policy'] = (
            'geolocation=(), camera=(), microphone=(), '
            'payment=(), usb=(), magnetometer=(), '
            'accelerometer=(), gyroscope=()'
        )
        
        # Cross-Origin Policies
        response['Cross-Origin-Opener-Policy'] = 'same-origin'
        response['Cross-Origin-Embedder-Policy'] = 'require-corp'
        response['Cross-Origin-Resource-Policy'] = 'same-origin'
        
        # Remove server header (information disclosure)
        response.pop('Server', None)
        
        # Add X-Content-Type-Options (if not already set)
        if 'X-Content-Type-Options' not in response:
            response['X-Content-Type-Options'] = 'nosniff'
        
        # Add X-Frame-Options (if not already set)
        if 'X-Frame-Options' not in response:
            response['X-Frame-Options'] = 'DENY'
        
        return response
```

```python
# Nginx configuration (if using Nginx)
# /etc/nginx/sites-available/talent-hub

server {
    ...
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-Frame-Options "DENY" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin" always;
    add_header Permissions-Policy "geolocation=(), camera=(), microphone=()" always;
    
    # Remove version headers
    server_tokens off;
    more_clear_headers 'Server';
    more_clear_headers 'X-Powered-By';
}
```

#### Implementation Checklist
- [ ] Enable HSTS with appropriate max-age (start with 300, increase gradually)
- [ ] Configure Referrer-Policy for privacy
- [ ] Set up Permissions-Policy to disable unused features
- [ ] Add Cross-Origin policies for isolation
- [ ] Remove server identification headers
- [ ] Test headers with securityheaders.com
- [ ] Document header purposes for team
- [ ] Monitor for header-related issues

---

## 🟢 Recommended Enhancements

### 7. Security Logging and Monitoring

#### Current State
- Basic Django logging configured
- No specific security event logging
- No alerting for suspicious activities
- Limited audit trail for sensitive operations

#### Why This Is Important
- **Incident Detection**: Identify attacks in progress
- **Forensics**: Investigate security incidents after they occur
- **Compliance**: Many regulations require security logging
- **Pattern Recognition**: Detect attack patterns and trends
- **Early Warning**: Alert on suspicious activities before damage occurs

#### Correct Implementation

```python
# settings.py - Enhanced logging configuration

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'security': {
            'format': 'SECURITY: {levelname} {asctime} {message} | IP: {ip} | User: {user}',
            'style': '{',
        },
    },
    'filters': {
        'require_debug_false': {
            '()': 'django.utils.log.RequireDebugFalse',
        },
    },
    'handlers': {
        'security_file': {
            'level': 'INFO',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/var/log/talent-hub/security.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 10,
            'formatter': 'security',
        },
        'mail_admins': {
            'level': 'ERROR',
            'filters': ['require_debug_false'],
            'class': 'django.utils.log.AdminEmailHandler',
            'include_html': True,
        },
        'sentry': {
            'level': 'WARNING',
            'class': 'sentry_sdk.integrations.logging.SentryHandler',
        },
    },
    'loggers': {
        'security': {
            'handlers': ['security_file', 'mail_admins', 'sentry'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['security_file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# security_logger.py - Security logging utilities
import logging
from functools import wraps
from typing import Optional

security_logger = logging.getLogger('security')

class SecurityEvent:
    # Authentication events
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    LOGOUT = "logout"
    PASSWORD_RESET_REQUEST = "password_reset_request"
    PASSWORD_CHANGED = "password_changed"
    
    # Authorization events
    PERMISSION_DENIED = "permission_denied"
    ROLE_CHANGED = "role_changed"
    
    # Account events
    ACCOUNT_CREATED = "account_created"
    ACCOUNT_VERIFIED = "account_verified"
    ACCOUNT_LOCKED = "account_locked"
    ACCOUNT_UNLOCKED = "account_unlocked"
    
    # Suspicious activity
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"
    SUSPICIOUS_REQUEST = "suspicious_request"
    CSRF_FAILURE = "csrf_failure"
    
    # Data access
    SENSITIVE_DATA_ACCESS = "sensitive_data_access"
    BULK_DATA_EXPORT = "bulk_data_export"

def log_security_event(
    event: str,
    request: Optional[HttpRequest] = None,
    user: Optional[User] = None,
    level: str = 'INFO',
    **extra_data
):
    """Log a security event with context"""
    
    context = {
        'event': event,
        'timestamp': timezone.now().isoformat(),
    }
    
    if request:
        context.update({
            'ip': get_client_ip(request),
            'user_agent': request.META.get('HTTP_USER_AGENT', 'Unknown'),
            'method': request.method,
            'path': request.path,
            'user': str(request.user) if request.user.is_authenticated else 'Anonymous',
        })
    
    if user:
        context['user'] = str(user)
        context['user_id'] = user.id
        context['user_role'] = getattr(user, 'role', 'unknown')
    
    context.update(extra_data)
    
    message = f"{event}: {context}"
    getattr(security_logger, level.lower())(message, extra={'context': context})
    
    # Alert on critical events
    if event in [SecurityEvent.ACCOUNT_LOCKED, SecurityEvent.SUSPICIOUS_REQUEST]:
        send_security_alert(event, context)

def get_client_ip(request: HttpRequest) -> str:
    """Get client IP address from request"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def audit_sensitive_access(view_func):
    """Decorator to audit access to sensitive views"""
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        log_security_event(
            SecurityEvent.SENSITIVE_DATA_ACCESS,
            request=request,
            view=view_func.__name__,
        )
        return view_func(request, *args, **kwargs)
    return wrapped_view

# Usage in views.py
from .security_logger import log_security_event, SecurityEvent, audit_sensitive_access

class RegisterLoginView(LoginView):
    def form_valid(self, form):
        # Log successful login
        log_security_event(
            SecurityEvent.LOGIN_SUCCESS,
            request=self.request,
            user=form.get_user(),
        )
        return super().form_valid(form)
    
    def form_invalid(self, form):
        # Log failed login
        username = form.data.get('username', 'unknown')
        log_security_event(
            SecurityEvent.LOGIN_FAILED,
            request=self.request,
            level='WARNING',
            username=username,
        )
        return super().form_invalid(form)

@audit_sensitive_access
@login_required
def export_user_data(request):
    """Export user data - audited for compliance"""
    log_security_event(
        SecurityEvent.BULK_DATA_EXPORT,
        request=request,
        level='WARNING',
        export_type='user_data',
    )
    # Export logic here
```

#### Implementation Checklist
- [ ] Set up security-specific log files
- [ ] Configure log rotation to prevent disk space issues
- [ ] Implement security event constants
- [ ] Add logging to authentication events
- [ ] Add logging to authorization failures
- [ ] Log rate limiting violations
- [ ] Set up alerts for critical security events
- [ ] Integrate with monitoring service (Sentry, DataDog, etc.)
- [ ] Create security dashboard for monitoring
- [ ] Implement log retention policy
- [ ] Test log aggregation and analysis

---

### 8. API Authentication and Authorization

#### Current State
- API app exists but no views implemented yet
- No API authentication strategy defined
- No API rate limiting configured
- No API documentation

#### Why This Is Important
- **Future-Proofing**: API will be needed for mobile apps, integrations
- **Security by Design**: Easier to build in security from the start
- **Standardization**: Consistent authentication across all endpoints
- **Partner Integration**: Secure way to allow third-party access
- **Audit Trail**: API access needs proper logging

#### Correct Implementation

```python
# Install: uv add djangorestframework djangorestframework-simplejwt django-cors-headers

# settings.py
INSTALLED_APPS = [
    ...
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'api',
]

MIDDLEWARE = [
    ...
    'corsheaders.middleware.CorsMiddleware',  # Before CommonMiddleware
    ...
]

# REST Framework configuration
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',  # For web UI
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',
        'user': '1000/hour',
        'login': '5/hour',
    },
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}

# JWT Configuration
from datetime import timedelta

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
}

# CORS Configuration (production)
CORS_ALLOWED_ORIGINS = [
    "https://app.talenthub.mun.ca",
    "https://www.talenthub.mun.ca",
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

# api/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import authenticate

class LoginRateThrottle(AnonRateThrottle):
    rate = '5/hour'

class CustomTokenObtainPairView(TokenObtainPairView):
    throttle_classes = [LoginRateThrottle]
    
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        if response.status_code == 200:
            # Log successful API login
            user = authenticate(
                username=request.data.get('username'),
                password=request.data.get('password')
            )
            log_security_event(
                SecurityEvent.LOGIN_SUCCESS,
                request=request,
                user=user,
                method='api_jwt',
            )
        else:
            # Log failed API login
            log_security_event(
                SecurityEvent.LOGIN_FAILED,
                request=request,
                level='WARNING',
                username=request.data.get('username', 'unknown'),
                method='api_jwt',
            )
        
        return response

# api/permissions.py
from rest_framework import permissions

class IsOwnerOrReadOnly(permissions.BasePermission):
    """Object-level permission to only allow owners to edit"""
    
    def has_object_permission(self, request, view, obj):
        # Read permissions for any request
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions only for owner
        return obj.user == request.user

class IsStudentUser(permissions.BasePermission):
    """Allow access only to student users"""
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and
            hasattr(request.user, 'role') and
            request.user.role == 'student'
        )

class IsEmployerUser(permissions.BasePermission):
    """Allow access only to approved employer users"""
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        if not hasattr(request.user, 'role') or request.user.role != 'employer':
            return False
        
        # Check employer approval status
        try:
            return request.user.employer_profile.is_approved
        except:
            return False

# api/serializers.py
from rest_framework import serializers
from core.models import User

class UserSerializer(serializers.ModelSerializer):
    """Serializer with field-level permissions"""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role']
        read_only_fields = ['id', 'username', 'role']
    
    def to_representation(self, instance):
        """Customize output based on permissions"""
        data = super().to_representation(instance)
        request = self.context.get('request')
        
        # Hide email unless it's the user's own profile or staff
        if request and request.user != instance and not request.user.is_staff:
            data.pop('email', None)
        
        return data
```

#### Implementation Checklist
- [ ] Install DRF and JWT packages
- [ ] Configure REST framework settings
- [ ] Set up JWT authentication
- [ ] Implement custom permission classes
- [ ] Add API rate limiting
- [ ] Configure CORS for production domains
- [ ] Create API authentication endpoints
- [ ] Implement API logging
- [ ] Add API documentation (Swagger/ReDoc)
- [ ] Create API versioning strategy
- [ ] Test API security with tools like Postman/Insomnia

---

## Security Testing Checklist

### Automated Testing
```python
# tests/test_security.py
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from unittest.mock import patch
import time

User = get_user_model()

class SecurityTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@mun.ca',
            password='testpass123'
        )
    
    def test_csrf_protection(self):
        """Test CSRF token is required for POST requests"""
        response = self.client.post(
            reverse('web:register_student'),
            data={'email': 'test@mun.ca'},
            # No CSRF token
        )
        self.assertEqual(response.status_code, 403)
    
    def test_login_required(self):
        """Test protected views require authentication"""
        response = self.client.get(reverse('web:student_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)
    
    @patch('django_ratelimit.decorators.is_ratelimited')
    def test_rate_limiting(self, mock_ratelimited):
        """Test rate limiting on login"""
        mock_ratelimited.return_value = True
        
        # Simulate rate limited request
        response = self.client.post(
            reverse('login'),
            data={'username': 'test', 'password': 'wrong'},
        )
        
        # Should be rate limited
        self.assertEqual(response.status_code, 429)
    
    def test_sql_injection(self):
        """Test SQL injection prevention"""
        # Attempt SQL injection in login
        response = self.client.post(
            reverse('login'),
            data={
                'username': "admin' OR '1'='1",
                'password': "' OR '1'='1"
            }
        )
        
        # Should not authenticate
        self.assertNotIn('_auth_user_id', self.client.session)
    
    def test_xss_prevention(self):
        """Test XSS prevention in user input"""
        # Create user with XSS attempt in name
        user = User.objects.create_user(
            username='xsstest',
            first_name='<script>alert("XSS")</script>',
            email='xss@mun.ca',
            password='testpass123'
        )
        
        self.client.force_login(user)
        response = self.client.get(reverse('web:student_dashboard'))
        
        # Script should be escaped
        self.assertNotIn('<script>alert("XSS")</script>', response.content.decode())
        self.assertIn('&lt;script&gt;', response.content.decode())
```

### Manual Testing Checklist
- [ ] Test CSRF protection by removing tokens from forms
- [ ] Test rate limiting by rapid login attempts
- [ ] Test authentication on all protected endpoints
- [ ] Test authorization with different user roles
- [ ] Test XSS with various payloads in all input fields
- [ ] Test SQL injection in search and filter parameters
- [ ] Test secure headers using securityheaders.com
- [ ] Test HTTPS enforcement and HSTS
- [ ] Test session security (secure cookies, logout)
- [ ] Test password reset flow for information disclosure
- [ ] Test file upload security (if applicable)
- [ ] Test API authentication and permissions
- [ ] Review security logs for proper event capture
- [ ] Perform security scan with OWASP ZAP
- [ ] Conduct penetration testing before production

---

## Deployment Security Checklist

### Pre-Deployment
- [ ] Set DEBUG = False
- [ ] Generate strong SECRET_KEY
- [ ] Configure ALLOWED_HOSTS with specific domains
- [ ] Enable HTTPS and configure SSL certificates
- [ ] Set up secure database credentials
- [ ] Configure secure email credentials
- [ ] Review and restrict CORS origins
- [ ] Set up log aggregation and monitoring
- [ ] Configure backup strategy
- [ ] Document incident response plan

### Post-Deployment
- [ ] Verify security headers are present
- [ ] Test HTTPS enforcement
- [ ] Monitor security logs
- [ ] Set up automated security scanning
- [ ] Schedule regular security updates
- [ ] Conduct security training for team
- [ ] Establish security review process for new features
- [ ] Create security documentation for team

---

## Compliance Considerations

### PIPEDA (Personal Information Protection and Electronic Documents Act)
- Implement consent mechanisms for data collection
- Provide data access and correction capabilities
- Implement data retention and deletion policies
- Ensure appropriate security safeguards
- Document privacy policy and make accessible

### WCAG 2.1 AA Accessibility
- Ensure security features don't break accessibility
- Provide accessible CAPTCHA alternatives
- Make error messages clear and helpful
- Ensure keyboard navigation works with security features
- Test with screen readers

### MUN Specific Requirements
- Enforce @mun.ca email for students
- Implement proper data classification
- Follow university security policies
- Coordinate with MUN IT for integration
- Comply with academic data protection requirements

---

## Conclusion

This comprehensive security review identifies critical vulnerabilities and provides detailed implementation guidance for securing the Talent Opportunity Hub application. Priority should be given to critical issues (HTTP method restrictions, rate limiting, and view protection) before moving to important and recommended enhancements.

Regular security audits, automated testing, and continuous monitoring are essential for maintaining security posture. Consider engaging professional security auditors for penetration testing before production deployment.

For questions or clarification on any security implementation, consult with the security team or reference the official Django security documentation at https://docs.djangoproject.com/en/stable/topics/security/