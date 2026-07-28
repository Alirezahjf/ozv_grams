from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from core.auth import not_banned
from core.models import Ticket
from core.forms import TicketForm, TicketReplyForm
from core.services.ticket_service import TicketService

tickets_bp = Blueprint("tickets", __name__)


@tickets_bp.route("/")
@login_required
@not_banned
def my_tickets():
    tickets = Ticket.query.filter_by(user_id=current_user.id) \
        .order_by(Ticket.updated_at.desc()).all()
    return render_template("tickets/my_tickets.html", tickets=tickets)


@tickets_bp.route("/new", methods=["GET", "POST"])
@login_required
@not_banned
def new_ticket():
    form = TicketForm()
    if form.validate_on_submit():
        form.sanitize()
        ticket = TicketService.create_ticket(
            user_id=current_user.id,
            subject=form.subject.data,
            body=form.body.data
        )
        flash(f"تیکت #{ticket.id} ایجاد شد.", "success")
        return redirect(url_for("tickets.ticket_detail", ticket_id=ticket.id))

    return render_template("tickets/new_ticket.html", form=form)


@tickets_bp.route("/<int:ticket_id>", methods=["GET", "POST"])
@login_required
@not_banned
def ticket_detail(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    if ticket.user_id != current_user.id and not current_user.is_admin:
        flash("دسترسی غیرمجاز.", "danger")
        return redirect(url_for("tickets.my_tickets"))

    form = TicketReplyForm()
    if form.validate_on_submit() and ticket.status != "closed":
        form.sanitize()
        TicketService.reply(
            ticket=ticket,
            sender_id=current_user.id,
            body=form.body.data,
            is_admin=current_user.is_admin
        )
        flash("پاسخ ارسال شد.", "success")
        return redirect(url_for("tickets.ticket_detail", ticket_id=ticket.id))

    messages = ticket.messages.all()
    return render_template("tickets/ticket_detail.html",
                           ticket=ticket, messages=messages, form=form)