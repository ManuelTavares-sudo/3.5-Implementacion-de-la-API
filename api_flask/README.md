# API RESTful con Flask — Tarea 1

## Instalación y ejecución

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Ejecutar la API
python app.py

# La API estará disponible en: http://127.0.0.1:5000
```

## Usuarios de prueba

| Email | Password | Rol |
|-------|----------|-----|
| admin@api.com | admin123 | admin |
| juan@api.com | juan123 | usuario |

---

## Endpoints disponibles

### Información
```
GET  /api/v1/health
```

### Autenticación
```
POST /api/v1/auth/login     — Obtener JWT
GET  /api/v1/auth/perfil    — Ver perfil (requiere JWT)
```

### Productos (CRUD)
```
GET    /api/v1/productos              — Listar (público)
GET    /api/v1/productos/<id>         — Obtener uno (público)
POST   /api/v1/productos              — Crear (requiere JWT)
PUT    /api/v1/productos/<id>         — Reemplazar (requiere JWT)
PATCH  /api/v1/productos/<id>         — Actualizar parcial (requiere JWT)
DELETE /api/v1/productos/<id>         — Eliminar (requiere JWT admin)
```

---

## Ejemplos con curl

### 1. Verificar que la API está activa
```bash
curl http://127.0.0.1:5000/api/v1/health
```

### 2. Login (obtener token JWT)
```bash
curl -X POST http://127.0.0.1:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@api.com", "password": "admin123"}'
```
**Guarda el token** de la respuesta para usarlo en los siguientes requests.

### 3. Listar todos los productos
```bash
curl http://127.0.0.1:5000/api/v1/productos
```

### 4. Filtrar productos por categoría
```bash
curl "http://127.0.0.1:5000/api/v1/productos?categoria=Electronica"
```

### 5. Obtener un producto por ID
```bash
curl http://127.0.0.1:5000/api/v1/productos/1
```

### 6. Crear un nuevo producto (requiere token)
```bash
curl -X POST http://127.0.0.1:5000/api/v1/productos \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -d '{"nombre": "Teclado Mecánico", "precio": 950.00, "categoria": "Electrónica", "stock": 20}'
```

### 7. Actualizar parcialmente un producto (PATCH)
```bash
curl -X PATCH http://127.0.0.1:5000/api/v1/productos/1 \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TU_TOKEN_AQUI" \
  -d '{"precio": 11999.99}'
```

### 8. Eliminar un producto (solo admin)
```bash
curl -X DELETE http://127.0.0.1:5000/api/v1/productos/1 \
  -H "Authorization: Bearer TU_TOKEN_AQUI"
```

---

## Estructura del proyecto

```
api_flask/
├── app.py            ← Código principal de la API
├── requirements.txt  ← Dependencias
└── README.md         ← Este archivo
```

## Estructura de respuestas

### Respuesta exitosa
```json
{
  "error": false,
  "mensaje": "OK",
  "datos": { ... },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Respuesta de error
```json
{
  "error": true,
  "mensaje": "Descripción del error",
  "codigo": 404,
  "timestamp": "2024-01-15T10:30:00Z"
}
```
