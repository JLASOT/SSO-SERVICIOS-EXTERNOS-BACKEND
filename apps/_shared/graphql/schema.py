


import strawberry
from django.conf import settings
from strawberry.extensions import QueryDepthLimiter, MaxTokensLimiter, DisableIntrospection
from apps.integraciones.graphql.queries import IntegracionQuery
from apps.integraciones.graphql.mutations import IntegracionMutation
from .extensions import AuditoriaExtension

@strawberry.type
class Query(IntegracionQuery):
    @strawberry.field
    def ping(self) -> str:
        return "pong"
    
@strawberry.type
class Mutation(IntegracionMutation):
    pass

# 1. Armamos tu lista base de extensiones (siempre activas)
extensiones_activas = [
    AuditoriaExtension(),
    QueryDepthLimiter(max_depth=5),
    MaxTokensLimiter(max_token_count=500),
]

if not settings.DEBUG:
    extensiones_activas.append(DisableIntrospection())

# Aquí instanciamos el SCHEMA FINAL
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    extensions=extensiones_activas
    # extensions=[
    #     AuditoriaExtension,
    #     QueryDepthLimiter(max_depth=5),
    #     MaxTokensLimiter(max_token_count=500),
    # ]
)