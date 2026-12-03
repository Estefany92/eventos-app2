import io
import os
from datetime import datetime, timedelta

from app import db
from app.models import User, Evento, EventoProducto, Producto, FotoEvento, CanjePremio
from app.services import fidelidad as svc

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


def login(client, u, p):
    return client.post("/login", data={"username": u, "password": p}, follow_redirects=True)


def uid(app, username):
    with app.app_context():
        return User.query.filter_by(username=username).first().id


def make_evento(app, username, estado="realizado", dias=-10, nombre="Evento"):
    with app.app_context():
        cli = User.query.filter_by(username=username).first()
        ev = Evento(nombre=nombre, lugar="Quito", cliente_id=cli.id, estado=estado,
                    fecha=datetime.now() + timedelta(days=dias))
        p = Producto.query.first()
        ev.items.append(EventoProducto(producto=p, cantidad=1, precio_unitario=p.precio))
        db.session.add(ev); db.session.commit()
        return ev.id


def subir(client, evento_id, contenido=PNG, nombre="foto.png"):
    return client.post(f"/eventos/{evento_id}/fotos",
                       data={"fotos": (io.BytesIO(contenido), nombre), "descripcion": "Brindis"},
                       follow_redirects=True)


# ---------------- FIDELIDAD ----------------
def test_tarjeta_niveles(app):
    ana = uid(app, "ana")
    esperado = {0: (0, 1, []), 1: (1, 1, []), 2: (2, 1, [2]), 4: (4, 1, [2, 4]),
                5: (5, 1, [2, 4, 5]), 6: (1, 2, [2, 4, 5]), 7: (2, 2, [2, 4, 5, 2])}
    with app.app_context():
        user = db.session.get(User, ana)
        creados = 0
        for n, (sellos, ciclo, niveles) in esperado.items():
            for i in range(creados, n):
                db.session.add(Evento(nombre=f"E{i}", lugar="x", cliente_id=ana, estado="realizado",
                                      fecha=datetime.now() - timedelta(days=100 - i)))
            db.session.commit(); creados = n
            t = svc.tarjeta(user)
            assert (t["sellos"], t["ciclo"]) == (sellos, ciclo), f"n={n}"
            assert [p["nivel"] for p in t["pendientes"]] == niveles, f"n={n}"
        assert svc.tarjeta(user)["completa"] is False


def test_solo_cuentan_eventos_realizados(app):
    make_evento(app, "ana", "pendiente", dias=5)
    make_evento(app, "ana", "cancelado", dias=-5)
    make_evento(app, "ana", "realizado", dias=-5)
    with app.app_context():
        assert svc.tarjeta(User.query.filter_by(username="ana").first())["total"] == 1


def test_canje_una_sola_vez_y_solo_admin(app, client):
    for i in range(2):
        make_evento(app, "ana", dias=-10 - i)
    ana = uid(app, "ana")
    datos = {"cliente_id": ana, "ciclo": 0, "nivel": 2}

    login(client, "ana", "ana12345")
    assert client.post("/fidelidad/canjear", data=datos).status_code == 403   # cliente no puede
    client.post("/logout")

    login(client, "admin", "Admin123!")
    assert b"canjeado correctamente" in client.post("/fidelidad/canjear", data=datos, follow_redirects=True).data
    assert b"no est" in client.post("/fidelidad/canjear", data=datos, follow_redirects=True).data       # 2do intento
    assert b"no est" in client.post("/fidelidad/canjear", data={**datos, "nivel": 4}, follow_redirects=True).data  # no ganado
    with app.app_context():
        assert CanjePremio.query.count() == 1


def test_paginas_fidelidad_renderizan(app, client):
    for i in range(5):
        make_evento(app, "ana", dias=-10 - i, nombre=f"<script>x{i}</script>")
    login(client, "ana", "ana12345")
    r = client.get("/fidelidad/")
    assert r.status_code == 200 and b"Tarjeta" in r.data and b"completa" in r.data
    assert b"<script>x0" not in r.data                       # nombres escapados
    assert client.get(f"/fidelidad/cliente/{uid(app, 'beto')}").status_code == 403
    client.post("/logout")
    login(client, "admin", "Admin123!")
    assert client.get("/fidelidad/").status_code == 200
    assert client.get(f"/fidelidad/cliente/{uid(app, 'ana')}").status_code == 200
    assert client.get("/dashboard").status_code == 200


# ---------------- ESTADOS ----------------
def test_realizado_requiere_fecha_pasada(app, client):
    futuro = make_evento(app, "ana", "confirmado", dias=5)
    pasado = make_evento(app, "ana", "confirmado", dias=-1)
    cancelado = make_evento(app, "ana", "cancelado", dias=-1)
    login(client, "admin", "Admin123!")
    assert b"a\xc3\xban no ha ocurrido" in client.post(f"/eventos/{futuro}/estado", data={"estado": "realizado"}, follow_redirects=True).data
    assert b"cancelado no puede" in client.post(f"/eventos/{cancelado}/estado", data={"estado": "realizado"}, follow_redirects=True).data
    assert b"actualizado a" in client.post(f"/eventos/{pasado}/estado", data={"estado": "realizado"}, follow_redirects=True).data
    with app.app_context():
        assert db.session.get(Evento, pasado).estado == "realizado"
        assert db.session.get(Evento, futuro).estado == "confirmado"


