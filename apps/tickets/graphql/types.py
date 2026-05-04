import strawberry
from datetime import datetime

@strawberry.type
class TicketType:
    id: strawberry.ID
    asunto: str
    estado: str
    created_at: datetime
