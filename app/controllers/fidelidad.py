from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import User
from app.services import fidelidad as svc
from app.utils.decorators import admin_required

bp = Blueprint("fidelidad", __name__)


@bp.route("/")
@login_required
def index():
    if current_user.es_admin:
        clientes = User.query.filter_by(rol="cliente").order_by(User.nombre).all()
        return render_template("fidelidad/admin.html", filas=[svc.tarjeta(c) for c in clientes])
    return render_template("fidelidad/tarjeta.html", t=svc.tarjeta(current_user), admin_view=False)


@bp.route("/cliente/<int:id>")
@admin_required
def ver_cliente(id):
    cliente = db.get_or_404(User, id)
    if cliente.rol != "cliente":
        flash("Ese usuario no es un cliente.", "warning")
        return redirect(url_for("fidelidad.index"))
    return render_template("fidelidad/tarjeta.html", t=svc.tarjeta(cliente), admin_view=True)


@bp.route("/canjear", methods=["POST"])
@admin_required
def canjear():
    cliente = db.get_or_404(User, request.form.get("cliente_id", type=int) or 0)
    ciclo = request.form.get("ciclo", type=int)
    nivel = request.form.get("nivel", type=int)
    try:
        if ciclo is None or nivel is None:
            raise ValueError("Datos incompletos.")
        svc.canjear(cliente, ciclo, nivel, current_user, request.form.get("nota"))
        flash("Premio canjeado correctamente.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    return redirect(url_for("fidelidad.ver_cliente", id=cliente.id))
