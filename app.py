import redis
import json
import os
from dotenv import load_dotenv

load_dotenv()


KEYDB_HOST = os.getenv('KEYDB_HOST', 'localhost')
KEYDB_PORT = int(os.getenv('KEYDB_PORT', 6379))
KEYDB_PASSWORD = os.getenv('KEYDB_PASSWORD') 


LIBRO_ID_COUNTER = 'libro:next_id' 


r = None
try:
    r = redis.Redis(
        host=KEYDB_HOST,
        port=KEYDB_PORT,
        password=KEYDB_PASSWORD,
        decode_responses=True 
    )
    r.ping()
    

except redis.exceptions.ConnectionError:
    r = None
except Exception as e:
    
    r = None

def _obtener_libro_por_clave(key):
    if r is None:
        return None
    
    try:
        libro_json = r.get(key)
        if libro_json:
            libro_data = json.loads(libro_json)
            
            return (
                str(libro_data['id']),
                libro_data['titulo'],
                libro_data['autor'],
                libro_data['genero'],
                1 if libro_data['leido'] else 0
            )
        return None
    except Exception as e:
        return None

def _obtener_todos_los_libros_serializados():
    if r is None:
        return []
    
    libros_encontrados = []
   
    for key in r.scan_iter(match='libro:*'):
        
        if key != LIBRO_ID_COUNTER:
            libro = _obtener_libro_por_clave(key)
            if libro:
                libros_encontrados.append(libro)
                
    return sorted(libros_encontrados, key=lambda x: x[1])

def inicializar_db():
    if r is None:
        print("❌ ERROR CRÍTICO: La aplicación web no pudo conectarse a KeyDB/Redis. Verifique su .env y el servidor.")
        return
    print("✅ KeyDB/Redis está conectado y listo para servir datos a Flask.")


def agregar_libro(titulo, autor, genero, leido):
    if r is None:
        return False

    try:
        libro_id = r.incr(LIBRO_ID_COUNTER)
        libro_id_str = str(libro_id)
        
        libro_data = {
            'id': libro_id_str,
            'titulo': titulo,
            'autor': autor,
            'genero': genero,
            'leido': bool(leido)
        }
        
        clave_libro = f'libro:{libro_id_str}'
        r.set(clave_libro, json.dumps(libro_data))
        
        r.sadd(f'indice:autor:{autor.lower()}', libro_id_str)
        r.sadd(f'indice:genero:{genero.lower()}', libro_id_str)

        return True
    except Exception as e:
        return False

def obtener_todos_los_libros():
    """Devuelve un listado de todos los libros escaneando claves."""
    return _obtener_todos_los_libros_serializados()

def actualizar_libro(id_str, titulo, autor, genero, leido):
    """Actualiza la información de un libro existente por ID."""
    if r is None:
        return False
        
    clave_libro = f'libro:{id_str}'
    libro_json_actual = r.get(clave_libro)

    if not libro_json_actual:
        return False

    try:
        libro_actual = json.loads(libro_json_actual)
        
        autor_antiguo = libro_actual['autor'].lower()
        genero_antiguo = libro_actual['genero'].lower()
        
        autor_nuevo = autor.lower()
        genero_nuevo = genero.lower()

        libro_actual['titulo'] = titulo
        libro_actual['autor'] = autor
        libro_actual['genero'] = genero
        libro_actual['leido'] = bool(leido)
        
        r.set(clave_libro, json.dumps(libro_actual))

        if autor_nuevo != autor_antiguo:
            r.srem(f'indice:autor:{autor_antiguo}', id_str) 
            r.sadd(f'indice:autor:{autor_nuevo}', id_str)   
            
        if genero_nuevo != genero_antiguo:
            r.srem(f'indice:genero:{genero_antiguo}', id_str) 
            r.sadd(f'indice:genero:{genero_nuevo}', id_str)   

        return True
    except Exception as e:
        return False

def eliminar_libro(id_str):
    """Elimina el libro y sus referencias en los índices."""
    if r is None:
        return False

    clave_libro = f'libro:{id_str}'
    libro_json = r.get(clave_libro)
    
    if not libro_json:
        return False
    
    try:
        libro_data = json.loads(libro_json)
        
        eliminado = r.delete(clave_libro)
        
        r.srem(f'indice:autor:{libro_data["autor"].lower()}', id_str)
        r.srem(f'indice:genero:{libro_data["genero"].lower()}', id_str)
        
        return eliminado > 0
    except Exception as e:
        return False

def buscar_libros(termino):
    """Busca libros por Título (SCAN), Autor (SET) o Género (SET)."""
    if r is None:
        return []

    termino_lower = termino.lower()
    
    set_autor = f'indice:autor:{termino_lower}'
    set_genero = f'indice:genero:{termino_lower}'
    libro_ids = set()

    libro_ids.update(r.smembers(set_autor))
    libro_ids.update(r.smembers(set_genero))

    libros_encontrados = []
    
    for libro_id in libro_ids:
        libro = _obtener_libro_por_clave(f'libro:{libro_id}')
        if libro: 
            libros_encontrados.append(libro)
            
    ids_existentes = {libro[0] for libro in libros_encontrados}
    
    for libro in _obtener_todos_los_libros_serializados():
        if termino_lower in libro[1].lower() and libro[0] not in ids_existentes:
            libros_encontrados.append(libro)
            ids_existentes.add(libro[0])

    return sorted(libros_encontrados, key=lambda x: x[1])