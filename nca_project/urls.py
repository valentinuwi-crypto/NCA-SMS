from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('dj-admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('academics.urls')),
    path('', include('school.urls')),
]
