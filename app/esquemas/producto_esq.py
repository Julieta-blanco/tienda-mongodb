from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal

CategoriasValidas = Literal[
    "Notebooks", "Celulares", "Accesorios", "Indumentaria", "Libros", "Hogar"
]

class ProductoInput(BaseModel):
    sku: str
    nombre: str
    categoria: CategoriasValidas
    precio: int = Field(..., ge=0, description="El precio no puede ser negativo")
    stock: int = Field(..., ge=0, description="El stock no puede ser negativo")
    
    # Campos opcionales 
    descripcion: Optional[str] = None
    marca: Optional[str] = None
    etiquetas: Optional[List[str]] = None
    especificaciones: Optional[Dict[str, Any]] = None
    proveedor: Optional[Dict[str, str]] = None

class ProductoUpdate(BaseModel):
    nombre: Optional[str] = None
    categoria: Optional[CategoriasValidas] = None
    precio: Optional[int] = Field(None, ge=0, description="El precio no puede ser negativo")
    stock: Optional[int] = Field(None, ge=0, description="El stock no puede ser negativo")
    descripcion: Optional[str] = None
    marca: Optional[str] = None
    etiquetas: Optional[List[str]] = None
    especificaciones: Optional[Dict[str, Any]] = None
    proveedor: Optional[Dict[str, str]] = None
