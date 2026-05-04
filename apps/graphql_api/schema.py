import strawberry
from strawberry.extensions import QueryDepthLimiter, MaxTokensLimiter
# from graphql_api.extensions import AuditoriaExtension
from apps.graphql_api.extensions import AuditoriaExtension
from django.conf import settings



# Importamos las clases Query y Mutation ya "armadas" desde el base_schema
from apps._shared.graphql.schema import Query, Mutation

# Capas de protección que se aplican a TODO el sistema automáticamente
extensiones_base = [
    # 1. Auditoría Profunda: Registra quién, cuándo y qué (Fase 6 de tu guía)
    AuditoriaExtension,
    
    # 2. Limitador de Profundidad: Evita ataques de denegación de servicio (DoS) 
    # por consultas recursivas infinitas.
    QueryDepthLimiter(max_depth=5),
    
    # 3. Limitador de Tokens: Evita que procesen consultas exageradamente grandes.
    MaxTokensLimiter(max_token_count=500),
]

# Creamos el esquema final
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    extensions=extensiones_base,
)