import logging
from django.shortcuts import redirect, render
from django.contrib import messages
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from employee.models import Employee

logger = logging.getLogger(__name__)


def login_user(request):
    """Secure user authentication view."""
    if request.method == "POST":
        user_id = request.POST.get("id", "").strip()
        password = request.POST.get("password", "")
        
        if not user_id or not password:
            messages.error(request, "Username and password are required.")
            return redirect("/")
            
        user = authenticate(request, username=user_id, password=password)
        if user is not None:
            login(request, user)
            logger.info(f"AUDIT: User '{user_id}' logged in successfully.")
            return redirect("/ems/dashboard")
        else:
            logger.warning(f"SECURITY AUDIT: Failed login attempt for user '{user_id}' from IP {request.META.get('REMOTE_ADDR')}")
            messages.error(request, "Invalid Credentials")
            return redirect("/")

    return render(request, "employee/Login.html")


def logout_user(request):
    """User logout view."""
    if request.user.is_authenticated:
        logger.info(f"AUDIT: User '{request.user.username}' logged out.")
    logout(request)
    return redirect("/")


def signup(request):
    """User registration view with mandatory employee verification and password policy checks."""
    if request.method == "POST":
        user_id = request.POST.get("id", "").strip()
        password = request.POST.get("password", "")
        cnfpass = request.POST.get("cnfpass", "")
        
        if not user_id or not password:
            messages.error(request, "All fields are required.")
            return redirect("/signup")
            
        if password != cnfpass:
            messages.error(request, "Passwords do not match.")
            return redirect("/signup")
            
        # Verify employee existence in corporate roster
        if not Employee.objects.filter(eID=user_id).exists():
            messages.error(request, "Invalid Employee ID: Not found in employee database.")
            return redirect("/signup")
            
        if User.objects.filter(username=user_id).exists():
            messages.warning(request, "Employee account is already registered.")
            return redirect("/signup")
            
        # Validate password strength against Django security policy
        try:
            validate_password(password)
        except ValidationError as e:
            for error_msg in e.messages:
                messages.error(request, error_msg)
            return redirect("/signup")
            
        # Create user account securely
        user = User.objects.create_user(username=user_id, password=password)
        user.save()
        logger.info(f"AUDIT: New user account registered for employee ID '{user_id}'")
        messages.success(request, "Account registered successfully! Please log in.")
        return redirect("/")
            
    return render(request, "employee/signup.html")