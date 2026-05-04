from apps.tickets.repositories.ticket_repository import TicketRepository

class TicketService:
    def __init__(self) -> None:
        self.repo = TicketRepository()

    def listar(self):
        return self.repo.listar()

    def crear(self, input_data):
        return self.repo.crear(asunto=input_data.asunto)
