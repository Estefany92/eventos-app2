from app import db

ESTADOS = ("pendiente", "confirmado", "realizado", "cancelado")


class Evento(db.Model):
    __tablename__ = "eventos"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    fecha = db.Column(db.DateTime, nullable=False, index=True)
    lugar = db.Column(db.String(200), nullable=False)
    notas = db.Column(db.Text)
    # pendiente -> confirmado -> realizado  (o cancelado)
    estado = db.Column(db.String(20), nullable=False, default="pendiente")
    cliente_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    cliente = db.relationship("User", back_populates="eventos")
    items = db.relationship("EventoProducto", back_populates="evento",
                            cascade="all, delete-orphan")
    fotos = db.relationship("FotoEvento", back_populates="evento",
                            cascade="all, delete-orphan", order_by="FotoEvento.id")

    @property
    def total(self):
        return sum(i.subtotal for i in self.items)

    @property
    def terminado(self):
        """Un evento está terminado solo cuando el admin lo marcó 'realizado'
        (y el controlador valida que su fecha ya pasó)."""
        return self.estado == "realizado"

    def puede_editar(self, user):
        if self.estado in ("realizado",):
            return False
        return user.es_admin or (self.cliente_id == user.id and self.estado == "pendiente")

    def puede_eliminar(self, user):
        if self.estado == "realizado":  # historial: alimenta fidelidad y galería
            return False
        return user.es_admin or (self.cliente_id == user.id and self.estado in ("pendiente", "cancelado"))


class EventoProducto(db.Model):
    """Detalle: guarda el precio al momento de reservar (histórico estable)."""
    __tablename__ = "evento_productos"
    id = db.Column(db.Integer, primary_key=True)
    evento_id = db.Column(db.Integer, db.ForeignKey("eventos.id"), nullable=False)
    producto_id = db.Column(db.Integer, db.ForeignKey("productos.id"), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False, default=1)
    precio_unitario = db.Column(db.Numeric(10, 2), nullable=False)

    evento = db.relationship("Evento", back_populates="items")
    producto = db.relationship("Producto", back_populates="items")

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario
