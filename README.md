# 🌐 Gestor de Biblioteca Personal: Aplicación Web con Flask y KeyDB

Este proyecto representa la culminación del desarrollo de la aplicación de biblioteca, migrando de la línea de comandos (CLI) a una **aplicación web dinámica** utilizando el framework **Flask**.

La aplicación conserva la capa de datos de **KeyDB/Redis** (almacenamiento en memoria) para garantizar operaciones CRUD rápidas y de alto rendimiento.

## 🎯 Requisitos Funcionales (Web)

La interfaz web ofrece las siguientes funcionalidades completas, impulsadas por KeyDB como backend:

* **Página Principal:** Muestra un listado paginado y ordenado de todos los libros.
* **Búsqueda:** Permite buscar libros por Título, Autor o Género usando la barra de búsqueda.
* **Agregar Libro:** Formulario dedicado para añadir nuevos registros.
* **Editar Libro:** Formulario pre-cargado para actualizar cualquier campo por ID.
* **Eliminar Libro:** Opción visible con confirmación para la eliminación de registros.
* **Alertas:** Muestra mensajes visuales (Alertas Bootstrap) sobre el éxito o fracaso de las operaciones.

## 🛠️ Estructura del Proyecto
biblioteca_flask_web/ ├── app.py # Rutas y lógica del controlador de Flask. ├── biblioteca_keydb.py # Capa de datos y lógica KeyDB/Redis (reutilizada). ├── .env # Variables de conexión a KeyDB. ├── requirements.txt # Dependencias de Python. ├── /templates/ # Vistas HTML (Jinja2). └── /static/ # Archivos CSS/JS (diseño Bootstrap).

## ⚙️ Configuración y Ejecución

### 1. Prerrequisitos

Asegúrate de tener instalado y en funcionamiento el **servidor KeyDB o Redis**.

### 2. Instalación de Dependencias

Instala los paquetes necesarios, incluyendo Flask, Redis (driver `redis`), y `python-dotenv`:

pip install -r requirements.txt

### 3. Configuración del Entorno (.env)
Crea un archivo llamado .env en la raíz del proyecto para definir las credenciales de KeyDB. La aplicación lo leerá automáticamente.
# Archivo .env
KEYDB_HOST=localhost
KEYDB_PORT=6379
KEYDB_PASSWORD=tu_contraseña_secreta (Opcional)
sado por Flask
FLASK_DEBUG=True

### 4 Ejecución de la Aplicación
Una vez que el servidor KeyDB esté activo y el archivo .env configurado, inicia la aplicación Flask:
Exportar la variable FLASK_APP
export FLASK_APP=app.py

Ejecutar la aplicación
flask run

