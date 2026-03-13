"""
API RESTful con Flask - Tarea 1
Sistema de gestión de productos con autenticación JWT
"""
from flask import Flask, jsonify, request
from datetime import datetime, timedelta
import jwt
import functools
import uuid

app = Flask(__name__)

# ─── Configuración ────────────────────────────────────────────────────────────
app.config['SECRET_KEY'] = 'clave-secreta-super-segura-2024'
app.config['JWT_EXPIRATION_HOURS'] = 2

# ─── Base de datos simulada en memoria ────────────────────────────────────────
usuarios_db = {
    1: {"id": 1, "nombre": "Admin", "email": "admin@api.com",
        "password": "admin123", "rol": "admin"},
    2: {"id": 2, "nombre": "Juan Pérez", "email": "juan@api.com",
        "password": "juan123", "rol": "usuario"},
}

productos_db = {
    1: {"id": 1, "nombre": "Laptop HP", "precio": 12500.00,
        "categoria": "Electrónica", "stock": 10, "creado_en": "2024-01-10"},
    2: {"id": 2, "nombre": "Mouse Logitech", "precio": 350.00,
        "categoria": "Electrónica", "stock": 50, "creado_en": "2024-01-11"},
    3: {"id": 3, "nombre": "Silla Ejecutiva", "precio": 2800.00,
        "categoria": "Muebles", "stock": 5, "creado_en": "2024-01-12"},
}

next_producto_id = 4   # contador simple para IDs

# ─── CORS manual (sin flask-cors) ─────────────────────────────────────────────
@app.after_request
def agregar_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-API-Key'
    return response

@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def opciones_preflight(path):
    return jsonify({}), 200

# ─── Helpers ──────────────────────────────────────────────────────────────────
def respuesta_error(mensaje, codigo):
    return jsonify({
        "error": True,
        "mensaje": mensaje,
        "codigo": codigo,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }), codigo

def respuesta_ok(datos, mensaje="OK", codigo=200):
    return jsonify({
        "error": False,
        "mensaje": mensaje,
        "datos": datos,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }), codigo

