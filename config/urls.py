# from django.contrib import admin
# from django.urls import path
# from strawberry.django.views import GraphQLView
# from django.views.decorators.csrf import csrf_exempt
# from django.conf import settings

# # 1. Importamos ÚNICAMENTE el esquema protegido (El Guardia de Seguridad)
# from apps.graphql_api.schema import schema

# # 2. Las URLs usan ese esquema directamente
# urlpatterns = [
#     path("admin/", admin.site.urls),
#     path(
#         "graphql/",
#         csrf_exempt(GraphQLView.as_view(schema=schema))
#         if settings.DEBUG
#         else GraphQLView.as_view(schema=schema),
#     ),
# ]


from django.contrib import admin
from django.urls import path
from strawberry.django.views import GraphQLView
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings

from apps._shared.graphql.schema import schema

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Endpoint de GraphQL
    path(
        'graphql/',
        csrf_exempt(
            GraphQLView.as_view(
                schema=schema,
                # Esto es excelente por seguridad: oculta la interfaz de Strawberry en producción
                graphiql=settings.DEBUG, 
            )
        )
    ),
]

