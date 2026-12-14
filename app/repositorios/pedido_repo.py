import os
from pymongo import MongoClient

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
MONGO_DB = os.getenv("MONGO_DB", "tienda_online")
client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

class PedidoRepository:
    def obtener_ultimos(self, estado: str = None, limite: int = 10):
        filtro = {}
        if estado:
            filtro["estado"] = estado
        return list(db.pedidos.find(filtro).sort("fecha", -1).limit(limite))

    def obtener_por_numero(self, numero_pedido: str):
        return db.pedidos.find_one({"numero_pedido": numero_pedido})
        
    def obtener_por_cliente(self, email: str):
        return list(db.pedidos.find({"cliente.email": email}).sort("fecha", -1))