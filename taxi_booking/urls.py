"""
Root URL configuration for the taxi booking project.

App-specific routes are included here; views are implemented in later modules.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from apps.accounts import admin_views

urlpatterns = [
    path('admin/', admin.site.urls),

    # django-allauth authentication URLs
    path('accounts/', include('allauth.urls')),

    # Project app routes (stubs until each module is built)
    path('', TemplateView.as_view(template_name='home.html'), name='home'),
    path('auth/', include('apps.accounts.urls')),
    path('rides/', include('apps.rides.urls')),
    path('drivers/', include('apps.drivers.urls')),
    path('payments/', include('apps.payments.urls')),
    path('reviews/', include('apps.reviews.urls')),
    path('admin-panel/', include(([
        path('drivers/', admin_views.admin_drivers_view, name='drivers'),
        path('drivers/<int:profile_id>/toggle/', admin_views.admin_toggle_driver_approval, name='toggle_driver'),
        path('rides/live/', admin_views.admin_live_rides_view, name='live_rides'),
        path('revenue/', admin_views.admin_revenue_view, name='revenue'),
    ], 'admin_panel'))),
]

# Serve uploaded media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
