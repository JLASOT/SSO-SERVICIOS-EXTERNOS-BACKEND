# Backend Template

## Setup rapido

1. Crear entorno virtual y activar
2. Instalar requirements
3. Copiar `.env.example` a `.env`
4. Ejecutar migraciones
5. Levantar servidor

```
backend-template-django-strawberry
├─ apps
│  ├─ auditoria
│  │  ├─ admin.py
│  │  ├─ apps.py
│  │  ├─ middleware.py
│  │  ├─ migrations
│  │  │  ├─ 0001_initial.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ 0001_initial.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ models.py
│  │  ├─ tests.py
│  │  ├─ utils.py
│  │  ├─ views.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ admin.cpython-314.pyc
│  │     ├─ apps.cpython-314.pyc
│  │     ├─ middleware.cpython-314.pyc
│  │     ├─ models.cpython-314.pyc
│  │     ├─ utils.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ graphql_api
│  │  ├─ admin.py
│  │  ├─ apps.py
│  │  ├─ extensions.py
│  │  ├─ migrations
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ models.py
│  │  ├─ schema.py
│  │  ├─ tests.py
│  │  ├─ views.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ admin.cpython-314.pyc
│  │     ├─ apps.cpython-314.pyc
│  │     ├─ extensions.cpython-314.pyc
│  │     ├─ models.cpython-314.pyc
│  │     ├─ schema.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ integraciones
│  │  ├─ admin.py
│  │  ├─ apps.py
│  │  ├─ graphql
│  │  ├─ migrations
│  │  │  ├─ 0001_initial.py
│  │  │  ├─ 0002_alter_clienteremoto_expira_en.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ 0001_initial.cpython-314.pyc
│  │  │     ├─ 0002_alter_clienteremoto_expira_en.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ models
│  │  │  ├─ clientes_remotos.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ clientes_remotos.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ repository
│  │  ├─ services
│  │  ├─ tests.py
│  │  ├─ views.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ admin.cpython-314.pyc
│  │     ├─ apps.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ tickets
│  │  ├─ apps.py
│  │  ├─ graphql
│  │  │  ├─ inputs.py
│  │  │  ├─ mutations.py
│  │  │  ├─ queries.py
│  │  │  ├─ types.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ inputs.cpython-314.pyc
│  │  │     ├─ mutations.cpython-314.pyc
│  │  │     ├─ queries.cpython-314.pyc
│  │  │     ├─ types.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ migrations
│  │  │  ├─ 0001_initial.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ 0001_initial.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ models
│  │  │  ├─ ticket.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ ticket.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ repositories
│  │  │  ├─ ticket_repository.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ ticket_repository.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ services
│  │  │  ├─ ticket_service.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ ticket_service.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ tests
│  │  │  └─ __init__.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ apps.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  └─ _shared
│     ├─ graphql
│     │  ├─ base_schema.py
│     │  └─ __pycache__
│     │     └─ base_schema.cpython-314.pyc
│     ├─ __init__.py
│     └─ __pycache__
│        └─ __init__.cpython-314.pyc
├─ config
│  ├─ asgi.py
│  ├─ settings
│  │  ├─ base.py
│  │  ├─ local.py
│  │  ├─ production.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ base.cpython-314.pyc
│  │     ├─ local.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ urls.py
│  ├─ wsgi.py
│  ├─ __init__.py
│  └─ __pycache__
│     ├─ urls.cpython-314.pyc
│     ├─ wsgi.cpython-314.pyc
│     └─ __init__.cpython-314.pyc
├─ core
│  ├─ audit
│  │  └─ __init__.py
│  ├─ autenticacion
│  │  ├─ autenticacion.py
│  │  ├─ decoradores.py
│  │  ├─ estructura.py
│  │  ├─ jwt.py
│  │  ├─ permisos.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ autenticacion.cpython-314.pyc
│  │     ├─ decoradores.cpython-314.pyc
│  │     ├─ estructura.cpython-314.pyc
│  │     ├─ jwt.cpython-314.pyc
│  │     ├─ permisos.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ auth
│  │  ├─ authentication.py
│  │  ├─ decorators.py
│  │  ├─ jwt.py
│  │  ├─ permissions.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ decorators.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ bitacora
│  │  ├─ apps.py
│  │  ├─ decorators.py
│  │  ├─ serializers.py
│  │  ├─ services.py
│  │  ├─ signals.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ apps.cpython-314.pyc
│  │     ├─ decorators.cpython-314.pyc
│  │     ├─ models.cpython-314.pyc
│  │     ├─ serializers.cpython-314.pyc
│  │     ├─ services.cpython-314.pyc
│  │     ├─ signals.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ cache
│  │  ├─ redis_cache.py
│  │  └─ __init__.py
│  ├─ database
│  │  ├─ managers.py
│  │  ├─ routers.py
│  │  └─ __init__.py
│  ├─ middleware
│  │  └─ __init__.py
│  ├─ permissions
│  │  ├─ apps.py
│  │  ├─ decorators.py
│  │  ├─ management
│  │  │  ├─ commands
│  │  │  │  ├─ generar_permisos.py
│  │  │  │  ├─ __init__.py
│  │  │  │  └─ __pycache__
│  │  │  │     ├─ generar_permisos.cpython-314.pyc
│  │  │  │     └─ __init__.cpython-314.pyc
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ migrations
│  │  │  ├─ 0001_initial.py
│  │  │  ├─ __init__.py
│  │  │  └─ __pycache__
│  │  │     ├─ 0001_initial.cpython-314.pyc
│  │  │     └─ __init__.cpython-314.pyc
│  │  ├─ models.py
│  │  ├─ scanner.py
│  │  ├─ services.py
│  │  ├─ __init__.py
│  │  └─ __pycache__
│  │     ├─ apps.cpython-314.pyc
│  │     ├─ decorators.cpython-314.pyc
│  │     ├─ models.cpython-314.pyc
│  │     ├─ scanner.cpython-314.pyc
│  │     ├─ services.cpython-314.pyc
│  │     └─ __init__.cpython-314.pyc
│  ├─ utils
│  │  ├─ decorators.py
│  │  ├─ helpers.py
│  │  ├─ permissions.py
│  │  └─ __init__.py
│  ├─ __init__.py
│  └─ __pycache__
│     ├─ schema.cpython-314.pyc
│     ├─ settings.cpython-314.pyc
│     ├─ urls.cpython-314.pyc
│     ├─ wsgi.cpython-314.pyc
│     └─ __init__.cpython-314.pyc
├─ docker-compose.yml
├─ Dockerfile
├─ manage.py
├─ README.md
└─ requirements
   └─ base.txt

```