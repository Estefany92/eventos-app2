from datetime import datetime
from flask import Blueprint, render_template, redirect, url_for
from flask_login import login_required, current_user
from app.models import Evento, Producto
from app.services.fidelidad import tarjeta

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@bp.route("/dashboard")
@login_required
def dashboard():
    q = Evento.query.filter(Evento.fecha >= datetime.now(),
                            Evento.estado.in_(("pendiente", "confirmado")))
    if not current_user.es_admin:
        q = q.filter_by(cliente_id=current_user.id)
    proximos = q.order_by(Evento.fecha).limit(5).all()
    por_cerrar = 0
    if current_user.es_admin:  # eventos ya pasados que aún no se marcan como realizados
        por_cerrar = Evento.query.filter(Evento.fecha < datetime.now(),
                                         Evento.estado.in_(("pendiente", "confirmado"))).count()
    return render_template(
        "dashboard.html", proximos=proximos, por_cerrar=por_cerrar,
        total_productos=Producto.query.filter_by(activo=True).count(),
        t=None if current_user.es_admin else tarjeta(current_user))
