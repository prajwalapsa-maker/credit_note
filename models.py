from django.db import models
from django.conf import settings
from django.contrib.auth.models import User
from sqlalchemy.orm import sessionmaker
from registry.main import (
    sql_row_count,
    execute,
)


# Create your models here.
def create_session():
    registry = settings.REGISTRY
    # get the sun domain db
    sun = registry.get_sun_domain()
    # get the engine
    engine = sun.metadata.bind
    # create a session and bind engine
    session_class = sessionmaker(bind=engine)
    # get the session function
    session = session_class()
    return session

def main_query_results(from_accounting_period, to_accounting_period):
    query = '''
        SELECT 
        J1.ACCNT_CODE AS AccountCode,
        J1.PERIOD AS AccountingPeriod,
        SUM(
        - J1.AMOUNT
        ) AS BaseAmount,
        J1.D_C AS DebitCreditMarker,
        SUM(
        - J1.OTHER_AMT
            ) AS TransactionAmount,
        CAST((J1.TRANS_DATETIME) AS DATE) AS TransactionDate,
        J1.JRNAL_NO AS JournalNo,
        J1.JRNAL_TYPE AS JournalType,
        J1.TREFERENCE AS TransactionReference,
        J1.ANAL_T9 AS SequenceAnalysisCode,
        J2.GNRL_DESCR_11 AS CreditNoteReference,
        ' ' AS AllocationMarker
        FROM
        ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
        LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2
        ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
        WHERE
        NOT ('A' like '%Z%' AND J1.JRNAL_SRCE IN ('B/F', 'CLRDN') AND J1.JRNAL_NO = 0 )
        AND CASE 1 WHEN 1 THEN 'A' ELSE J1.ACCNT_CODE END =N'A'
        AND RTRIM(J1.ACCNT_CODE) LIKE N'DL%'
        AND J1.PERIOD BETWEEN {0} AND {1}
        AND RTRIM(J1.JRNAL_TYPE) LIKE N'S%'
        AND J1.ALLOCATION=' '
        AND (J1.TREFERENCE IN
            (SELECT J2.GNRL_DESCR_11
            FROM ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
            LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2 ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
            WHERE J1.ACCNT_CODE LIKE 'DL%')
            OR J2.GNRL_DESCR_11 IN
            (SELECT J1.TREFERENCE
            FROM ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
            LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2 ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
            WHERE J1.ACCNT_CODE LIKE 'DL%'))
        GROUP BY J1.ACCNT_CODE,J1.PERIOD,J1.D_C,CAST((J1.TRANS_DATETIME) as DATE),J1.JRNAL_NO,J1.JRNAL_TYPE,J1.TREFERENCE,J1.ANAL_T9,J2.GNRL_DESCR_11,J1.ALLOCATION
        ORDER BY J1.TREFERENCE, J2.GNRL_DESCR_11
        '''.format(from_accounting_period, to_accounting_period)
    session = create_session()
    result = execute(session, query).fetchall()
    session.close()
    return query, result


def main_query_export_results(from_accounting_period, to_accounting_period):
    query = '''
        SELECT 
        J1.ACCNT_CODE AS AccountCode,
        SUM(
        - J1.AMOUNT
        ) AS BaseAmount,
        J1.D_C AS DebitCreditMarker,
        J1.JRNAL_NO AS JournalNo,
        J1.JRNAL_LINE AS JournalLine,
        J1.JRNAL_TYPE AS JournalType,
        J1.ANAL_T9 AS SequenceAnalysisCode,
        J1.TREFERENCE AS TransactionReference,
        J2.GNRL_DESCR_11 AS CreditNoteReference,
        '8' AS AllocationMarker8,
        '9' AS AllocationMarker9,
        ' ' As BatchNumber
        FROM
        ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
        LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2
        ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
        WHERE
        NOT ('A' like '%Z%' AND J1.JRNAL_SRCE IN ('B/F', 'CLRDN') AND J1.JRNAL_NO = 0 )
        AND CASE 1 WHEN 1 THEN 'A' ELSE J1.ACCNT_CODE END =N'A'
        AND RTRIM(J1.ACCNT_CODE) LIKE N'DL%'
        AND J1.PERIOD BETWEEN {0} AND {1}
        AND RTRIM(J1.JRNAL_TYPE) LIKE N'S%'
        AND J1.ALLOCATION=' '
        AND (J1.TREFERENCE IN
            (SELECT J1.TREFERENCE
            FROM ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
            LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2 ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
            WHERE J1.ACCNT_CODE LIKE 'DL%')
            OR J2.GNRL_DESCR_11 IN
            (SELECT J2.GNRL_DESCR_11
            FROM ([ALDINDIA].[dbo].IN1_A_SALFLDG J1
            LEFT OUTER JOIN [ALDINDIA].[dbo].IN1_A_SALFLDG_LAD J2 ON J2.ACCNT_CODE = J1.ACCNT_CODE AND J2.PERIOD = J1.PERIOD AND J2.TRANS_DATETIME = J1.TRANS_DATETIME AND J2.JRNAL_NO = J1.JRNAL_NO AND J2.JRNAL_LINE = J1.JRNAL_LINE)
            WHERE J1.ACCNT_CODE LIKE 'DL%'))
        GROUP BY J1.ACCNT_CODE,J2.GNRL_DESCR_11,J1.D_C,J1.TREFERENCE,J1.JRNAL_NO,J1.JRNAL_LINE,J1.JRNAL_TYPE,J1.ANAL_T9
        ORDER BY J1.TREFERENCE, J2.GNRL_DESCR_11
        '''.format(from_accounting_period, to_accounting_period)
    session = create_session()
    result = execute(session, query).fetchall()
    session.close()
    
    return query, result


def get_credit_note_complete(result):
    data_rows = result
    data=[]
    for i in range(len(data_rows)):
        base = 0
        base_list = []
        element = []
        base_list_2 = []
        for j in range(i + 1, len(data_rows)):
            if (data_rows[i][8] == data_rows[j][10] ):
                base_list.append(data_rows[j])
        for k in range(len(base_list)):
            base = base + base_list[k][2]
        for k in range(len(base_list)):
            if (data_rows[i][8] == base_list[k][10] and (data_rows[i][2] + base) == 0):
                element = data_rows[i]
                base_list_2.append(base_list[k])
        if element != []:
            data.append(element)
            data.extend(base_list_2)
    return data


def get_credit_note_partial(result):
    data_rows = result
    data=[]
    for i in range(len(data_rows)):
        base = 0
        base_list = []
        element = []
        base_list_2 = []
        for j in range(i + 1, len(data_rows)):
            if (data_rows[i][8] == data_rows[j][10] ):
                base_list.append(data_rows[j])
        for k in range(len(base_list)):
            base = base + base_list[k][2]
        for k in range(len(base_list)):
            if (data_rows[i][8] == base_list[k][10] and (data_rows[i][2] + base) != 0):
                element = data_rows[i]
                base_list_2.append(base_list[k])
        if element:
            data.append(element)
            data.extend(base_list_2)
    return data
