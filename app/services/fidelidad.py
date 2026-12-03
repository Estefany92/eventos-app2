"""Lógica de negocio de la tarjeta de fidelidad (separada de los controladores)."""
from sqlalchemy.exc import IntegrityError
from app import db
from app.models import Evento, CanjePremio

META = 5  # sellos por tarjeta; al completarla se inicia una nueva

PREMIOS = {
    2: {"nivel": 2, "icono": "⏱️", "titulo": "+15 min de maquinaria",
        "detalle": "15 minutos extra de maquinaria consumible."},
    4: {"nivel": 4, "icono": "🎛️", "titulo": "+30 min de maquinaria",
        "detalle": "30 minutos extra de cualquier maquinaria."},
    5: {"nivel": 5, "icono": "🫧", "titulo": "30 min gratis + show de burbujas",
        "detalle": "30 minutos gratis y un show de burbujas."},
}


def eventos_realizados(cliente_id):
    return (Evento.query.filter_by(cliente_id=cliente_id, estado="realizado")
            .order_by(Evento.fecha, Evento.id).all())


def tarjeta(cliente):
    """Calcula el estado de la tarjeta de un cliente.

    Cada evento 'realizado' = 1 sello. Cada 5 sellos se completa una tarjeta y
    empieza otra; los premios no canjeados de tarjetas anteriores se conservan.
    """
    eventos = eventos_realizados(cliente.id)
    n = len(eventos)
    idx = (n - 1) // META if n else 0          # tarjeta actual (0-based)
    sellos = n - idx * META                    # sellos en la tarjeta actual (0..5)

    canjes = {(c.ciclo, c.nivel): c
              for c in CanjePremio.query.filter_by(cliente_id=cliente.id).all()}

    pendientes = []
    for ciclo in range(idx + 1):
        alcanzados = sellos if ciclo == idx else META
        for nivel, premio in PREMIOS.items():
            if alcanzados >= nivel and (ciclo, nivel) not in canjes:
                pendientes.append({**premio, "ciclo": ciclo})

    stamps = []
    for i in range(1, META + 1):
        premio = PREMIOS.get(i)
        estado = None
        if premio:
            if (idx, i) in canjes:
                estado = "canjeado"
            elif sellos >= i:
                estado = "disponible"
            else:
                estado = "bloqueado"
        pos = idx * META + i - 1
        stamps.append({"n": i, "evento": eventos[pos] if pos < n else None,
                       "premio": premio, "estado": estado})

    return {
        "cliente": cliente, "total": n, "ciclo": idx + 1, "ciclo_idx": idx,
        "sellos": sellos, "faltan": META - sellos, "completa": n > 0 and sellos == META,
        "stamps": stamps, "pendientes": pendientes, "meta": META,
        "canjes": sorted(canjes.values(), key=lambda c: c.canjeado_en, reverse=True),
    }


def canjear(cliente, ciclo, nivel, admin, nota=None):
    """Marca un premio como entregado. Lanza ValueError si no corresponde."""
    t = tarjeta(cliente)
    if not any(p["ciclo"] == ciclo and p["nivel"] == nivel for p in t["pendientes"]):
        raise ValueError("Ese premio no está disponible para canjear.")
    db.session.add(CanjePremio(cliente_id=cliente.id, ciclo=ciclo, nivel=nivel,
                               canjeado_por_id=admin.id, nota=(nota or "")[:200] or None))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise ValueError("Ese premio ya fue canjeado.")
