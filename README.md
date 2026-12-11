#  Gestión de Eventos — Flask + MVC + CRUD + Login

Aplicación web para una empresa de eventos: permite **agendar eventos** en una fecha y asociarles
**productos/servicios** (con precio y cantidad) que viven en la base de datos.
Incluye autenticación y **dos roles**: `admin` y `cliente`.

## Características

| Módulo | Administrador | Cliente |
|---|---|---|
| Login / Logout | ✅ | ✅ |
| Registro de cuenta | — | ✅ (rol `cliente` automático) |
| Productos y servicios (CRUD) | ✅ crear, ver, editar, eliminar | 👁 solo ver activos |
| Eventos (CRUD) | ✅ todos los eventos, asignar cliente, cambiar estado | ✅ solo los suyos |
| Total del evento | ✅ | ✅ |
| Cambiar estado del evento (`pendiente → confirmado → realizado / cancelado`) | ✅ | — |
| Galería de fotos del evento | ✅ sube y elimina | 👁 solo ve y descarga **las suyas** |
| Tarjeta de fidelidad | ✅ ve a todos y **canjea** premios | 👁 ve su tarjeta interactiva |



| Sellos | Premio |
|---|---|
| 2 | 15 min extra de maquinaria consumible |
| 4 | 30 min extra de cualquier maquinaria |
| 5 | 30 min gratis + show de burbujas |



## Arquitectura (MVC)

```
eventos_app/
├── app/
│   ├── __init__.py          # Application factory (create_app)
│   ├── cli.py               # Comando `flask seed [--demo]`
│   ├── models/              # M — User, Producto, Evento, EventoProducto, FotoEvento, CanjePremio
│   ├── controllers/         # C — Blueprints: auth, main, productos, eventos, fotos, fidelidad
│   ├── services/fidelidad.py# Lógica de negocio de la tarjeta (fuera de los controladores)
│   ├── views/               # V — Plantillas Jinja2 (base, auth/, productos/, eventos/, fidelidad/)
│   ├── static/css/
│   └── utils/decorators.py  # @admin_required
├── tests/                   # pytest
├── config.py
├── run.py
└── requirements.txt
```