# ─── Decorador JWT ────────────────────────────────────────────────────────────
def requiere_token(f):
    @functools.wraps(f)
    def decorador(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return respuesta_error("Token no proporcionado. Usa: Authorization: Bearer <token>", 401)
        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            request.usuario_actual = payload
        except jwt.ExpiredSignatureError:
            return respuesta_error("Token expirado. Inicia sesión nuevamente.", 401)
        except jwt.InvalidTokenError:
            return respuesta_error("Token inválido.", 401)
        return f(*args, **kwargs)
    return decorador

def requiere_admin(f):
    @functools.wraps(f)
    @requiere_token
    def decorador(*args, **kwargs):
        if request.usuario_actual.get('rol') != 'admin':
            return respuesta_error("Acceso denegado. Se requiere rol de administrador.", 403)
        return f(*args, **kwargs)
    return decorador

# ══════════════════════════════════════════════════════════════════════════════
#  ENDPOINTS DE AUTENTICACIÓN
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/auth/login', methods=['POST'])
def login():
    """
    POST /api/v1/auth/login
    Body: {"email": "...", "password": "..."}
    Devuelve un JWT válido por 2 horas.
    """
    datos = request.get_json()
    if not datos or 'email' not in datos or 'password' not in datos:
        return respuesta_error("Se requieren email y password en el body JSON.", 400)

    usuario = next((u for u in usuarios_db.values()
                    if u['email'] == datos['email'] and u['password'] == datos['password']), None)
    if not usuario:
        return respuesta_error("Credenciales incorrectas.", 401)

    payload = {
        'sub': usuario['id'],
        'nombre': usuario['nombre'],
        'email': usuario['email'],
        'rol': usuario['rol'],
        'iat': datetime.utcnow(),
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

    return respuesta_ok({
        "token": token,
        "tipo": "Bearer",
        "expira_en": f"{app.config['JWT_EXPIRATION_HOURS']} horas",
        "usuario": {"id": usuario['id'], "nombre": usuario['nombre'], "rol": usuario['rol']}
    }, "Login exitoso")


@app.route('/api/v1/auth/perfil', methods=['GET'])
@requiere_token
def perfil():
    """GET /api/v1/auth/perfil — Devuelve datos del usuario autenticado."""
    uid = request.usuario_actual['sub']
    usuario = usuarios_db.get(uid)
    if not usuario:
        return respuesta_error("Usuario no encontrado.", 404)
    datos = {k: v for k, v in usuario.items() if k != 'password'}
    return respuesta_ok(datos, "Perfil obtenido")


# ══════════════════════════════════════════════════════════════════════════════
#  ENDPOINTS DE PRODUCTOS (CRUD completo)
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/productos', methods=['GET'])
def listar_productos():
    """
    GET /api/v1/productos
    Query params opcionales: categoria, min_precio, max_precio, orden
    Devuelve la lista de productos (ruta pública).
    """
    productos = list(productos_db.values())

    # Filtros opcionales
    categoria = request.args.get('categoria')
    if categoria:
        productos = [p for p in productos if p['categoria'].lower() == categoria.lower()]

    min_precio = request.args.get('min_precio', type=float)
    if min_precio is not None:
        productos = [p for p in productos if p['precio'] >= min_precio]

    max_precio = request.args.get('max_precio', type=float)
    if max_precio is not None:
        productos = [p for p in productos if p['precio'] <= max_precio]

    orden = request.args.get('orden', 'id')
    if orden in ('precio', 'nombre', 'stock'):
        productos = sorted(productos, key=lambda p: p[orden])

    return respuesta_ok({
        "total": len(productos),
        "productos": productos
    })


@app.route('/api/v1/productos/<int:producto_id>', methods=['GET'])
def obtener_producto(producto_id):
    """GET /api/v1/productos/<id> — Devuelve un producto por ID."""
    producto = productos_db.get(producto_id)
    if not producto:
        return respuesta_error(f"Producto con ID {producto_id} no encontrado.", 404)
    return respuesta_ok(producto)


@app.route('/api/v1/productos', methods=['POST'])
@requiere_token
def crear_producto():
    """
    POST /api/v1/productos  (requiere JWT)
    Body: {"nombre":"...", "precio":..., "categoria":"...", "stock":...}
    """
    global next_producto_id
    datos = request.get_json()

    campos_requeridos = ['nombre', 'precio', 'categoria', 'stock']
    faltantes = [c for c in campos_requeridos if c not in datos]
    if faltantes:
        return respuesta_error(f"Campos requeridos faltantes: {', '.join(faltantes)}", 400)

    if not isinstance(datos['precio'], (int, float)) or datos['precio'] < 0:
        return respuesta_error("El precio debe ser un número positivo.", 422)
    if not isinstance(datos['stock'], int) or datos['stock'] < 0:
        return respuesta_error("El stock debe ser un entero positivo.", 422)

    nuevo = {
        "id": next_producto_id,
        "nombre": datos['nombre'].strip(),
        "precio": float(datos['precio']),
        "categoria": datos['categoria'].strip(),
        "stock": int(datos['stock']),
        "creado_en": datetime.utcnow().strftime("%Y-%m-%d")
    }
    productos_db[next_producto_id] = nuevo
    next_producto_id += 1

    return respuesta_ok(nuevo, "Producto creado exitosamente", 201)


@app.route('/api/v1/productos/<int:producto_id>', methods=['PUT'])
@requiere_token
def reemplazar_producto(producto_id):
    """
    PUT /api/v1/productos/<id>  — Reemplaza TODOS los campos del producto.
    Requiere JWT.
    """
    if producto_id not in productos_db:
        return respuesta_error(f"Producto con ID {producto_id} no encontrado.", 404)

    datos = request.get_json()
    campos_requeridos = ['nombre', 'precio', 'categoria', 'stock']
    faltantes = [c for c in campos_requeridos if c not in datos]
    if faltantes:
        return respuesta_error(f"PUT requiere todos los campos: {', '.join(faltantes)}", 400)

    productos_db[producto_id].update({
        "nombre": datos['nombre'].strip(),
        "precio": float(datos['precio']),
        "categoria": datos['categoria'].strip(),
        "stock": int(datos['stock']),
    })
    return respuesta_ok(productos_db[producto_id], "Producto reemplazado exitosamente")


@app.route('/api/v1/productos/<int:producto_id>', methods=['PATCH'])
@requiere_token
def actualizar_producto(producto_id):
    """
    PATCH /api/v1/productos/<id>  — Actualiza SOLO los campos enviados.
    Requiere JWT.
    """
    if producto_id not in productos_db:
        return respuesta_error(f"Producto con ID {producto_id} no encontrado.", 404)

    datos = request.get_json()
    campos_permitidos = {'nombre', 'precio', 'categoria', 'stock'}
    cambios = {k: v for k, v in datos.items() if k in campos_permitidos}

    if not cambios:
        return respuesta_error("No se enviaron campos válidos para actualizar.", 400)

    productos_db[producto_id].update(cambios)
    return respuesta_ok(productos_db[producto_id], "Producto actualizado exitosamente")


@app.route('/api/v1/productos/<int:producto_id>', methods=['DELETE'])
@requiere_admin
def eliminar_producto(producto_id):
    """
    DELETE /api/v1/productos/<id>  — Elimina el producto. Solo admins.
    Requiere JWT con rol=admin.
    """
    if producto_id not in productos_db:
        return respuesta_error(f"Producto con ID {producto_id} no encontrado.", 404)

    del productos_db[producto_id]
    return jsonify({
        "error": False,
        "mensaje": f"Producto {producto_id} eliminado correctamente.",
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }), 200


# ══════════════════════════════════════════════════════════════════════════════
#  ENDPOINT DE INFORMACIÓN / SALUD
# ══════════════════════════════════════════════════════════════════════════════

@app.route('/api/v1/health', methods=['GET'])
def health():
    """GET /api/v1/health — Verifica que la API está funcionando."""
    return respuesta_ok({
        "estado": "OK",
        "version": "1.0",
        "descripcion": "API RESTful de Productos con Flask",
        "endpoints": {
            "auth": [
                "POST /api/v1/auth/login",
                "GET  /api/v1/auth/perfil (JWT)"
            ],
            "productos": [
                "GET    /api/v1/productos",
                "GET    /api/v1/productos/<id>",
                "POST   /api/v1/productos (JWT)",
                "PUT    /api/v1/productos/<id> (JWT)",
                "PATCH  /api/v1/productos/<id> (JWT)",
                "DELETE /api/v1/productos/<id> (JWT admin)"
            ]
        }
    }, "API funcionando correctamente")


# ─── Manejo global de errores ──────────────────────────────────────────────────
@app.errorhandler(404)
def no_encontrado(e):
    return respuesta_error("Endpoint no encontrado. Verifica la URL.", 404)

@app.errorhandler(405)
def metodo_no_permitido(e):
    return respuesta_error("Método HTTP no permitido en este endpoint.", 405)

@app.errorhandler(500)
def error_interno(e):
    return respuesta_error("Error interno del servidor.", 500)


if __name__ == '__main__':
    print("\n🚀 API Flask iniciada en http://127.0.0.1:5000")
    print("📖 Endpoint de info: GET http://127.0.0.1:5000/api/v1/health")
    print("🔐 Login: POST http://127.0.0.1:5000/api/v1/auth/login")
    print("   Body: {\"email\": \"admin@api.com\", \"password\": \"admin123\"}\n")
    app.run(debug=True, port=5000)
