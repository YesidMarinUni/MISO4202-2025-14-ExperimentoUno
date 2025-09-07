import requests
from celery import Celery

celery_app = Celery('orquestador', broker='redis://localhost:6379/0')


def validate_with_external_service(data):
    """
    Llama al servicio externo y devuelve un payload con:
      - id, licenceNumber, status (cuando los haya)
      - trace_id y attempt propagados desde la entrada
    Nunca publica en la cola; solo construye y devuelve el payload.
    """
    try:
        resp = requests.post(
            'http://127.0.0.1:5099/validate',
            json=data,
            timeout=5
        )
        payload = resp.json() if resp.content else {}

        payload.setdefault("id", data.get("id"))
        payload.setdefault("licenceNumber", data.get("licenceNumber"))

        if resp.status_code != 200 and "status" not in payload:
            payload["status"] = "error"

    except requests.RequestException as e:
        print(f"Error communicating with external service: {e}")
        payload = {
            "id": data.get("id"),
            "licenceNumber": data.get("licenceNumber"),
            "status": "fatal",
        }

    payload["trace_id"] = data.get("trace_id")
    payload["attempt"] = data.get("attempt", 1)

    return payload


@celery_app.task(name='queueItemsToValidate')
def validate_items(data):
    """
    Tarea consumida por los workers A/B/C (queueA, queueB, queueC).
    1) Valida contra el servicio externo.
    2) Publica el resultado en la cola 'responseQueue' para el validador.
    """
    print(f"Validating item: {data}")

    payload = validate_with_external_service(data)

    print(f"Publishing response to responseQueue: {payload}")
    celery_app.send_task('queueResponses', args=(payload,), queue='responseQueue')

    return True