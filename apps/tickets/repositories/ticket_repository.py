from apps.tickets.models.ticket import Ticket

class TicketRepository:
    def listar(self):
        return Ticket.objects.order_by("-created_at")

    def crear(self, asunto: str):
        return Ticket.objects.create(asunto=asunto)
