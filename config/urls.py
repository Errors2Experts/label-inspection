"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import profile_page
from history.views import history_evidence
from reports.views import report_list

from inspections.pages import inspection_page

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/", include("accounts.urls")),
    path("api/products/", include("products.urls")),
    path("api/inspections/", include("inspections.urls")),
    path("api/", include("compliance.urls")),
    path("api/history/", include("history.urls")),
    path("api/reports/", include("reports.urls")),
    
    path('', include('accounts.page_urls')),
    path('', include('products.page_urls')),
    path('', include('compliance.page_urls')),
    # History frontend page
    path("history/", history_evidence, name="history_page"),
    # Reports frontend page
    path("reports/", report_list, name="reports_page"),
    # New Inspection frontend page
    path("inspections/new/", inspection_page, name="inspection_page"),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )