from core import db
from core.models import Ticket, TicketMessage


class TicketService:

    @staticmethod
    def create_ticket(user_id: int, subject: str, body: str) -> Ticket:
        ticket = Ticket(user_id=user_id, subject=subject)
        db.session.add(ticket)
        db.session.flush()

        msg = TicketMessage(
            ticket_id=ticket.id,
            sender_id=user_id,
            is_admin=False,
            body=body
        )
        db.session.add(msg)
        db.session.commit()
        return ticket

    @staticmethod
    def reply(ticket: Ticket, sender_id: int, body: str, is_admin: bool = False):
        msg = TicketMessage(
            ticket_id=ticket.id,
            sender_id=sender_id,
            is_admin=is_admin,
            body=body
        )
        db.session.add(msg)

        if is_admin:
            ticket.status = "answered"
        else:
            ticket.status = "open"

        db.session.commit()
        return msg

    @staticmethod
    def close_ticket(ticket: Ticket):
        ticket.status = "closed"
        db.session.commit()