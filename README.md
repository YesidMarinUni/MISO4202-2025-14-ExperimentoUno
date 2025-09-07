# Experimento de Disponibilidad - Validador Orquestador Logística

## Introducción

Este proyecto implementa un sistema distribuido para validación de transacciones logísticas usando una arquitectura de microservicios con Flask, Celery y Redis. El sistema utiliza múltiples orquestadores para validar transacciones y un validador que toma decisiones por consenso.

## Configuración del Entorno

### 1. Crear y Activar Entorno Virtual

Desde la raíz del proyecto ejecutar:

```bash
# Crear entorno virtual
python -m venv .venv

# Activar entorno virtual (Windows)
.venv\Scripts\Activate.ps1

# Activar entorno virtual (Linux/Mac)
source .venv/bin/activate
```

### 2. Instalar Dependencias

Como no hay archivo `requirements.txt`, instalar manualmente estas librerías:

```bash
pip install flask
pip install flask-restful
pip install requests
pip install celery
pip install redis
pip install sqlalchemy
pip install marshmallow-sqlalchemy
```

### 3. Instalar y Configurar Redis

#### Opción A: Docker (Recomendado)

Tener Docker iniciado y correr:

```bash
docker run -d --name redis-server -p 6379:6379 redis
```

### 2. Ejecutar Servicios (cada uno en terminal independiente)

#### Terminal 1: Servicio Externo
```bash
cd externalService
flask run -p 5099
```

#### Terminal 2: Interfaz de Órdenes
```bash
cd logisticaInterface
flask run -p 5000
```

#### Terminal 3-5: Workers del Orquestador (3 terminales separadas)
```bash
# Terminal 3 - Worker A
celery -A orquestadorLogisticaUno.orquestadorLogistica worker -Q queueA -n workerA@%h --pool=solo -l info

# Terminal 4 - Worker B
celery -A orquestadorLogisticaUno.orquestadorLogistica worker -Q queueB -n workerB@%h --pool=solo -l info

# Terminal 5 - Worker C
celery -A orquestadorLogisticaUno.orquestadorLogistica worker -Q queueC -n workerC@%h --pool=solo -l info
```

#### Terminal 6: Validador
```bash
cd validadorOrquestadorLogistica
celery -A validadorOrquestadorLogistica worker -Q responseQueue -n workerV@%h --pool=solo -l info
```

### 3. Generar Peticiones de Prueba

Una vez todos los servicios estén funcionando:

```bash
cd validadorOrquestadorLogistica
# Activar entorno virtual si no está activo
.venv\Scripts\Activate.ps1

# Ejecutar script de prueba
python random_request.py --count 100 --concurrency 5 --verbose
```

#### Parámetros del Script:
- `--count`: Número de requests a enviar
- `--concurrency`: Número de requests simultáneos
- `--verbose`: Mostrar detalles de fallos

## Herramientas de Análisis

### Limpiar Base de Datos
```bash
python clear_db.py --count-only    # Solo contar registros
python clear_db.py                 # Limpiar con confirmación
python clear_db.py --force         # Limpiar sin confirmación
```

## Arquitectura del Sistema

### Componentes:

1. **externalService** (Puerto 5099): Simula validación externa con probabilidad de error
2. **logisticaInterface** (Puerto 5000): Recibe órdenes y distribuye a orquestadores
3. **orquestadorLogisticaUno**: Tres workers (A, B, C) que procesan validaciones
4. **validadorOrquestadorLogistica**: Valida consenso y toma decisiones finales

### Flujo de Datos:

1. Cliente envía orden a `/order` (puerto 5000)
2. Interfaz distribuye ítems a colas A, B, C
3. Orquestadores validan con servicio externo
4. Validador recibe respuestas y decide por mayoría
5. Si no hay consenso, reencola para reintento

## Métricas de Tiempo

Se han agregado columnas de tiempo para rastrear el ciclo de vida completo de las transacciones:

### Columnas Agregadas

#### Tabla `items`:
- **`item_start_time`**: Timestamp cuando se crea el ítem por primera vez
- **`item_end_time`**: Timestamp cuando se finaliza la validación (estado `validated` o `not validated`)

#### Tabla `item_responses`:
- **`response_time`**: Timestamp cuando se recibe cada respuesta de los orquestadores A/B/C

## Uso

### 1. Análisis Básico

Se debe ejecutar desde la carpeta `validadorOrquestadorLogistica`, con el entorno virtual activado:

```bash
python timing_analyzer_basic.py
```

Este script proporciona:
- Resumen tabular de todos los ítems
- Estadísticas básicas de duración  
- Detección de transacciones fallidas
- Exportación a CSV

## Archivos Generados

### Directorio `timing_reports/`
- **`reporte_unificado_[timestamp].csv`**: Datos completos de ítems y estadísticas

## Ejemplo de Salida

### Análisis Básico
```
📊 RESUMEN DE ÍTEMS - MÉTRICAS DE TIEMPO
ID              Licencia        Estado          Inicio               Fin                  Duracion(s)  Transcurrido(s)
5               198             validated       2025-09-06 03:03:18  2025-09-06 03:05:34  136.69       136.69
6               515             validated       2025-09-06 03:03:20  2025-09-06 03:05:31  131.80       131.80
2               732             validated       2025-09-06 03:03:20  2025-09-06 03:05:32  131.89       131.89

📈 RESUMEN GENERAL:
   Total de ítems: 7
   Completados: 7 (100.0%)
   Pendientes: 0 (0.0%)

⏱️ ESTADÍSTICAS DE DURACIÓN:
   Promedio: 46.68 segundos (0.8 min)
   Minimo: 0.05 segundos
   Maximo: 136.69 segundos (2.3 min)
   Mediana: 34.63 segundos
   Desviacion estandar: 45.42 segundos
```