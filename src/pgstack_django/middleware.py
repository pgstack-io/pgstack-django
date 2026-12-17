import contextvars
import json
import re
import logging
from django.utils.deprecation import MiddlewareMixin
from django.db.backends.postgresql.base import DatabaseWrapper
from django.db import connection
from django.utils.module_loading import import_string
from django.conf import settings
from urllib.parse import quote

logger = logging.getLogger(__name__)

MAX_CONTEXT_SIZE = 1000000 # ~1MB

pgstack_context_var = contextvars.ContextVar('pgstack_context')

def get_pgstack_context(request):
    func_path = getattr(settings, 'PGSTACK_CONTEXT_FUNCTION', None)
    if func_path:
        func = import_string(func_path)
        return func(request)
    return {}

class PgStackMiddleware(MiddlewareMixin):
    def __init__(self, get_response):
        self.get_response = get_response
        super().__init__(get_response)

    def __call__(self, request):
        try:
            context = get_pgstack_context(request)
            pgstack_context_var.set(context)
        except Exception as e:
            logger.exception(f"Error while getting PgStack context: {e}")
            pgstack_context_var.set({})
        with connection.execute_wrapper(PgStackDBWrapper()):
            return self.get_response(request)

class PgStackDBWrapper:
    def __call__(self, execute, sql, params, many, context):
        try:
            conn = context["connection"]
            if not isinstance(conn, DatabaseWrapper) or 'postgresql' not in conn.settings_dict['ENGINE']:
                return execute(sql, params, many, context)

            pgstack_context = pgstack_context_var.get(None)
            if not pgstack_context:
                return execute(sql, params, many, context)

            if not isinstance(pgstack_context, dict):
                return execute(sql, params, many, context)

            mutation_match = re.match(r"(INSERT|UPDATE|DELETE)\s", sql, re.IGNORECASE)
            if not mutation_match:
                return execute(sql, params, many, context)

            json_str = json.dumps({ **pgstack_context, 'SQL': sql })
            escaped_sql_json = quote(json_str, safe='{},[]:"\'-/_=()% ')
            escaped_sql_json = escaped_sql_json.replace('*/', '* /').replace('/*', '/ *').replace('--', '- -').replace('%', '%%')

            sql_comment = " /*PgStack " + escaped_sql_json + " PgStack*/"
            # Context too large
            if len(sql_comment.encode('utf-8')) > MAX_CONTEXT_SIZE:
                return execute(sql, params, many, context)

            striped_sql = sql.rstrip()
            sql_with_comment = striped_sql[:mutation_match.end(1)] + sql_comment + striped_sql[mutation_match.end(1):]
            return execute(sql_with_comment, params, many, context)
        except Exception as e:
            logger.exception(f"Error in PgStackDBWrapper while executing SQL: {sql}. Error: {str(e)}")
            return execute(sql, params, many, context)
