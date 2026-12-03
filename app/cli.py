from datetime import datetime, timedelta
import click
from app import db
from app.models import User, Producto, Evento, EventoProducto


def register_cli(app):
    @app.cli.command("seed")
    @click.option("--demo", is_flag=True, help="Crea además un cliente con 3 eventos realizados.")
    def seed(demo):
        """Crea un admin y productos de ejemplo: flask --app run seed [--demo]"""
        if not User.query.filter_by(username="admin").first():
            admin = User(username="admin", nombre="Administrador", rol="admin")
            admin.set_password("Admin123!")
            db.session.add(admin)
        if Producto.query.count() == 0:
            db.session.add_all([
                Producto(nombre="Sillas tiffany", tipo="unidad", precio=2.50, descripcion="Alquiler por unidad"),
                Producto(nombre="Mesas redondas", tipo="unidad", precio=8.00, descripcion="Mesa para 8 personas"),
                Producto(nombre="Servicio de catering", tipo="servicio", precio=15.00, descripcion="Precio por persona"),
                Producto(nombre="DJ y sonido", tipo="servicio", precio=350.00, descripcion="Hasta 5 horas"),
                Producto(nombre="Decoración floral", tipo="servicio", precio=500.00, descripcion="Paquete básico"),
            ])
        db.session.commit()
        if demo and not User.query.filter_by(username="cliente").first():
            cli = User(username="cliente", nombre="Cliente Demo", rol="cliente")
            cli.set_password("Cliente123!")
            db.session.add(cli)
            db.session.flush()
            prod = Producto.query.first()
            for i, nombre in enumerate(["Cumpleaños de Sofía", "Baby shower", "Aniversario"]):
                ev = Evento(nombre=nombre, lugar="Quito", cliente_id=cli.id, estado="realizado",
                            fecha=datetime.now() - timedelta(days=90 - i * 30))
                ev.items.append(EventoProducto(producto=prod, cantidad=20, precio_unitario=prod.precio))
                db.session.add(ev)
            db.session.commit()
            click.echo("Demo: cliente / Cliente123! (3 eventos realizados)")
        click.echo("Seed listo. Admin: admin / Admin123!")
