import strawberry
from typing import List
from apps.tickets.services.ticket_service import TicketService
from .types import TicketType

@strawberry.type
class TicketQueries:
    @strawberry.field
    def tickets(self) -> List[TicketType]:
        return TicketService().listar()

@strawberry.type
class Query(TicketQueries):
    pass
