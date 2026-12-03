# 🎉 Gestión de Eventos — Flask + MVC + CRUD + Login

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
| 📸 Galería de fotos del evento | ✅ sube y elimina | 👁 solo ve y descarga **las suyas** |
| ⭐ Tarjeta de fidelidad | ✅ ve a todos y **canjea** premios | 👁 ve su tarjeta interactiva |

- **Productos**: tipo `unidad` (se cobra por cantidad) o `servicio`, con precio.
- **Eventos**: nombre, fecha y hora, lugar, notas, estado (`pendiente` / `confirmado` / `cancelado`).
- El precio se **congela** en el detalle del evento (si el catálogo cambia, los eventos pasados no se alteran).
- Un producto ya usado en eventos no se borra: se **desactiva**.

## Reglas de negocio

**Ciclo de vida del evento**

- Un cliente solo puede **editar** su evento si está `pendiente`, y **eliminar** si está `pendiente` o `cancelado`.
- No se pueden agendar eventos en el pasado.
- Solo el admin cambia el estado. Para pasar a **`realizado`** el sistema valida que la **fecha ya haya pasado** y que el evento no esté cancelado.
- Un evento `realizado` es historial: no se edita ni se elimina, y no puede revertirse si ya tiene fotos o si el cliente ya canjeó premios.

**Fotos**

- Solo el **administrador** sube fotos, y solo a eventos `realizado`.
- Se valida el **contenido real** del archivo (JPG/PNG/WEBP/GIF por *magic bytes*), máx. 10 MB c/u y 60 por evento.
- Se guardan con nombre aleatorio (UUID) **fuera de `/static`** (`instance/uploads`) y se sirven con control de acceso: solo el admin y el **dueño del evento**.

**Tarjeta de fidelidad** (`app/services/fidelidad.py`)

- Cada evento `realizado` = 1 sello. La tarjeta tiene 5 sellos; al completarla se inicia otra.

| Sellos | Premio |
|---|---|
| 2 | 15 min extra de maquinaria consumible |
| 4 | 30 min extra de cualquier maquinaria |
| 5 | 30 min gratis + show de burbujas |

- El admin marca cada premio como **canjeado** (queda registrado quién y cuándo; no se puede canjear dos veces).
  Los premios no canjeados de tarjetas anteriores se conservan.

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

Modelo de datos:

```
users 1───* eventos 1───* evento_productos *───1 productos
                  eventos 1───* fotos_evento
users 1───* canjes_premio
```

## Seguridad / Login

- Todas las rutas (excepto `/login` y `/registro`) usan `@login_required`; sin sesión → redirección a `/login?next=...`.
- Rutas de administración usan `@admin_required` → `403` si el rol es cliente.
- **Contraseñas**: se guardan **hasheadas con sal** (`werkzeug.security`, scrypt/PBKDF2).
  > Se evita MD5 deliberadamente: es rápido y vulnerable a ataques de diccionario/rainbow tables.
  > El requisito de "encriptación" se cumple con un hash robusto; la contraseña nunca se guarda en claro.
- **CSRF** en todos los formularios (Flask-WTF) y logout por `POST`.
- Protección contra *open redirect* en el parámetro `next`.

## Instalación y ejecución

```bash
git clone <URL-DEL-REPO> && cd eventos_app
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

flask --app run seed --demo      # admin + productos + cliente demo con 3 eventos realizados
flask --app run run --debug      # http://127.0.0.1:5000
```

**Usuarios de prueba:** `admin` / `Admin123!` y (con `--demo`) `cliente` / `Cliente123!`. Cámbialos en producción.
Los clientes se registran desde `/registro`.

Variables de entorno opcionales: `SECRET_KEY`, `DATABASE_URL` (p. ej. PostgreSQL).

## Pruebas

```bash
pytest -q
```
24 pruebas: URLs protegidas, login, hash de contraseña, permisos por rol, CRUD, transiciones de estado,
subida de fotos (tipos inválidos, tamaño, acceso entre clientes), niveles de la tarjeta de fidelidad y canje único.

## Flujo de Git recomendado

```
main      → versión estable
develop   → integración
feature/* → una rama por funcionalidad (feature/crud-productos, feature/login...)
```
Commits con prefijos: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`.

## Hoja de ruta (para escalar)

1. Migraciones con **Flask-Migrate/Alembic** y PostgreSQL.
2. Validación de **disponibilidad** (evitar choques de fecha/lugar/stock de unidades).
3. Capa `services/` para mover lógica de negocio fuera de los controladores.
4. CRUD de usuarios para el admin y recuperación de contraseña.
5. Formularios con Flask-WTF, paginación, búsqueda y calendario visual (FullCalendar).
6. API REST (`/api/v1`) para app móvil, y despliegue con Gunicorn + Docker.
