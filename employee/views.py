from django.contrib.auth import logout
from django.db.models import Q
from django.shortcuts import redirect, render
from .models import Department, Employee


def _get_user_department(user):
    if not user or not getattr(user, "is_authenticated", False):
        return None

    profile = Employee.objects.select_related("department").filter(user=user).first()
    if profile and getattr(profile, "department", None):
        return profile.department

    username_upper = (user.username or "").upper()
    for dept in Department.objects.all():
        code_upper = (dept.code or "").upper()
        if code_upper and (
            code_upper in username_upper
            or (user.email and user.email.lower() == f"{dept.code.lower()}@tems.local")
        ):
            return dept

    return None


def _scoped_queryset(user, dept_code=""):
    qs = Employee.objects.select_related("department", "user").order_by("id")

    if user and getattr(user, "is_authenticated", False) and user.is_active:
        if user.is_superuser:
            dept = _get_user_department(user)
            if dept:
                return qs.filter(department=dept)
            if dept_code:
                return qs.filter(department__code__iexact=dept_code)
            return qs
        return qs.filter(user=user)

    if dept_code:
        return qs.filter(department__code__iexact=dept_code)
    return qs


def logout_view(request):
    if getattr(request.user, "is_authenticated", False):
        logout(request)
    return redirect("/admin/login/")


def employee_list(request):
    query = request.GET.get("q", "").strip()
    selected_dept = request.GET.get("department", "").strip()
    selected_status = request.GET.get("status", "").strip()

    user_dept = _get_user_department(request.user)
    departments = Department.objects.order_by("name")

    if request.user.is_authenticated and request.user.is_superuser:
        if user_dept:
            qs = Employee.objects.select_related("department", "user").filter(department=user_dept)
            departments = Department.objects.filter(id=user_dept.id)
        else:
            qs = Employee.objects.select_related("department", "user")
    elif request.user.is_authenticated and not request.user.is_superuser:
        qs = Employee.objects.select_related("department", "user").filter(user=request.user)
        departments = Department.objects.filter(id=user_dept.id) if user_dept else Department.objects.none()
    else:
        qs = Employee.objects.select_related("department", "user")

    if query:
        qs = qs.filter(
            Q(employee_code__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(job_title__icontains=query)
        )

    if selected_dept:
        if selected_dept.isdigit():
            qs = qs.filter(department_id=int(selected_dept))
        else:
            qs = qs.filter(department__code__iexact=selected_dept)

    if selected_status:
        qs = qs.filter(status=selected_status)

    context = {
        "employees": qs.order_by("id"),
        "departments": departments,
        "status_choices": Employee.Status.choices,
        "query": query,
        "selected_dept": selected_dept,
        "selected_status": selected_status,
        "user_department": user_dept,
    }
    return render(request, "employee/employee_list.html", context)