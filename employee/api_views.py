import base64
import json
from decimal import Decimal, InvalidOperation
from django.contrib.auth import authenticate, login
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Department, Employee
from .views import _get_user_department, _scoped_queryset


def _get_superuser(request):
    if request.user.is_authenticated and request.user.is_active and request.user.is_superuser:
        return request.user

    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.lower().startswith("basic "):
        try:
            encoded = auth_header.split(" ", 1)[1].strip()
            decoded = base64.b64decode(encoded).decode("utf-8")
            if ":" in decoded:
                username, password = decoded.split(":", 1)
                user = authenticate(request, username=username, password=password)
                if user and user.is_active and user.is_superuser:
                    return user
        except Exception:
            pass

    username = request.headers.get("X-Username", "").strip()
    password = request.headers.get("X-Password", "")
    if username or password:
        user = authenticate(request, username=username, password=password)
        if user and user.is_active and user.is_superuser:
            return user

    return None


@csrf_exempt
def api_admin_login(request):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed."}, status=405)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    user = authenticate(request, username=username, password=password)
    if not user or not user.is_active:
        return JsonResponse({"error": "Invalid credentials."}, status=401)
    if not user.is_superuser:
        return JsonResponse({"error": "Superuser access only."}, status=403)

    login(request, user)
    dept = _get_user_department(user)
    is_main_admin = dept is None
    return JsonResponse(
        {
            "message": "Superuser authenticated.",
            "authenticated_user": user.username,
            "username": user.username,
            "is_superuser": True,
            "is_main_admin": is_main_admin,
            "department": dept.code if dept else "ALL",
        }
    )


def api_meta(request):
    user = _get_superuser(request)
    if not user:
        return JsonResponse({"error": "Superuser authentication required."}, status=401)

    dept = _get_user_department(user)
    depts = Department.objects.order_by("name") if dept is None else Department.objects.filter(id=dept.id)
    return JsonResponse(
        {
            "authenticated_user": user.username,
            "department": dept.code if dept else "ALL",
            "departments": [
                {"id": d.id, "code": d.code, "name": d.name}
                for d in depts
            ],
        }
    )


def api_departments(request):
    user = _get_superuser(request)
    if not user:
        return JsonResponse({"error": "Superuser authentication required."}, status=401)

    dept = _get_user_department(user)
    depts = Department.objects.order_by("name") if dept is None else Department.objects.filter(id=dept.id)
    return JsonResponse(
        {
            "departments": [
                {"id": d.id, "code": d.code, "name": d.name}
                for d in depts
            ]
        }
    )


