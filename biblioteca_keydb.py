import redis
import json
import os
from dotenv import load_dotenv # Necesario para leer el .env

# Cargar variables de entorno del archivo .env
load_dotenv()

# --- 1. Configuración de la Conexión ---
# Leer variables del archivo .env o usar valores por defecto
KEYDB_HOST = os.getenv('KEYDB_HOST', 'localhost')
KEYDB_PORT = int(os.getenv('KEYDB_PORT', 6379))
KEYDB_PASSWORD = os.getenv('KEYDB_PASSWORD') # Dejar None si no hay contraseña

# Clave para el contador atómico de ID
LIBRO_ID_COUNTER = 'libro:next_id' 

# Inicialización del cliente
r = None
try:
    r = redis.Redis(
        host=KEYDB_HOST,
        port=KEYDB_PORT,
        password=KEYDB_PASSWORD,
        decode_responses=True  # Decodifica respuestas de bytes a string
    )
    # Comprobar la conexión
    r.ping()
    # print(f"✅ Conexión exitosa a KeyDB/Redis en {KEYDB_HOST}:{KEYDB_PORT}")

except redis.exceptions.ConnectionError:
    # print(f"❌ Error de conexión a KeyDB/Redis. Verifica que el servidor esté corriendo en {KEYDB_HOST}:{KEYDB_PORT}")
    r = None
except Exception as e:
    # print(f"❌ Error desconocido al configurar KeyDB: {e}")
    r = None

# --- Funciones de Utilidad ---

# NOTA: Esta función es usada por app.py para cargar datos en el formulario de edición.
# Devuelve la tupla (ID, Título, Autor, Género, Leido_int)
def _obtener_libro_por_clave(key):
    """Obtiene y deserializa un documento JSON de KeyDB a partir de su clave."""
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
        # print(f"Error al deserializar o obtener clave {key}: {e}")
        return None

def _obtener_todos_los_libros_serializados():
    """Escanea todas las claves que empiezan con 'libro:' y las devuelve."""
    if r is None:
        return []
    
    libros_encontrados = []
    # Usamos SCAN para buscar todas las claves del patrón 'libro:*' de manera eficiente
    for key in r.scan_iter(match='libro:*'):
        # Excluir la clave del contador para no intentar deserializarla
        if key != LIBRO_ID_COUNTER:
            libro = _obtener_libro_por_clave(key)
            if libro:
                libros_encontrados.append(libro)
                
    # Ordenar por título (el índice 1 de la tupla) antes de retornar
    return sorted(libros_encontrados, key=lambda x: x[1])

def inicializar_db():
    """Verifica que el cliente Redis esté disponible."""
    if r is None:
        print("❌ ERROR CRÍTICO: La aplicación web no pudo conectarse a KeyDB/Redis. Verifique su .env y el servidor.")
        return
    print("✅ KeyDB/Redis está conectado y listo para servir datos a Flask.")

# --- Funciones CRUD con Redis-Py ---

def agregar_libro(titulo, autor, genero, leido):
    """Agrega un nuevo libro: genera un ID atómico, serializa y lo guarda."""
    if r is None:
        return False

    try:
        # 1. Generar ID atómico único y numérico
        libro_id = r.incr(LIBRO_ID_COUNTER)
        libro_id_str = str(libro_id)
        
        # 2. Crear el objeto a serializar
        libro_data = {
            'id': libro_id_str,
            'titulo': titulo,
            'autor': autor,
            'genero': genero,
            'leido': bool(leido)
        }
        
        # 3. Serializar y guardar el libro en la clave única
        clave_libro = f'libro:{libro_id_str}'
        r.set(clave_libro, json.dumps(libro_data))
        
        # 4. Crear índices para la búsqueda (usando Sets)
        r.sadd(f'indice:autor:{autor.lower()}', libro_id_str)
        r.sadd(f'indice:genero:{genero.lower()}', libro_id_str)

        return True
    except Exception as e:
        # print(f"Error al agregar libro: {e}")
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
        
        # Guardar valores antiguos para actualizar índices
        autor_antiguo = libro_actual['autor'].lower()
        genero_antiguo = libro_actual['genero'].lower()
        
        autor_nuevo = autor.lower()
        genero_nuevo = genero.lower()

        # 1. Actualizar objeto principal
        libro_actual['titulo'] = titulo
        libro_actual['autor'] = autor
        libro_actual['genero'] = genero
        libro_actual['leido'] = bool(leido)
        
        r.set(clave_libro, json.dumps(libro_actual))

        # 2. Actualizar índices (solo si el valor cambió)
        if autor_nuevo != autor_antiguo:
            r.srem(f'indice:autor:{autor_antiguo}', id_str) 
            r.sadd(f'indice:autor:{autor_nuevo}', id_str)   
            
        if genero_nuevo != genero_antiguo:
            r.srem(f'indice:genero:{genero_antiguo}', id_str) 
            r.sadd(f'indice:genero:{genero_nuevo}', id_str)   

        return True
    except Exception as e:
        # print(f"Error al actualizar libro: {e}")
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
        
        # 1. Eliminar libro principal
        eliminado = r.delete(clave_libro)
        
        # 2. Eliminar referencias en los índices
        r.srem(f'indice:autor:{libro_data["autor"].lower()}', id_str)
        r.srem(f'indice:genero:{libro_data["genero"].lower()}', id_str)
        
        return eliminado > 0
    except Exception as e:
        # print(f"Error al eliminar libro: {e}")
        return False

def buscar_libros(termino):
    """Busca libros por Título (SCAN), Autor (SET) o Género (SET)."""
    if r is None:
        return []

    termino_lower = termino.lower()
    
    # 1. Búsqueda por índice (Autor o Género)
    set_autor = f'indice:autor:{termino_lower}'
    set_genero = f'indice:genero:{termino_lower}'
    libro_ids = set()

    # Combinamos resultados de los sets
    libro_ids.update(r.smembers(set_autor))
    libro_ids.update(r.smembers(set_genero))

    libros_encontrados = []
    
    # Recuperar objetos encontrados por índice
    for libro_id in libro_ids:
        libro = _obtener_libro_por_clave(f'libro:{libro_id}')
        if libro: 
            libros_encontrados.append(libro)
            
    # 2. Búsqueda por Título (se necesita iterar sobre todos y filtrar)
    # Utilizamos un conjunto de IDs para evitar duplicados si un libro coincide por título y por índice.
    ids_existentes = {libro[0] for libro in libros_encontrados}
    
    for libro in _obtener_todos_los_libros_serializados():
        if termino_lower in libro[1].lower() and libro[0] not in ids_existentes:
            libros_encontrados.append(libro)
            ids_existentes.add(libro[0]) # Asegurar que no se añada dos veces

    # Ordenar por título
    return sorted(libros_encontrados, key=lambda x: x[1])