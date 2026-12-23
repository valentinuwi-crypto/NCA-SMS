import logging

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .dashboard import build_dashboard_context

logger = logging.getLogger(__name__)


class RoleLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f'Welcome back, {form.get_user().get_username()}!')
        return super().form_valid(form)

    def form_invalid(self, form):
        attempted = self.request.POST.get('username', '')
        logger.warning('Failed login attempt for username=%r', attempted)
        messages.error(self.request, 'Invalid username or password. Please try again.')
        return super().form_invalid(form)

    def get_success_url(self):
        return reverse_lazy('dashboard')


@login_required
def dashboard_view(request):
    user = request.user
    role = getattr(user, 'role', '')
    context = build_dashboard_context(user)
    context['breadcrumbs'] = [('Dashboard', None)]
    if role == 'ADMIN' or user.is_superuser:
        return render(request, 'accounts/admin_dashboard.html', context)
    if role == 'TEACHER':
        return render(request, 'accounts/teacher_dashboard.html', context)
    messages.warning(request, 'Your account does not have an assigned role. Please contact an administrator.')
    return render(request, 'accounts/dashboard_generic.html', context)


def home_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html', {'breadcrumbs': []})


def health_view(request):
    """Lightweight health check for hosting platforms and monitoring."""
    return JsonResponse({'status': 'ok'})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('login')
