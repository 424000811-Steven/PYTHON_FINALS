from django.urls import path
from . import api_views, views

app_name = "employee"

urlpatterns = [
    path("", views.employee_list, name="list"),
    path("logout/", views.logout_view, name="logout"),
    path("api/admin/login/", api_views.api_admin_login, name="api_admin_login"),
    path("api/meta/", api_views.api_meta, name="api_meta"),
    path("api/departments/", api_views.api_departments, name="api_departments"),
    path("api/employees/", api_views.api_employees, name="api_employees"),
    path("api/employees/<int:emp_id>/", api_views.api_employee_detail, name="api_employee_detail"),
]