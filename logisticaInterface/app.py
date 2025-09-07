import requests
from celery import Celery
from . import create_app
from flask_restful import Resource, Api
from flask import request

import uuid
from time import time

celery_app = Celery('logisticaInterface', broker='redis://localhost:6379/0')

app = create_app('default')
app_context = app.app_context()
app_context.push()

api = Api(app)

@celery_app.task(name='queueItemsToValidate')
def validate_items(data):
    pass


class orderView(Resource):
    def post(self):
        data = request.get_json(silent=True) or {}
        items_to_be_validated = data.get('items', [])

        if not items_to_be_validated:
            return {"message": "No items to validate"}, 400

        for item in items_to_be_validated:
            if 'id' not in item or 'licenceNumber' not in item:
                return {"message": "Each item must have id and licenceNumber"}, 400

            item.setdefault('trace_id', uuid.uuid4().hex)
            item.setdefault('attempt', 1)
            item.setdefault('submitted_at', time())

            print(f"[INTERFACE] Enqueuing item {item['id']} (trace_id={item['trace_id']}) to A/B/C")

            args = (item,)
            for queue in ['queueA', 'queueB', 'queueC']:
                validate_items.apply_async(args=args, queue=queue)

        return {"message": "Items are being validated"}, 202


api.add_resource(orderView, '/order')