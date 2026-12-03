from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path(
        "admin/login/",
        auth_views.LoginView.as_view(
            template_name="admin/login.html",
            redirect_authenticated_user=True,
            next_page="/",
        ),
        name="admin_login",
    ),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(
            template_name="admin/login.html",
            redirect_authenticated_user=True,
            next_page="/",
        ),
        name="accounts_login",
    ),
    path("admin/", admin.site.urls),
    path("", include("employee.urls")),
]