from datetime import datetime
from app import db


class CanjePremio(db.Model):
    """Registro de premios de fidelidad ya entregados (evita canjear dos veces)."""
    __tablename__ = "canjes_premio"
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    ciclo = db.Column(db.Integer, nullable=False)   # 0 = primera tarjeta, 1 = segunda...
    nivel = db.Column(db.Integer, nullable=False)   # 2, 4 o 5
    canjeado_en = db.Column(db.DateTime, default=datetime.now, nullable=False)
    canjeado_por_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    nota = db.Column(db.String(200))

    cliente = db.relationship("User", foreign_keys=[cliente_id])
    canjeado_por = db.relationship("User", foreign_keys=[canjeado_por_id])

    __table_args__ = (db.UniqueConstraint("cliente_id", "ciclo", "nivel", name="uq_canje"),)