def test_cliente_no_cambia_estado_ni_edita_no_pendientes(app, client):
    ev = make_evento(app, "ana", "confirmado", dias=5)
    login(client, "ana", "ana12345")
    assert client.post(f"/eventos/{ev}/estado", data={"estado": "realizado"}).status_code == 403
    assert b"ya no se puede modificar" in client.get(f"/eventos/{ev}/editar", follow_redirects=True).data
    assert b"no se puede eliminar" in client.post(f"/eventos/{ev}/eliminar", follow_redirects=True).data


def test_no_se_agenda_en_el_pasado(app, client):
    login(client, "ana", "ana12345")
    r = client.post("/eventos/nuevo", data={"nombre": "X", "lugar": "Y", "fecha": "2000-01-01T10:00",
                                            "cantidad_1": "1"}, follow_redirects=True)
    assert b"en el pasado" in r.data


def test_evento_realizado_no_se_elimina_ni_edita(app, client):
    ev = make_evento(app, "ana", "realizado")
    login(client, "admin", "Admin123!")
    assert b"son historial" in client.post(f"/eventos/{ev}/eliminar", follow_redirects=True).data
    assert b"ya no se puede modificar" in client.get(f"/eventos/{ev}/editar", follow_redirects=True).data


# ---------------- FOTOS ----------------
def test_fotos_solo_si_evento_terminado(app, client):
    ev = make_evento(app, "ana", "confirmado", dias=-1)
    login(client, "admin", "Admin123!")
    assert b"marcado como realizado" in subir(client, ev).data
    with app.app_context():
        assert FotoEvento.query.count() == 0


def test_admin_sube_y_cliente_ve_sus_fotos(app, client):
    ev = make_evento(app, "ana", "realizado")
    login(client, "admin", "Admin123!")
    assert b"1 foto(s) subida(s)" in subir(client, ev).data
    with app.app_context():
        foto = FotoEvento.query.one()
        fid, archivo = foto.id, foto.archivo
        assert os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], archivo))
    client.post("/logout")

    login(client, "ana", "ana12345")                       # dueña: ve galería e imagen
    assert b"Brindis" in client.get(f"/eventos/{ev}").data
    r = client.get(f"/eventos/{ev}/fotos/{fid}")
    assert r.status_code == 200 and r.mimetype == "image/png" and r.data == PNG
    assert client.get(f"/eventos/{ev}/fotos/{fid}?descargar=1").headers["Content-Disposition"].startswith("attachment")
    assert subir(client, ev).status_code == 403            # cliente NO sube
    assert client.post(f"/eventos/{ev}/fotos/{fid}/eliminar").status_code == 403
    client.post("/logout")

    login(client, "beto", "beto1234")                      # otro cliente: bloqueado
    assert client.get(f"/eventos/{ev}/fotos/{fid}").status_code == 403
    assert client.get(f"/eventos/{ev}").status_code == 403
    client.post("/logout")
    assert client.get(f"/eventos/{ev}/fotos/{fid}").status_code == 302   # sin sesión → login


def test_archivos_invalidos_rechazados(app, client):
    ev = make_evento(app, "ana", "realizado")
    login(client, "admin", "Admin123!")
    assert b"no es una imagen" in subir(client, ev, b"<?php evil ?>", "shell.jpg").data
    assert b"no es una imagen" in subir(client, ev, b"hola", "nota.txt").data
    assert b"supera 10 MB" in subir(client, ev, PNG + b"0" * (10 * 1024 * 1024), "grande.png").data
    with app.app_context():
        assert FotoEvento.query.count() == 0
        assert os.listdir(app.config["UPLOAD_FOLDER"]) == []


def test_eliminar_foto_borra_archivo_y_bloquea_reversion(app, client):
    ev = make_evento(app, "ana", "realizado")
    login(client, "admin", "Admin123!")
    subir(client, ev)
    assert b"tiene fotos" in client.post(f"/eventos/{ev}/estado", data={"estado": "confirmado"}, follow_redirects=True).data
    with app.app_context():
        foto = FotoEvento.query.one(); fid, archivo = foto.id, foto.archivo
    client.post(f"/eventos/{ev}/fotos/{fid}/eliminar")
    with app.app_context():
        assert FotoEvento.query.count() == 0
        assert not os.path.exists(os.path.join(app.config["UPLOAD_FOLDER"], archivo))
    assert b"actualizado a" in client.post(f"/eventos/{ev}/estado", data={"estado": "confirmado"}, follow_redirects=True).data


def test_listado_y_filtros_renderizan(app, client):
    make_evento(app, "ana", "realizado"); make_evento(app, "ana", "pendiente", dias=3)
    login(client, "admin", "Admin123!")
    assert client.get("/eventos/").status_code == 200
    r = client.get("/eventos/?estado=realizado")
    assert r.status_code == 200 and r.data.count(b"badge bg-success") >= 1


def test_seed_demo(app):
    r = app.test_cli_runner().invoke(args=["seed", "--demo"])
    assert "Seed listo" in r.output
    with app.app_context():
        cli = User.query.filter_by(username="cliente").first()
        assert svc.tarjeta(cli)["total"] == 3