@csrf_exempt
def api_employees(request):
    user = _get_superuser(request)
    if not user:
        return JsonResponse({"error": "Superuser authentication required."}, status=401)

    if request.method == "GET":
        qs = _scoped_queryset(user)
        q = request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(employee_code__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(email__icontains=q)
                | Q(job_title__icontains=q)
            )

        return JsonResponse(
            {
                "employees": [
                    {
                        "id": e.id,
                        "employee_id": e.employee_code,
                        "employee_code": e.employee_code,
                        "first_name": e.first_name,
                        "last_name": e.last_name,
                        "full_name": e.full_name,
                        "email": e.email,
                        "position": e.job_title,
                        "job_title": e.job_title,
                        "salary": str(e.salary),
                        "department": e.department.code if e.department else "",
                        "department_name": e.department.name if e.department else "",
                        "date_hired": e.date_hired.isoformat() if e.date_hired else "",
                        "status": e.status,
                    }
                    for e in qs
                ]
            }
        )

    if request.method == "POST":
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid JSON body."}, status=400)

        head_dept = _get_user_department(user)
        dept_id = payload.get("department_id")
        dept_name = (payload.get("department_name") or "").strip()

        if head_dept:
            target_dept = head_dept
        elif dept_id:
            target_dept = Department.objects.filter(id=dept_id).first()
        elif dept_name:
            target_dept = (
                Department.objects.filter(name__iexact=dept_name).first()
                or Department.objects.filter(code__iexact=dept_name).first()
            )
        else:
            target_dept = None

        if not target_dept:
            return JsonResponse({"error": "Select a valid department."}, status=400)

        employee_code = (payload.get("employee_id") or payload.get("employee_code") or "").strip()
        full_name = (payload.get("full_name") or "").strip()
        first_name = (payload.get("first_name") or "").strip()
        last_name = (payload.get("last_name") or "").strip()
        if not first_name and not last_name and full_name:
            parts = full_name.split(maxsplit=1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ""

        email = (payload.get("email") or "").strip()
        job_title = (payload.get("position") or payload.get("job_title") or "").strip()
        date_hired = (payload.get("date_hired") or "").strip() or None
        status = (payload.get("status") or Employee.Status.ACTIVE).strip()
        raw_salary = payload.get("salary")

        if not all([employee_code, first_name, email, job_title]):
            return JsonResponse({"error": "Missing required employee fields."}, status=400)

        try:
            create_kwargs = {
                "department": target_dept,
                "employee_code": employee_code,
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
                "job_title": job_title,
                "status": status,
            }
            if date_hired:
                create_kwargs["date_hired"] = date_hired
            if raw_salary is not None and str(raw_salary).strip() != "":
                create_kwargs["salary"] = Decimal(str(raw_salary).strip())

            emp = Employee(**create_kwargs)
            emp.full_clean()
            emp.save()
        except (IntegrityError, ValidationError, ValueError, InvalidOperation) as exc:
            return JsonResponse({"error": f"Invalid or duplicate record: {exc}"}, status=400)

        return JsonResponse(
            {
                "id": emp.id,
                "employee_id": emp.employee_code,
                "department": emp.department.code,
                "message": "Employee created.",
            },
            status=201,
        )

    return JsonResponse({"error": "Method not allowed."}, status=405)


@csrf_exempt
def api_employee_detail(request, emp_id):
    user = _get_superuser(request)
    if not user:
        return JsonResponse({"error": "Superuser authentication required."}, status=401)

    emp = _scoped_queryset(user).filter(id=emp_id).first()
    if not emp:
        return JsonResponse({"error": "Employee not found or out of scope."}, status=404)

    if request.method in ("PUT", "PATCH"):
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"error": "Invalid JSON body."}, status=400)

        head_dept = _get_user_department(user)
        if not head_dept:
            dept_id = payload.get("department_id")
            dept_name = (payload.get("department_name") or "").strip()
            target_dept = None
            if dept_id:
                target_dept = Department.objects.filter(id=dept_id).first()
            elif dept_name:
                target_dept = (
                    Department.objects.filter(name__iexact=dept_name).first()
                    or Department.objects.filter(code__iexact=dept_name).first()
                )
            if target_dept:
                emp.department = target_dept

        if "employee_code" in payload or "employee_id" in payload:
            emp.employee_code = (payload.get("employee_code") or payload.get("employee_id") or emp.employee_code).strip()
        if "first_name" in payload:
            emp.first_name = (payload.get("first_name") or "").strip()
        if "last_name" in payload:
            emp.last_name = (payload.get("last_name") or "").strip()
        if "email" in payload:
            emp.email = (payload.get("email") or "").strip()
        if "job_title" in payload or "position" in payload:
            emp.job_title = (payload.get("job_title") or payload.get("position") or "").strip()
        if "salary" in payload and payload.get("salary") is not None and str(payload.get("salary")).strip() != "":
            emp.salary = Decimal(str(payload.get("salary")).strip())
        if "date_hired" in payload and (payload.get("date_hired") or "").strip():
            emp.date_hired = (payload.get("date_hired") or "").strip()
        if "status" in payload and (payload.get("status") or "").strip():
            emp.status = (payload.get("status") or "").strip()

        try:
            emp.full_clean()
            emp.save()
        except (IntegrityError, ValidationError, ValueError, InvalidOperation) as exc:
            return JsonResponse({"error": f"Update failed: {exc}"}, status=400)

        return JsonResponse({"id": emp.id, "message": "Employee updated."})

    if request.method == "DELETE":
        emp.delete()
        return JsonResponse({"id": emp_id, "message": "Employee deleted."})

    return JsonResponse({"error": "Method not allowed."}, status=405)