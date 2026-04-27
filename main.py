from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import redis

app = FastAPI(title="API de Cursos con Redis")

r = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

class Curso(BaseModel):
    id: int
    nombre: str
    categoria: str
    cupos: int

@app.get("/")
def inicio():
    return {"mensaje": "API de cursos con Redis"}

@app.post("/cursos")
def crear_curso(curso: Curso):
    clave = f"curso:{curso.id}"

    if r.exists(clave):
        raise HTTPException(status_code=400, detail="El curso ya existe")

    r.hset(clave, "id", str(curso.id))
    r.hset(clave, "nombre", curso.nombre)
    r.hset(clave, "categoria", curso.categoria)
    r.hset(clave, "cupos", str(curso.cupos))

    r.lpush("cursos", curso.id)
    r.incr("total_cursos")
    r.sadd("categorias", curso.categoria)

    return {"mensaje": "Curso creado correctamente"}

@app.get("/cursos")
def listar_cursos():
    cursos = r.lrange("cursos", 0, -1)
    return {"cursos": cursos}

@app.get("/cursos/total")
def total_cursos():
    total = r.get("total_cursos")
    if total is None:
        total = 0
    return {"total_cursos": total}

@app.get("/cursos/cupos/bajos")
def cursos_cupos_bajos():
    curso_bajos = []
    ids = r.lrange("cursos", 0, -1)
    
    for curso_id in ids:
        clave = f"curso:{curso_id}"
        curso = r.hgetall(clave)
        if int(curso["cupos"]) < 5:
            curso_bajos.append(curso)
    
    return {"cursos": curso_bajos}

@app.get("/cursos/{id}")
def obtener_curso(id: int):
    clave = f"curso:{id}"

    if not r.exists(clave):
        raise HTTPException(status_code=404, detail="Curso no encontrado")

    curso = r.hgetall(clave)
    return {"curso": curso}

@app.get("/categorias")
def listar_categorias():
    categorias = r.smembers("categorias")
    return {"categorias": list(categorias)}

@app.get("/categorias/buscar/{categoria}")
def buscar_categoria(categoria: str):
    categorias = r.smembers("categorias")
    existe = categoria in categorias
    return {"categoria": categoria, "existe": existe}

@app.delete("/cursos/{id}")
def eliminar_curso(id: int):
    clave = f"curso:{id}"

    if not r.exists(clave):
        raise HTTPException(status_code=404, detail="Curso no encontrado")

    r.delete(clave)
    r.lrem("cursos", 0, str(id))
    r.decr("total_cursos")

    return {"mensaje": "Curso eliminado correctamente"}