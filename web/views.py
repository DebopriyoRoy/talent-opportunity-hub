from django.shortcuts import render
from django.http import HttpRequest, HttpResponse


def home(request: HttpRequest) -> HttpResponse:
    """Home page view with platform statistics and information"""
    context = {
        'total_students': 200,  # These could come from actual database counts later
        'total_employers': 30,
        'total_matches': 40,
        'improvement_percentage': 25,
    }
    return render(request, 'web/home.html', context)
