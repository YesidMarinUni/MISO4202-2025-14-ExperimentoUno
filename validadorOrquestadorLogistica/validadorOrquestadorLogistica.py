from celery import Celery
from modelos.modelos import Item, ItemResponse, SessionLocal
import traceback
from datetime import datetime


celery_app = Celery('validador', broker='redis://localhost:6379/0')


def requeue_to_original(item_id, licence_number, trace_id=None, attempt=1, queues=None):
    """
    Reencola el ítem en las colas A/B/C, conservando trace_id e incrementando attempt.
    Deja el flujo similar al anterior, pero centralizado en este helper.
    """
    if queues is None:
        queues = ['queueA', 'queueB', 'queueC']

    try:
        next_attempt = int(attempt) + 1
    except (TypeError, ValueError):
        next_attempt = 2 

    payload = {
        'id': item_id,
        'licenceNumber': licence_number,
        'attempt': next_attempt
    }
    if trace_id:
        payload['trace_id'] = trace_id

    for q in queues:
        celery_app.send_task('queueItemsToValidate', args=(payload,), queue=q)

    print(f"Re-enqueued item {item_id} -> {queues} with attempt={next_attempt}, trace_id={trace_id}")


def ensure_item_exists(data):
    """
    Asegura que existe un registro inicial del ítem en la tabla items.
    Si no existe, lo crea con item_start_time establecido.
    """
    session = SessionLocal()
    try:
        item_id = data.get('id', '')
        licence_number = data.get('licenceNumber', '')
        
        if not item_id:
            print("Warning: item_id is empty, skipping ensure_item_exists")
            return
        
        # Verificar si el ítem ya existe
        existing_item = session.query(Item).filter_by(id=item_id).first()
        
        if not existing_item:
            # Crear nuevo ítem con tiempo de inicio
            new_item = Item(
                id=item_id,
                licenceNumber=licence_number,
                status='processing',  # Estado inicial
                item_start_time=datetime.now()
            )
            session.add(new_item)
            session.commit()
            print(f"Created initial item record for {item_id} with start_time")
        else:
            print(f"Item {item_id} already exists in database")
            
    except Exception as e:
        print(f"Error ensuring item exists: {e}")
        session.rollback()
    finally:
        session.close()


@celery_app.task(name='queueResponses')
def validate_responses(data):
    """
    Tarea que consume las respuestas de los 3 orquestadores.
    1) Asegura que existe un registro inicial del ítem
    2) Guarda cada respuesta en ItemResponse.
    3) Cuando existan 3 respuestas del mismo ítem, decide por mayoría.
    """
    print(f"Processing response: {data}")
    
    # Asegurar que existe un registro inicial del ítem
    ensure_item_exists(data)
    
    add_item_to_responses(data)
    compare_responses_and_store(data)
    return True


def validate_responses_and_store(data):
    """
    (Para compatibilidad si la llamabas desde otro sitio)
    """
    add_item_to_responses(data)
    compare_responses_and_store(data)


def compare_responses_and_store(data):
    item_id = data.get('id', '')
    if not item_id:
        print("Error: item_id is empty or missing in data.")
        return

    session = SessionLocal()
    try:
        responses = session.query(ItemResponse).filter_by(itemId=item_id).limit(3).all()
        print(f"Found {len(responses)} responses for item_id {item_id}")

        if len(responses) == 3:
            print('Responses to compare:', [
                {'itemId': r.itemId, 'licenceNumber': r.licenceNumber, 'status': r.status}
                for r in responses
            ])

            at_least_two_equal, index = at_least_two_equal_with_index(responses)

            if at_least_two_equal:
                selected_response = responses[index]

                if selected_response.status in ['validated', 'not validated']:
                    print(
                        f"At least two responses match for item id: {item_id}. "
                        f"Storing in DB: {{'itemId': {selected_response.itemId}, 'licenceNumber': {selected_response.licenceNumber}, 'status': {selected_response.status}}}"
                    )
                    save_item_to_db({
                        'id': selected_response.itemId,
                        'licenceNumber': selected_response.licenceNumber,
                        'status': selected_response.status,
                        'trace_id': data.get('trace_id'),
                        'attempt': data.get('attempt', 1)
                    })
                else:
                    print(
                        f"Invalid status: {selected_response.status}. Sending back to original queues for re-validation."
                    )
                    requeue_to_original(
                        selected_response.itemId,
                        selected_response.licenceNumber,
                        trace_id=data.get('trace_id'),
                        attempt=data.get('attempt', 1)
                    )
                    save_item_to_db({
                        'id': selected_response.itemId,
                        'licenceNumber': selected_response.licenceNumber,
                        'status': selected_response.status,
                        'trace_id': data.get('trace_id'),
                        'attempt': data.get('attempt', 1)
                    })

            else:
                print(
                    f"Responses do not match for item id: {item_id}. Sending back to original queues for re-validation."
                )
                requeue_to_original(
                    item_id,
                    data.get('licenceNumber'),
                    trace_id=data.get('trace_id'),
                    attempt=data.get('attempt', 1)
                )

            session.query(ItemResponse).filter_by(itemId=item_id).delete()
            session.commit()
        else:
            print(f"Waiting for more responses for item id: {item_id}...")
    except Exception as e:
        print(f"Error in compare_responses_and_store: {e}")
        traceback.print_exc()
    finally:
        session.close()


