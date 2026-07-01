"""
Views required for credit  App
"""
import ast
import json
import calendar
import re
from datetime import datetime
from registry.configs import country_list
# django imports
from django.conf import settings
from django.http import JsonResponse
from django.contrib.auth.models import Group, User
from django_serverside_datatable import datatable
from django.db.models import Count
from django.contrib import messages
from django.shortcuts import render, redirect, reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.core.files.storage import FileSystemStorage
from django.contrib.auth.models import Group
from credit_note_reference.tasks import export_raw_sql
# celery imports
from django_celery_results.models import TaskResult
# local imports
from credit_note_reference.models import *
from registry.main import (
    sql_row_count,
    get_sun_session,
    get_variants,
    check_permission,
    today,
    get_engine_bind_sun_session,
    celery_variant_filter,
    celery_object_string_to_dict,
    celery_input_data,
    delete_session,
    custom_django_paginator,
    pagination_post,
    get_user_variants,
    storage,
    group_on_error_code,
    SQLAlchemyPaginator,
    pgsql_paginator,
    modify_data,
    replace_empty_to_is_not_null,
    find_raw_sql_filters,
    get_paginated_data,
    get_raw_sql,
    kwargs_to_dict,
    get_django_groups,
    check_export_option,
)

PG_CONN = settings.PG_CONN_NAGEE
row_count = settings.PAGINATE_ROW_COUNT
CELERY_ASSET_EXPORT = 'sunsystems.tasks.export_asset'

DATATABLE_SEARCH = settings.DATATABLE_SEARCH
DATATABLE_ROW_COUNT = settings.DATATABLE_ROW_COUNT
DATATABLE_SEARCH_COUNT = settings.DATATABLE_SEARCH_COUNT

CELERY_RESULTS_PAGE = "celery_results.html"
MESSAGE_PAGE = "credit_note_reference/message.html"
PARAMS_CONST_1 = "tube_id=%s&"
PARAMS_CONST_2 = "%s=%s&"
JSON_EXTENSION = ".json"
FILE_NAME_RESPONSE = 'attachment; filename="{}"'
CELERY_INVOICE_TASK_NAME = 'credit_note_reference.tasks.credit_export'
CELERY_RAW_SQL_EXECUTE_NAME = 'credit_note_reference.tasks.export_raw_sql'
RESPONSE_MESSAGE_1 = "Please select atleast one criteria"


@login_required(login_url="/login/")
@require_http_methods(["GET"])
def credit(request):
    context = dict()
    context["left_nav"] = "credit_note_reference"
    context['year_month'] = datetime.today().strftime("%Y0%m")
    return render(request, "credit_search.html", context)


@login_required(login_url="/login/")
@require_http_methods(["POST"])
def credit_results(request):

    if request.method == "POST":
        context = dict()
        context["left_nav"] = "credit_note_reference"
        from_accounting_period = request.POST["from_period"]
        to_accounting_period = request.POST["to_period"]
        print(from_accounting_period, to_accounting_period)
        query, result = main_query_results(from_accounting_period, to_accounting_period)
        if not (from_accounting_period or to_accounting_period):
            context["message"] = RESPONSE_MESSAGE_1
            return render(request, MESSAGE_PAGE, context)
        request.session["raw_sql_query"] = query
        complete_data = get_credit_note_complete(
            result=result
        )
        partial_data = get_credit_note_partial(
            result=result
        )
        context["complete_data"] = complete_data
        context["partial_data"] = partial_data
        context["request"] = request
        context["datatable_search"] = DATATABLE_SEARCH
        context["datatable_row_count"] = DATATABLE_ROW_COUNT
        context["datatable_search_count"] = DATATABLE_SEARCH_COUNT
        context['from_accounting_period'] = from_accounting_period
        context['to_accounting_period'] = to_accounting_period
        context['complete_knockoff_type'] = 'complete'
        context['partial_knockoff_type'] = 'partial'
        return render(request, "credit_results.html", context)
    return redirect(reverse("credit_note_reference:search"))


@login_required(login_url="/login/")
@require_http_methods(["POST"])
@check_export_option
def credit_export(request):
    context = dict()
    context["left_nav"] = "credit_note_reference"

    if request.method == "POST":
        context = dict()
        context["left_nav"] = "credit_note_reference"
        from_accounting_period = request.POST["from_period"]
        to_accounting_period = request.POST["to_period"]
        raw_sql, result = main_query_export_results(from_accounting_period, to_accounting_period)
        kwargs = dict()
        kwargs['variant'] = 'IN1'
        kwargs['username'] = request.user.username
        kwargs['file_name'] = 'credit_note_reference'
        kwargs['knockoff_type'] = request.POST['knockoff_type']
        if 'select' not in raw_sql.lower():
            context['message'] = 'Only select query is allowed'
            return render(request, MESSAGE_PAGE, context)
        # task = export_raw_sql.delay(raw_sql, kwargs=kwargs)
        task = export_raw_sql(raw_sql, kwargs=kwargs)

        # context["task_id"] = task.id
        # context["current_task_id"] = task.id
        context["task_id"] = '123'
        context["current_task_id"] = '123'
        context["current_task_name"] = CELERY_RAW_SQL_EXECUTE_NAME
        # render the template
        return render(request, CELERY_RESULTS_PAGE, context)

    return render(request, "credit_note_reference:search", context)