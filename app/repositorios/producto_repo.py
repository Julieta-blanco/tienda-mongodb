import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

class ProductoRepository:
    def obtener_todos(self, categoria: str = None, marca: str = None, etiqueta: str = None, precio_max: int = None, limite: int = 20):
        filtro = {"activo": True}
        if categoria:
            filtro["categoria"] = categoria
        if marca:
            filtro["marca"] = marca
        if etiqueta:
            filtro["etiquetas"] = etiqueta
        if precio_max is not None:
            filtro["precio"] = {"$lte": precio_max}
            
        return list(db.productos.find(filtro).limit(limite))
    
    
    def obtener_por_sku(self, sku: str):
        return db.productos.find_one({"sku": sku})
    
        
    def crear(self, producto_data: dict):
        resultado = db.productos.insert_one(producto_data)
        return str(resultado.inserted_id)
    
        
    def baja_logica(self, sku: str):
        resultado = db.productos.update_one(
            {"sku": sku},
            {"$set": {"activo": False}}
        )
        return resultado.matched_count > 0


    def actualizar(self, sku: str, campos_actualizados: dict):
        resultado = db.productos.update_one(
            {"sku": sku},
            {"$set": campos_actualizados}
        )
        return resultado.matched_count > 0
