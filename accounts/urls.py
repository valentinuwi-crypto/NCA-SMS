from django.urls import path
from django.contrib.auth import views as auth_views
from .views import RoleLoginView, dashboard_view, home_view, logout_view, health_view

urlpatterns = [
    path('', home_view, name='home'),
    path('health', health_view, name='health'),
    path('health/', health_view),
    path('login/', RoleLoginView.as_view(), name='login'),
    path('logout/', logout_view, name='logout'),
    path('dashboard/', dashboard_view, name='dashboard'),
]
