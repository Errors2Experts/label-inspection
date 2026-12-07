from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import get_dashboard_data


@login_required
def dashboard(request):
    return render(request, 'dashboard/dashboard.html',
                  get_dashboard_data(request.user, request.GET.get('range')))
