# __future__ should import at begning of file
from __future__ import absolute_import, unicode_literals
# library imports
import os
import csv
import string
import random
import datetime
import pandas as pd
from io import StringIO
from zipfile import ZipFile, ZIP_DEFLATED
from sqlalchemy import and_
# celery imports
from celery import shared_task, current_task
from django_celery_results.models import TaskResult
# django imports
from django.conf import settings
from django.core.files.storage import FileSystemStorage

from oneconsole.config import sql_column_names_dict
from credit_note_reference.models import create_session

from zipfile import ZipFile, ZIP_DEFLATED

from registry.main import (
    Packet,
    storage,
    get_sun_session,
    total_row_count,
    get_engine_bind_sun_session,
    update_task_state,
    zip_file_write,
    generate_file_url,
    csv_writer,
    update_task_state
)

CELERY_FETCH_ROWS = settings.CELERY_FETCH_ROWS
CELERY_UPDATE_PERCENT_LIST = settings.CELERY_UPDATE_PERCENT_LIST


def export_raw_sql(raw_sql, **kwargs):
    kwargs = kwargs['kwargs']
    variant = kwargs['variant']
    file_name = kwargs['file_name']
    knockoff_type = kwargs['knockoff_type']
    sun, session = get_engine_bind_sun_session(variant)
    # update celery status
    # update_task_state(current_task=current_task,
    #                   state="PENDING",
    #                   )

    # find the total row count
    total = total_row_count(session, raw_sql)
    # execute the query
    result_proxy = session.execute(raw_sql)
    # column names
    fieldnames = result_proxy.keys()
    # generate file path
    file_url, zip_file_name, csv_file_name, backup_folder_path = generate_file_url(variant, file_name)
    # write rows into zip file and update celery
    zip_file_write_credit_note(knockoff_type, file_url, csv_file_name, fieldnames, result_proxy, current_task, total)
    # close the result_proxy connection
    result_proxy.close()
    # make results dict
    results = {"current": total,
               "total": total,
               "percent": 100,
               'file_name': zip_file_name,
               "folder_path": backup_folder_path,
               }
    return results


def zip_file_write_credit_note(
        knockoff_type, file_url, csv_file_name, fieldnames, result_proxy, current_task, total, \
        result_list=None,
        ):
    '''
    writes rows into a csv inside a zip file and updates celery
    '''
    csvfile_path = file_url.split('.')[0] + '.csv'
    csvfile = open(csvfile_path, 'w', newline='')
    # Remove unwanted columns
    fieldnames_remove = fieldnames.copy()
    fieldnames_remove.remove('BaseAmount')
    fieldnames_remove.remove('CreditNoteReference')
    fieldnames_remove.remove('DebitCreditMarker')
    if (knockoff_type == 'complete'):
        fieldnames_remove.remove('AllocationMarker9')
    else:
        fieldnames_remove.remove('AllocationMarker8')
    csvwriter = csv.DictWriter(
                        csvfile,
                        fieldnames=fieldnames_remove,
                        delimiter=',',
                        extrasaction='ignore',
                        )
    # initialize csv writer
    csvwriter.writeheader()
    # set flag as true
    flag = True
    row_count = 0
    if result_list:
        row_count = csv_writer(csvwriter, current_task, result_list, row_count, total)
    else:
        # when flag is true
        while flag:
            try:
                #  fetch only 10000 records per loop
                partial_results = result_proxy.fetchmany(settings.CELERY_FETCH_ROWS)
                partial_results_sum = []
                for i in range(len(partial_results)):
                    base_amount = 0
                    base_list = []
                    base_list_2 = []
                    element = []
                    for j in range(i+1, len(partial_results)):
                        if (partial_results[i][7] == partial_results[j][8]):
                            base_list.append(partial_results[j])
                    for j in range(len(base_list)):
                        base_amount = base_amount + base_list[j][1]
                    for j in range(len(base_list)):
                        if knockoff_type == 'complete':
                            if (partial_results[i][7] == base_list[j][8] and (partial_results[i][1] + base_amount) == 0):
                                element = partial_results[i]
                                base_list_2.append(base_list[j])
                        else:
                            if (partial_results[i][7] == base_list[j][8] and (partial_results[i][1] + base_amount) != 0):
                                element = partial_results[i]
                                base_list_2.append(base_list[j])
                    if element:
                        partial_results_sum.append(element)
                        partial_results_sum.extend(base_list_2)
                partial_results_modified = partial_results_sum
            except Exception as e:
                print (e)
                partial_results_modified = result_proxy[:settings.CELERY_FETCH_ROWS]
                del result_proxy[:settings.CELERY_FETCH_ROWS]

            # if empty
            if not partial_results_modified:
                # set flag as false
                flag = False
            else:
                results = [dict(row) for row in partial_results_modified]
                account_counter = {}
                for i in range(len(results)):
                    if results[i]["BatchNumber"] == ' ':
                        acc = results[i]["AccountCode"]
                        amount = float(results[i]["BaseAmount"])

                        if amount > 0:
                            account_counter[acc] = account_counter.get(acc, 0) + 1
                            for s in results[i + 1:]:
                                if s["AccountCode"] == results[i]["AccountCode"] and s["DebitCreditMarker"] == "C":
                                    results[i]["BatchNumber"] = account_counter.get(acc)
                                    s["BatchNumber"] = account_counter.get(acc)
                del fieldnames[1]
                del fieldnames[6]
                csvwriter.writerows(results)
                row_count = row_count + len(results)
                # update celery task
                # update_task_state(
                #         current_task=current_task,
                #         state="STARTED",
                #         index=row_count,
                #         total=total,
                #         )
    # write into zip file
    file_name =  csvfile_path.split('/')[-1]
    # when completed update
    # update_task_state(  current_task=current_task,
    #                     state = "SUCCESS",
    #                     index=total,
    #                     total=total,
    #                     )
    # close the temp file
    csvfile.close()

    with ZipFile(file_url, 'w', ZIP_DEFLATED) as zip_file:
        zip_file.write(csvfile_path, file_name)
        # remove the temp file
        os.remove(csvfile_path)
    return True