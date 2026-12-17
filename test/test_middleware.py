import django
from django.conf import settings
from django.test import SimpleTestCase
from unittest import mock
from django.db.backends.postgresql.base import DatabaseWrapper
from pgstack_django.middleware import (
    PgStackDBWrapper,
    pgstack_context_var,
)

if not settings.configured:
    settings.configure(
        DEBUG=True,
        SECRET_KEY='your-secret-key',
        DATABASES={
            'default': {
                'ENGINE': 'django.db.backends.postgresql',
                'NAME': ':memory:',
            }
        },
        INSTALLED_APPS=[
            'django.contrib.auth',
            'django.contrib.contenttypes',
            'pgstack_django.PgStackConfig',
        ],
        MIDDLEWARE=['pgstack_django.PgStackMiddleware'],
    )

class TestPgStackDBWrapper(SimpleTestCase):
    def setUp(self):
        django.setup()
        self.middleware = PgStackDBWrapper()
        self.execute_mock = mock.Mock()
        self.sql = "INSERT INTO table_name (column1) VALUES ('value1');"
        self.params = None
        self.many = False
        self.conn_mock = mock.Mock(spec=DatabaseWrapper)
        self.conn_mock.settings_dict = {'ENGINE': 'django.db.backends.postgresql'}
        self.context = {'connection': self.conn_mock}

    def test_non_postgres_engine(self):
        self.conn_mock.settings_dict['ENGINE'] = 'django.db.backends.sqlite3'
        pgstack_context_var.set({'user_id': 1})
        self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
        self.execute_mock.assert_called_with(self.sql, self.params, self.many, self.context)

    def test_no_pgstack_context(self):
        pgstack_context_var.set(None)
        self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
        self.execute_mock.assert_called_with(self.sql, self.params, self.many, self.context)

    def test_pgstack_context_not_dict(self):
        pgstack_context_var.set("invalid_context")
        self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
        self.execute_mock.assert_called_with(self.sql, self.params, self.many, self.context)

    def test_non_mutating_sql(self):
        pgstack_context_var.set({'user_id': 1})
        select_sql = "SELECT * FROM table_name;"
        self.middleware(self.execute_mock, select_sql, self.params, self.many, self.context)
        self.execute_mock.assert_called_with(select_sql, self.params, self.many, self.context)

    def test_sql_comment_added(self):
        pgstack_context_var.set({'user': 'test_user'})
        self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
        called_sql = self.execute_mock.call_args[0][0]
        self.assertTrue(called_sql.startswith("INSERT /*PgStack "))
        self.assertIn(" PgStack*/ INTO table_name", called_sql)

    def test_sql_comment_added_after_striping(self):
        pgstack_context_var.set({'user': 'test_user'})
        self.sql = "INSERT INTO table_name (column1) VALUES ('value1'); "
        self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
        called_sql = self.execute_mock.call_args[0][0]
        self.assertTrue(called_sql.startswith("INSERT /*PgStack "))
        self.assertIn(" PgStack*/ INTO table_name", called_sql)
        self.assertTrue(called_sql.endswith(";"))

    def test_sql_comment_not_too_large(self):
        pgstack_context_var.set({'user': 'test_user' * 1000})
        with mock.patch('pgstack_django.middleware.MAX_CONTEXT_SIZE', 100):
            self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
            self.execute_mock.assert_called_with(self.sql, self.params, self.many, self.context)

    def test_exception_handling(self):
        pgstack_context_var.set({'user': 'test_user'})
        with mock.patch('json.dumps', side_effect=Exception('Test exception')):
            with self.assertLogs('pgstack_django.middleware', level='ERROR'):
                self.middleware(self.execute_mock, self.sql, self.params, self.many, self.context)
            self.execute_mock.assert_called_with(self.sql, self.params, self.many, self.context)
