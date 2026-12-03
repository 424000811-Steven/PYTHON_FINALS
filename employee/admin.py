from django.contrib import admin
from .models import Department, Employee
from .views import _get_user_department


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "location")
    search_fields = ("code", "name")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_active:
            return qs.none()
        if request.user.is_superuser:
            dept = _get_user_department(request.user)
            return qs.filter(id=dept.id) if dept else qs
        return qs.none()


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("employee_code", "full_name", "department", "job_title", "salary", "status")
    list_filter = ("department", "status")
    search_fields = ("employee_code", "first_name", "last_name", "email")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.user.is_active:
            return qs.none()
        if request.user.is_superuser:
            dept = _get_user_department(request.user)
            return qs.filter(department=dept) if dept else qs
        return qs.filter(user=request.user)