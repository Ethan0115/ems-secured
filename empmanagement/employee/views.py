import logging
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied

from .forms import workform, makeRequestForm
from employee.models import Employee, Attendance, Notice, workAssignments, Requests

logger = logging.getLogger(__name__)


# ==============================================================================
# EMPLOYEE DASHBOARD & PROFILE VIEWS
# ==============================================================================

@login_required(login_url='/')
def dashboard(request):
    """Render authenticated employee dashboard."""
    info = Employee.objects.filter(eID=request.user.username)
    return render(request, "employee/index.html", {'info': info})


@login_required(login_url='/')
def attendance(request):
    """Render attendance records for the authenticated employee."""
    user_attendance = Attendance.objects.filter(eId__eID=request.user.username)
    return render(request, "employee/attendance.html", {"info": user_attendance})


# ==============================================================================
# NOTICE BOARD VIEWS
# ==============================================================================

@login_required(login_url='/')
def notice(request):
    """List all organization notices."""
    notices = Notice.objects.all().order_by('-publishDate')
    return render(request, "employee/notice.html", {"notices": notices})


@login_required(login_url='/')
def noticedetail(request, id):
    """View details of a specific notice safely."""
    noticedetail = get_object_or_404(Notice, noticeID=id)
    return render(request, "employee/noticedetail.html", {"noticedetail": noticedetail})


# ==============================================================================
# WORK & TASK MANAGEMENT VIEWS (IDOR & CSRF PROTECTED)
# ==============================================================================

@login_required(login_url='/')
def assignWork(request):
    """Assign work task to an employee with backend identity binding."""
    context = {}
    current_user_emp = get_object_or_404(Employee, eID=request.user.username)
    initial_data = {
        "assignerId": current_user_emp,
    }
    flag = ""
    
    if request.method == 'POST':
        form = workform(request.POST)
        if form.is_valid():
            task_instance = form.save(commit=False)
            # Enforce server-side assignerId binding (prevent parameter tampering)
            task_instance.assignerId = current_user_emp
            
            if task_instance.taskerId == current_user_emp:
                flag = "Invalid ID Selected: You cannot assign work to yourself."
            else:
                task_instance.save()
                flag = "Work Assigned Successfully!!"
                logger.info(f"AUDIT: Work assigned by '{request.user.username}' to '{task_instance.taskerId.eID}'")
                messages.success(request, "Work Assigned Successfully!!")
                return redirect('assignedworklist')
        else:
            flag = "Form validation failed. Please check your input."
    else:
        form = workform(initial=initial_data)

    context['form'] = form
    context['flag'] = flag
    return render(request, "employee/workassign.html", context)


@login_required(login_url='/')
def mywork(request):
    """List tasks assigned to the authenticated employee."""
    work = workAssignments.objects.filter(taskerId__eID=request.user.username)
    return render(request, "employee/mywork.html", {"work": work})


@login_required(login_url='/')
def workdetails(request, wid):
    """
    View work details with strict object-level authorization.
    Only the assigner, tasker, or a superuser may view details.
    """
    work = get_object_or_404(workAssignments, id=wid)
    
    # Object-Level Authorization Check
    user_id = request.user.username
    is_owner = (work.assignerId_id == user_id or work.taskerId_id == user_id or request.user.is_superuser)
    
    if not is_owner:
        logger.warning(
            f"SECURITY AUDIT: Unauthorized access attempt to Work ID {wid} "
            f"by user '{user_id}' from IP {request.META.get('REMOTE_ADDR')}"
        )
        raise PermissionDenied("You do not have permission to view this work assignment.")
        
    return render(request, "employee/workdetails.html", {"workdetails": work})


@login_required(login_url='/')
def assignedworklist(request):
    """List all work assigned out by the current employee."""
    works = workAssignments.objects.filter(assignerId__eID=request.user.username)
    return render(request, "employee/assignedworklist.html", {"works": works})


@login_required(login_url='/')
@require_POST  # Method Guarding: Reject GET requests to prevent CSRF / unauthorized deletions
def deletework(request, wid):
    """
    Secure Work Deletion View.
    Mitigates IDOR (OWASP A01:2021) and CSRF via HTTP POST method guarding and ownership checks.
    """
    work_item = get_object_or_404(workAssignments, id=wid)
    
    # Enforce Strict Object-Level Authorization Check
    if work_item.assignerId_id != request.user.username and not request.user.is_superuser:
        logger.warning(
            f"SECURITY AUDIT: Unauthorized delete attempt on Work ID {wid} "
            f"by user '{request.user.username}' from IP {request.META.get('REMOTE_ADDR')}"
        )
        raise PermissionDenied("You do not have permission to delete this work assignment.")
    
    work_item.delete()
    logger.info(f"AUDIT: Work ID {wid} deleted successfully by owner '{request.user.username}'")
    messages.success(request, "Work assignment deleted successfully.")
    return redirect('assignedworklist')


