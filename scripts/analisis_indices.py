import os
from pymongo import MongoClient
from carga_datos import crear_indices

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]


crear_indices(db)

def obtener_stage_principal(stage_dict):
    stage = stage_dict.get("stage")
    if stage in ["COLLSCAN", "IXSCAN"]:
        return stage, stage_dict.get("indexName", "Ninguno")
    if "inputStage" in stage_dict:
        return obtener_stage_principal(stage_dict["inputStage"])
    if "inputStages" in stage_dict:
        for s in stage_dict["inputStages"]:
            res, idx = obtener_stage_principal(s)
            if res in ["COLLSCAN", "IXSCAN"]:
                return res, idx
    return stage, "Ninguno"

def tiene_etapa_sort(stage_dict):
    """Detecta si el plan de ejecución requirió una etapa SORT en memoria."""
    if stage_dict.get("stage") == "SORT":
        return True
    if "inputStage" in stage_dict:
        return tiene_etapa_sort(stage_dict["inputStage"])
    if "inputStages" in stage_dict:
        return any(tiene_etapa_sort(s) for s in stage_dict["inputStages"])
    return False

def analizar_consulta(coleccion, filtro, sort=None, forzar_sin_indice=False, descripcion=""):
    cursor = coleccion.find(filtro)
    if sort:
        cursor = cursor.sort(sort)
    if forzar_sin_indice:
        cursor = cursor.hint([("$natural", 1)]) # $natural fuerza el escaneo secuencial (COLLSCAN) 
        
    explain_doc = cursor.explain("executionStats")
    stats = explain_doc["executionStats"]
    stage, index_name = obtener_stage_principal(stats["executionStages"])
    uso_sort_memoria = "Sí (SORT en RAM)" if tiene_etapa_sort(stats["executionStages"]) else "No"
    
    print(f"  -> {descripcion}")
    print(f"     Estrategia (Stage)     : {stage} (Índice: {index_name})")
    print(f"     Ordenamiento en memoria: {uso_sort_memoria}")
    print(f"     Documentos devueltos   : {stats['nReturned']}")
    print(f"     Llaves de índice leídas: {stats['totalKeysExamined']}")
    print(f"     Documentos examinados  : {stats['totalDocsExamined']}")
    print(f"     Tiempo de ejecución    : {stats['executionTimeMillis']} ms\n")

print("=================================================================")
print("1. PRUEBA SIN ÍNDICES (Forzando escaneo completo - COLLSCAN)")
print("=================================================================")
analizar_consulta(
    db.productos,
    {"categoria": "Notebooks", "precio": {"$gt": 500000}},
    forzar_sin_indice=True,
    descripcion="Consulta A: Productos categoría 'Notebooks' con precio > $500.000 (SIN ÍNDICE)"
)

analizar_consulta(
    db.pedidos,
    {"cliente.email": "cliente1@example.com"},
    sort=[("fecha", -1)],
    forzar_sin_indice=True,
    descripcion="Consulta B: Pedidos de 'cliente1@example.com' ordenados por fecha (SIN ÍNDICE)"
)

print("=================================================================")
print("2. PRUEBA OPTIMIZADA CON ÍNDICES SECUNDARIOS (IXSCAN)")
print("=================================================================")
analizar_consulta(
    db.productos,
    {"categoria": "Notebooks", "precio": {"$gt": 500000}},
    forzar_sin_indice=False,
    descripcion="Consulta A: Productos categoría 'Notebooks' con precio > $500.000 (CON ÍNDICE)"
)

analizar_consulta(
    db.pedidos,
    {"cliente.email": "cliente1@example.com"},
    sort=[("fecha", -1)],
    forzar_sin_indice=False,
    descripcion="Consulta B: Pedidos de 'cliente1@example.com' ordenados por fecha (CON ÍNDICE)"
)

print("=================================================================")
print("3. DEMOSTRACIÓN DE LA REGLA DEL PREFIJO EN ÍNDICES COMPUESTOS")
print("=================================================================")
analizar_consulta(
    db.productos,
    {"precio": {"$gt": 500000}},
    forzar_sin_indice=False,
    descripcion="Consulta C: Filtrar SOLO por precio sin 'categoria' (No aprovecha el índice compuesto)"
)