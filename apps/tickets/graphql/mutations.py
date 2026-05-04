import strawberry
from apps.tickets.services.ticket_service import TicketService
from .inputs import CrearTicketInput
from .types import TicketType

@strawberry.type
class TicketMutations:
    @strawberry.mutation
    def crear_ticket(self, input: CrearTicketInput) -> TicketType:
        return TicketService().crear(input)

@strawberry.type
class Mutation(TicketMutations):
    pass