@login_required(login_url='/')
def updatework(request, wid):
    """
    Secure Work Update View.
    Ensures only the creator/assigner or superuser can update the work record.
    """
    work = get_object_or_404(workAssignments, id=wid)
    
    # Object-Level Authorization Check
    if work.assignerId_id != request.user.username and not request.user.is_superuser:
        logger.warning(
            f"SECURITY AUDIT: Unauthorized update attempt on Work ID {wid} "
            f"by user '{request.user.username}' from IP {request.META.get('REMOTE_ADDR')}"
        )
        raise PermissionDenied("You do not have permission to update this work assignment.")
        
    form = workform(request.POST or None, instance=work)
    flag = ""
    if request.method == 'POST':
        if form.is_valid():
            updated_instance = form.save(commit=False)
            # Prevent tampering of assignerId
            updated_instance.assignerId_id = request.user.username
            if updated_instance.taskerId_id == request.user.username:
                flag = "Invalid ID Selected: You cannot assign work to yourself."
            else:
                updated_instance.save()
                flag = "Work Updated Successfully!!"
                logger.info(f"AUDIT: Work ID {wid} updated by '{request.user.username}'")
                messages.success(request, "Work Updated Successfully!!")
                return redirect('assignedworklist')
        else:
            flag = "Form validation failed."

    return render(request, "employee/updatework.html", {
        'currentWork': work,
        'filledForm': form,
        'flag': flag
    })


# ==============================================================================
# PEER REQUEST VIEWS (ACCESS CONTROL ENFORCED)
# ==============================================================================

@login_required(login_url='/')
def makeRequest(request):
    """Submit a peer-to-peer resource request with backend identity enforcement."""
    context = {}
    current_user_emp = get_object_or_404(Employee, eID=request.user.username)
    initial_data = {
        "requesterId": current_user_emp,
    }
    flag = ""
    
    if request.method == 'POST':
        request_form = makeRequestForm(request.POST)
        if request_form.is_valid():
            req_instance = request_form.save(commit=False)
            # Enforce server-side requester identity
            req_instance.requesterId = current_user_emp
            
            if req_instance.destinationEmployeeId == current_user_emp:
                flag = "Invalid ID Selected: Cannot submit request to yourself."
            else:
                req_instance.save()
                flag = "Request Submitted Successfully"
                logger.info(f"AUDIT: Peer request sent from '{request.user.username}' to '{req_instance.destinationEmployeeId.eID}'")
                messages.success(request, "Request Submitted Successfully")
                return redirect('viewRequest')
        else:
            flag = "Invalid request submission."
    else:
        request_form = makeRequestForm(initial=initial_data)

    context['requestForm'] = request_form
    context['flag'] = flag
    return render(request, "employee/request.html", context)


@login_required(login_url='/')
def viewRequest(request):
    """View requests sent to the authenticated employee."""
    requests = Requests.objects.filter(destinationEmployeeId__eID=request.user.username)
    return render(request, "employee/viewRequest.html", {"requests": requests})


@login_required(login_url='/')
def requestdetails(request, rid):
    """
    View specific request details with authorization check.
    Only requester, destination employee, or superuser may access.
    """
    requestdetail = get_object_or_404(Requests, id=rid)
    user_id = request.user.username
    is_authorized = (
        requestdetail.requesterId_id == user_id or
        requestdetail.destinationEmployeeId_id == user_id or
        request.user.is_superuser
    )
    
    if not is_authorized:
        logger.warning(
            f"SECURITY AUDIT: Unauthorized access attempt to Request ID {rid} "
            f"by user '{user_id}' from IP {request.META.get('REMOTE_ADDR')}"
        )
        raise PermissionDenied("You do not have permission to view this request.")
        
    return render(request, "employee/requestdetails.html", {"requestdetail": requestdetail})


# ==============================================================================
# CENTRALIZED ERROR HANDLERS (INFORMATION DISCLOSURE MITIGATION)
# ==============================================================================

def custom_400(request, exception=None):
    """Custom Bad Request (400) view."""
    return render(request, 'errors/400.html', status=400)


def custom_403(request, exception=None):
    """Custom Permission Denied (403) view."""
    return render(request, 'errors/403.html', {'exception': exception}, status=403)


def custom_404(request, exception=None):
    """Custom Page Not Found (404) view."""
    return render(request, 'errors/404.html', status=404)


def custom_500(request):
    """Custom Server Error (500) view to prevent traceback leakage."""
    logger.error(f"Internal Server Error (500) on path: {request.path}", exc_info=True)
    return render(request, 'errors/500.html', status=500)