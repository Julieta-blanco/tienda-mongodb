import os
import json
from pymongo import MongoClient

from bson import json_util


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]


def imprimir_resultado(titulo, objetivo, esperado, cursor, limite=5):
    print(f"\n--- {titulo} ---")
    print(f"Objetivo: {objetivo}")
    print(f"Esperado: {esperado}")
    resultados = list(cursor)
    print(f"Total obtenidos: {len(resultados)}")
    for doc in resultados[:limite]:
        print(json.dumps(doc, indent=2, default=json_util.default, ensure_ascii=False))
    if len(resultados) > limite:
        print(f"... (mostrando {limite} de {len(resultados)} resultados)")

# 1. Filtro con comparación (1)
c1 = db.productos.find({"precio": {"$gt": 500000}}, {"nombre": 1, "precio": 1, "_id": 0})
imprimir_resultado("1. Productos caros (> $500.000)", "Filtrar catálogo por umbral de precio alto.", "Lista de artículos premium.", c1)

# 2. Filtro con comparación (2)
c2 = db.productos.find({"activo": True, "stock": {"$lt": 10}}, {"nombre": 1, "stock": 1, "_id": 0})
imprimir_resultado("2. Productos a reponer", "Detectar artículos con bajo stock.", "Lista de productos que requieren compra al proveedor.", c2)

# 3. Operadores lógicos
c3 = db.productos.find({
    "$and": [
        {"activo": True},
        {"stock": {"$gt": 0}},
        {"$or": [{"categoria": "Notebooks"}, {"categoria": "Celulares"}]}
    ]
}, {"nombre": 1, "categoria": 1, "stock": 1, "_id": 0})
imprimir_resultado("3. Lógicos (Tecnología en stock)", "Filtrar artículos principales disponibles.", "Lista de Notebooks y Celulares con stock positivo.", c3)

# 4. Atributo anidado
c4 = db.productos.find({"especificaciones.ram_gb": {"$gte": 16}}, {"nombre": 1, "especificaciones.ram_gb": 1, "_id": 0})
imprimir_resultado("4. Atributo anidado (RAM)", "Buscar equipos por especificación técnica.", "Equipos de alta gama con 16GB o más de RAM.", c4)

# 5. Arreglo
c5 = db.productos.find({"etiquetas": "oferta"}, {"nombre": 1, "etiquetas": 1, "_id": 0})
imprimir_resultado("5. Arreglo (Etiqueta 'oferta')", "Filtrar por tag promocional.", "Artículos en descuento.", c5)

# 6. Proyección, orden y límite
c6 = db.productos.find({}, {"nombre": 1, "precio": 1, "_id": 0}).sort("precio", -1).limit(5)
imprimir_resultado("6. Top 5 más caros", "Ordenar catálogo por precio descendente.", "Los 5 artículos de mayor valor.", c6)

# 7. Aggregate (1): Productos más vendidos
pipeline_7 = [
    {"$match": {"estado": {"$ne": "cancelado"}}},
    {"$unwind": "$items"},
    {"$group": {
        "_id": "$items.sku",
        "nombre": {"$first": "$items.nombre"},
        "total_vendido": {"$sum": "$items.cantidad"}
    }},
    {"$sort": {"total_vendido": -1}},
    {"$limit": 5}
]
c7 = db.pedidos.aggregate(pipeline_7)
imprimir_resultado("7. Productos más vendidos", "Identificar los artículos de mayor rotación.", "Top 5 de IDs de productos más demandados.", c7)

# 8. Aggregate (2): Ventas por categoría
pipeline_8 = [
    {"$match": {"estado": {"$ne": "cancelado"}}},
    {"$unwind": "$items"},
    {"$lookup": {
        "from": "productos",
        "localField": "items.producto_id",
        "foreignField": "_id",
        "as": "datos_producto"
    }},
    {"$unwind": "$datos_producto"},
    {"$group": {
        "_id": "$datos_producto.categoria",
        "total_vendido": {"$sum": "$items.subtotal"}
    }},
    {"$sort": {"total_vendido": -1}}
]
c8 = db.pedidos.aggregate(pipeline_8)
imprimir_resultado("8. Ventas por categoría", "Analizar ingresos cruzando colecciones.", "Ranking de facturación agrupado por categoría.", c8)

# 9. Agrupamiento con estadísticas: Ventas por mes
pipeline_9 = [
    {"$match": {"estado": {"$ne": "cancelado"}}},
    {"$group": {
        "_id": {
            "$dateToString": {
                "format": "%Y-%m",
                "date": "$fecha",
                "timezone": "America/Argentina/Cordoba"
            }
        },
        "cantidad_pedidos": {"$sum": 1},
        "ingreso_total": {"$sum": "$total"},
        "promedio": {"$avg": "$total"},
        "minimo": {"$min": "$total"},
        "maximo": {"$max": "$total"}
    }},
    {"$sort": {"_id": 1}}
]
c9 = db.pedidos.aggregate(pipeline_9)
imprimir_resultado("9. Estadísticas mensuales", "Agrupar facturación considerando la zona horaria local.", "Métricas financieras por mes (Año-Mes).", c9)

# 10. Consulta adicional: Clientes que más gastaron
pipeline_10 = [
    {"$match": {"estado": {"$ne": "cancelado"}}},
    {"$group": {
        "_id": "$cliente.email",
        "total_gastado": {"$sum": "$total"},
        "cantidad_pedidos": {"$sum": 1}
    }},
    {"$sort": {"total_gastado": -1}},
    {"$limit": 5}
]
c10 = db.pedidos.aggregate(pipeline_10)
imprimir_resultado("10. Top 5 Clientes", "Identificar compradores VIP.", "Correos electrónicos de los 5 clientes con mayor gasto.", c10)


