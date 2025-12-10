from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.deprecation import MiddlewareMixin
import time


class FailedLoginMiddleware(MiddlewareMixin):
    """
    Middleware to track and limit failed login attempts.
    """
    MAX_ATTEMPTS = 5
    LOCKOUT_TIME = 900  # 15 minutes in seconds
    
    def process_request(self, request):
        if request.user.is_authenticated:
            return None
            
        # Check if this is a login attempt
        if request.path == reverse('account_login') and request.method == 'POST':
            ip_address = request.META.get('REMOTE_ADDR', '')
            session_key = f"failed_login_{ip_address}"
            
            # Get current failed attempts from session
            failed_attempts = request.session.get(session_key, 0)
            last_attempt = request.session.get(f"{session_key}_time", 0)
            
            # Check if lockout period has expired
            if time.time() - last_attempt > self.LOCKOUT_TIME:
                # Reset failed attempts if lockout period expired
                request.session[session_key] = 0
                failed_attempts = 0
            
            # Check if user is locked out
            if failed_attempts >= self.MAX_ATTEMPTS:
                messages.error(
                    request, 
                    f'Too many failed login attempts. Please try again in {self.LOCKOUT_TIME // 60} minutes.'
                )
                return redirect('account_login')
                
        return None


class InactiveUserMiddleware(MiddlewareMixin):
    """
    Middleware to automatically log out inactive users.
    """
    def process_request(self, request):
        if request.user.is_authenticated:
            # Check if user account is still active
            if not request.user.is_active:
                logout(request)
                messages.error(
                    request, 
                    'Your account has been deactivated. Please contact an administrator.'
                )
                return redirect('account_login')
        return None