def at_least_two_equal_with_index(responses):
    """
    Devuelve (True, idx) si hay al menos dos respuestas iguales.
    idx indica el índice base del par ganador:
      - 0 si (0,1) o (0,2)
      - 1 si (1,2)
    """
    if len(responses) < 2:
        return False, None

    if fields_equal(responses[0], responses[1]):
        return True, 0
    if fields_equal(responses[0], responses[2]):
        return True, 0
    if fields_equal(responses[1], responses[2]):
        return True, 1
    return False, None


def fields_equal(r1, r2):
    return (
        r1.licenceNumber == r2.licenceNumber and
        r1.status == r2.status
    )


def save_item_to_db(first):
    """
    Persiste o actualiza el Item en la tabla items.
    En caso de error de BD, reencola para reintento (conservando trace_id/attempt).
    """
    session = SessionLocal()
    try:
        item_id = first['id'] if 'id' in first else first.get('id', '')
        licence_number = first['licenceNumber'] if 'licenceNumber' in first else first.get('licenceNumber', '')
        status = first['status'] if 'status' in first else first.get('status', '')

        item_obj = session.query(Item).filter_by(id=item_id).first()
        if item_obj:
            # Actualizar ítem existente - NO sobrescribir item_start_time
            item_obj.licenceNumber = licence_number
            item_obj.status = status
            # Establecer el tiempo de finalización cuando se actualiza el estado final
            if status in ['validated', 'not validated']:
                item_obj.item_end_time = datetime.now()
            print(f"Item {item_id} updated on database (preserving start_time)")
        else:
            # Crear nuevo ítem (esto no debería pasar si ensure_item_exists funciona)
            item_obj = Item(
                id=item_id,
                licenceNumber=licence_number,
                status=status,
                item_start_time=datetime.now()
            )
            # Si es la primera vez y ya tiene un estado final, establecer también el end_time
            if status in ['validated', 'not validated']:
                item_obj.item_end_time = datetime.now()
            session.add(item_obj)
            print(f"Item {item_id} creado en la base de datos (fallback creation).")
        session.commit()
    except Exception as e:
        print(f"Error al guardar/actualizar en la base de datos: {e}")
        session.rollback()
        requeue_to_original(
            first.get('id'),
            first.get('licenceNumber'),
            trace_id=first.get('trace_id'),
            attempt=first.get('attempt', 1)
        )
    finally:
        session.close()


def add_item_to_responses(data):
    """
    Guarda cada respuesta (de A/B/C) en la tabla item_responses.
    """
    session = SessionLocal()
    try:
        response_obj = ItemResponse(
            itemId=str(data.get('id', '')),
            licenceNumber=str(data.get('licenceNumber', '')),
            status=str(data.get('status', '')),
            response_time=datetime.now()
        )
        session.add(response_obj)
        session.commit()
        print(f"Saving response on db {data.get('id', '')}")
    except Exception as e:
        print(f"Error while saving on db: {e}")
        session.rollback()
    finally:
        session.close()


def get_item_processing_time(item_id):
    """
    Obtiene el tiempo de procesamiento de un ítem específico.
    Retorna un diccionario con start_time, end_time y duration.
    """
    session = SessionLocal()
    try:
        item = session.query(Item).filter_by(id=item_id).first()
        if item:
            result = {
                'item_id': item.id,
                'start_time': item.item_start_time,
                'end_time': item.item_end_time,
                'status': item.status,
                'duration': None
            }
            
            if item.item_start_time and item.item_end_time:
                duration = item.item_end_time - item.item_start_time
                result['duration'] = duration.total_seconds()
                
            return result
        return None
    except Exception as e:
        print(f"Error getting processing time: {e}")
        return None
    finally:
        session.close()


def get_all_items_with_timing():
    """
    Obtiene todos los ítems con información de timing para análisis.
    """
    session = SessionLocal()
    try:
        items = session.query(Item).all()
        results = []
        
        for item in items:
            result = {
                'item_id': item.id,
                'licence_number': item.licenceNumber,
                'status': item.status,
                'start_time': item.item_start_time,
                'end_time': item.item_end_time,
                'duration': None,
                'completed': item.item_end_time is not None
            }
            
            if item.item_start_time and item.item_end_time:
                duration = item.item_end_time - item.item_start_time
                result['duration'] = duration.total_seconds()
                
            results.append(result)
            
        return results
    except Exception as e:
        print(f"Error getting all items with timing: {e}")
        return []
    finally:
        session.close()