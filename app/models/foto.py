from datetime import datetime
from app import db


class FotoEvento(db.Model):
    __tablename__ = "fotos_evento"
    id = db.Column(db.Integer, primary_key=True)
    evento_id = db.Column(db.Integer, db.ForeignKey("eventos.id"), nullable=False, index=True)
    archivo = db.Column(db.String(100), unique=True, nullable=False)  # nombre en disco (uuid)
    nombre_original = db.Column(db.String(200), nullable=False)
    descripcion = db.Column(db.String(200))
    subida_en = db.Column(db.DateTime, default=datetime.now, nullable=False)
    subida_por_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    evento = db.relationship("Evento", back_populates="fotos")
    subida_por = db.relationship("User")
