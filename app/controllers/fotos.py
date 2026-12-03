import os
import uuid
from flask import (Blueprint, request, redirect, url_for, flash, abort,
                   current_app, send_from_directory)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app import db
from app.models import Evento, FotoEvento
from app.utils.decorators import admin_required

bp = Blueprint("fotos", __name__)

MAX_BYTES = 10 * 1024 * 1024   # por foto
MAX_FOTOS = 60                 # por evento


def _tipo_imagen(data: bytes):
    """Detecta el tipo REAL por 'magic bytes' (no confía en la extensión enviada)."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


@bp.route("/<int:evento_id>/fotos", methods=["POST"])
@admin_required
def subir(evento_id):
    evento = db.get_or_404(Evento, evento_id)
    destino = redirect(url_for("eventos.detalle", id=evento.id))

    if not evento.terminado:
        flash("Solo se pueden subir fotos cuando el evento está marcado como realizado.", "danger")
        return destino
    archivos = [f for f in request.files.getlist("fotos") if f and f.filename]
    if not archivos:
        flash("Selecciona al menos una foto.", "danger")
        return destino
    if len(evento.fotos) + len(archivos) > MAX_FOTOS:
        flash(f"Máximo {MAX_FOTOS} fotos por evento.", "danger")
        return destino

    carpeta = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(carpeta, exist_ok=True)
    descripcion = request.form.get("descripcion", "").strip()[:200] or None
    guardadas, rechazadas = 0, []

    for f in archivos:
        data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            rechazadas.append(f"{f.filename} (supera 10 MB)")
            continue
        ext = _tipo_imagen(data)
        if not ext:
            rechazadas.append(f"{f.filename} (no es una imagen válida)")
            continue
        nombre = f"{uuid.uuid4().hex}.{ext}"
        with open(os.path.join(carpeta, nombre), "wb") as out:
            out.write(data)
        db.session.add(FotoEvento(
            evento_id=evento.id, archivo=nombre, descripcion=descripcion,
            nombre_original=(secure_filename(f.filename) or nombre)[:200],
            subida_por_id=current_user.id))
        guardadas += 1

    db.session.commit()
    if guardadas:
        flash(f"{guardadas} foto(s) subida(s).", "success")
    if rechazadas:
        flash("No se subieron: " + "; ".join(rechazadas), "warning")
    return destino


@bp.route("/<int:evento_id>/fotos/<int:foto_id>")
@login_required
def ver(evento_id, foto_id):
    foto = db.get_or_404(FotoEvento, foto_id)
    if foto.evento_id != evento_id:
        abort(404)
    if not (current_user.es_admin or foto.evento.cliente_id == current_user.id):
        abort(403)
    resp = send_from_directory(current_app.config["UPLOAD_FOLDER"], foto.archivo,
                               as_attachment=bool(request.args.get("descargar")),
                               download_name=foto.nombre_original)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Cache-Control"] = "private, max-age=3600"
    return resp


@bp.route("/<int:evento_id>/fotos/<int:foto_id>/eliminar", methods=["POST"])
@admin_required
def eliminar(evento_id, foto_id):
    foto = db.get_or_404(FotoEvento, foto_id)
    if foto.evento_id != evento_id:
        abort(404)
    ruta = os.path.join(current_app.config["UPLOAD_FOLDER"], foto.archivo)
    db.session.delete(foto)
    db.session.commit()
    try:
        os.remove(ruta)
    except OSError:
        pass
    flash("Foto eliminada.", "success")
    return redirect(url_for("eventos.detalle", id=evento_id))
