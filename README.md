<div align="center">
  <a href="https://pgstack.io">
  </a>

  <p align="center">
    <a href="https://pgstack.io">Website</a>
    ·
    <a href="https://pgstack.io/docs">Docs</a>
    ·
    <a href="https://github.com/pgstack-io/pgstack-django-example">Example</a>
    ·
    <a href="https://github.com/pgstack-io/pgstack-django/issues/new">Report Bug</a>
    ·
    <a href="https://github.com/pgstack-io/pgstack-django/issues/new">Request Feature</a>
    ·
    <a href="https://discord.gg/mXeZ6w2tGf">Discord</a>
  </p>
</div>

# PgStack Django

[PgStack](https://pgstack.io) plugs into [Django](https://github.com/django/django) and your existing PostgreSQL database to track data changes automatically. It unlocks robust context-aware audit trails and time travel querying inside your application.

Designed with simplicity and non-invasiveness in mind, PgStack doesn't require any alterations to your existing database structure. It operates in the background, empowering you with data change tracking features.

This library is an optional Django integration, enabling you to pass application-specific context when performing database changes. This can include context such as the 'where' (API endpoint, worker, etc.), 'who' (user, cron job, etc.), and 'how' behind a change, thereby enriching the information captured by PgStack.

## Contents

- [Highlights](#highlights)
- [Use cases](#use-cases)
- [Quickstart](#quickstart)
- [Architecture overview](#architecture-overview)
- [License](#license)

## Highlights

- Automatic and secure database change tracking with application-specific context in a structured form
- 100% reliability in capturing data changes, even if executed through direct SQL outside the application
- High performance without affecting code runtime execution and database workload
- Easy-to-use without changing table structures and rewriting the code
- Time travel querying and ability to easily group and filter changes
- Scalability with an automatically provisioned cloud infrastructure
- Full ownership of your data

See [an example repo](https://github.com/pgstack-io/pgstack-django-example) for Django that automatically tracks all changes.

## Use cases

There's a wide range of use cases that PgStack is built for! The tech was initially built as a compliance engineering system for fintech that supported $15B worth of assets under management, but has since been extracted into a general-purpose utility. Some use cases include:

- **Audit Trails:** Use logs for compliance purposes or surface them to customer support and external customers.
- **Change Reversion:** Revert changes made by a user or rollback all data changes within an API request.
- **Time Travel:** Retrieve historical data without implementing event sourcing.
- **Troubleshooting:** Identify the root cause of application issues.
- **Distributed Tracing:** Track changes across distributed systems.
- **Testing:** Rollback or roll-forward to different application test states.
- **Analyzing Trends:** Gain insights into historical trends and changes for informed decision-making.

## Quickstart

Install the Python package

```sh
pip install pgstack-django
```

Add the PgStack app to your Django project's `INSTALLED_APPS`
```py
INSTALLED_APPS = [
    # Your other apps
    'pgstack_django.PgStackConfig',
]
```

Run the migration to add lightweight PostgreSQL triggers for passing application context with all data changes into PostgreSQL's replication log
```sh
python manage.py migrate
```

Add the PgStack middleware to your Django project app and add the path to a `get_pgstack_context` function to automatically pass application context with all tracked database changes made within an HTTP request:

```py
# settings.py
MIDDLEWARE = [
    # Your other middlewares
    'pgstack_django.PgStackMiddleware',
]

PGSTACK_CONTEXT_FUNCTION = 'your_project.utils.get_pgstack_context'
```

```py
# utils.py
def get_pgstack_context(request):
    # Return any custom context dict
    return {
      'user_id': request.user.id,
      'method': request.method,
      'path': request.path,
    }
```

Application context:
* Is bound to the current execution thread within an HTTP request.
* Is used only with `INSERT`, `UPDATE`, `DELETE` SQL queries performed via Django. Otherwise, it is a no-op.
* Is passed directly into PG [Write-Ahead Log](https://www.postgresql.org/docs/current/wal-intro.html) with data changes without affecting the structure of the database and SQL queries.

Application context will automatically include the original SQL query that performed data changes, which is generally useful for troubleshooting purposes.

Make database changes and make sure they're all stored in the `audit.changes` table of your PgStack database

```
psql [PGSTACK_DB_URL] -c 'SELECT "primary_key", "table", "operation", "before", "after", "context", "committed_at" FROM audit.changes;'

 primary_key | table | operation |                                before                               |                                after                                 |                                          context                                           |      committed_at
-------------+-------+-----------+---------------------------------------------------------------------+----------------------------------------------------------------------+--------------------------------------------------------------------------------------------+------------------------
 26          | todos | CREATE    | {}                                                                  | {"id": 26, "title": "Sleep", "description": "", "completed": false}  | {"user_id": null, "method": "POST", "path": "/todos/create/", "SQL": "INSERT INTO ..."}    | 2023-12-11 17:09:09+00
 27          | todos | CREATE    | {}                                                                  | {"id": 27, "title": "Eat", "description": "", "completed": false}    | {"user_id": null, "method": "POST", "path": "/todos/create/", "SQL": "INSERT INTO ..."}    | 2023-12-11 17:09:11+00
 28          | todos | CREATE    | {}                                                                  | {"id": 28, "title": "Repeat", "description": "", "completed": false} | {"user_id": null, "method": "POST", "path": "/todos/create/", "SQL": "INSERT INTO ..."}    | 2023-12-11 17:09:13+00
 26          | todos | UPDATE    | {"id": 26, "title": "Sleep", "description": "", "completed": false} | {"id": 26, "title": "Sleep", "description": "", "completed": true}   | {"user_id": null, "method": "POST", "path": "/todos/update/26/", "SQL": "UPDATE ..."}      | 2023-12-11 17:09:15+00
 27          | todos | DELETE    | {"id": 27, "title": "Eat", "description": "", "completed": false}   | {}                                                                   | {"user_id": null, "method": "POST", "path": "/todos/delete/27/", "SQL": "DELETE FROM ..."} | 2023-12-11 17:09:18+00
```

Check out our [Django docs](https://pgstack.io/docs/audit/orms/django) for more details.

When upgrading an existing installation, run `python manage.py migrate` before deploying the new middleware.

## Architecture overview

PgStack is designed to be lightweight and secure. It takes a practical approach to achieving the benefits of event sourcing without requiring rearchitecting existing code, switching to highly specialized databases, or using unnecessary git-like abstractions on top of databases. We want your system to work the way it already does with your existing database to allow keeping things as simple as possible.

PgStack plugs into both the database and application levels, ensuring 100% reliability and a comprehensive understanding of every change.

On the database level, PgStack securely connects to PostgreSQL's [Write-Ahead Log](https://www.postgresql.org/docs/current/wal-intro.html) and implements change data capture. This allows tracking even the changes that get triggered via direct SQL.

On the application level, this Python package automatically passes application context to the replication logs to enhance the low-level database changes. For example, information about a user who made a change, an API endpoint where the change was triggered, a worker name that automatically triggered database changes, etc.

PgStack workers then stitch the low-level data with the application context and store this information in a structured easily queryable format.

The cloud solution includes worker ingesters, queues for fault tolerance, and a serverless PostgreSQL.

## License

Distributed under the terms of the [LGPL-3.0 License](LICENSE).
If you need to modify and distribute the code, please release it to contribute back to the open-source community.

