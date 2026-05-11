# import strawberry

# # Cuando quieras habilitar una app, solo descomenta su importación y agrégala a las clases abajo.
# # from apps.tickets.graphql.queries import Query as TicketQuery
# # from apps.tickets.graphql.mutations import Mutation as TicketMutation

# @strawberry.type
# class Query:
#     # Strawberry requiere al menos un campo activo. 
#     # Este ping sirve para probar que el esquema base funciona.
#     @strawberry.field
#     def ping(self) -> str:
#         return "pong (base_schema activo)"

# @strawberry.type
# class Mutation:
#     @strawberry.mutation
#     def dummy_mutation(self) -> str:
#         return "ok"


import strawberry
from strawberry.extensions import QueryDepthLimiter, MaxTokensLimiter
from apps.integraciones.graphql.queries import IntegracionQuery
from apps.integraciones.graphql.mutations import IntegracionMutation
# Importa aquí tu extensión de auditoría
# from apps.graphql_api.extensions import AuditoriaExtension # Mueve este archivo a core/ o shared/ si borras graphql_api

from .extensions import AuditoriaExtension

@strawberry.type
class Query(IntegracionQuery):
    @strawberry.field
    def ping(self) -> str:
        return "pong"
@strawberry.type
class Mutation(IntegracionMutation):
    pass

# Aquí instanciamos el SCHEMA FINAL
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    extensions=[
        AuditoriaExtension,
        QueryDepthLimiter(max_depth=5),
        MaxTokensLimiter(max_token_count=500),
    ]
)