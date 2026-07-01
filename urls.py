"""
matrix_dashboard URL Configuration
"""
# django imports
from django.urls import path
# local imports
from credit_note_reference import views

# app name
app_name = "credit_note_reference"

urlpatterns = [
    path(
        "search", views.credit, name="search"
    ),
    path(
        "credit_search_results", views.credit_results, name="credit_search_results"
    ),
    path(
        "credit_export_results", views.credit_export, name="credit_export_results"
    ),
]
