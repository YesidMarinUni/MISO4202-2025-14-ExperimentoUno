from flask import Flask, request
from flask_restful import Api, Resource
from externalService import create_app
import random

app = create_app('default')
app_context = app.app_context()
app_context.push()

api = Api(app)


class VistaValidation(Resource):
    def post(self):
        data = request.get_json()
        print(f"Received data for validation: {data}")

        valid_license = determine_license_validity(data)
        id_of_request = data.get('id', '')
        if valid_license and valid_license == "valid":
            return {"id": id_of_request, "licenceNumber": data.get('licenceNumber', ''), "status": "validated"}, 200
        elif valid_license and valid_license == "invalid":
            return {"id": id_of_request, "licenceNumber": data.get('licenceNumber', ''), "status": "not validated"}, 200
        else:
            return {"id": id_of_request, "licenceNumber": data.get('licenceNumber', ''), "status": "error"}, 500


def determine_license_validity(data):
    '''
    Simula la validación de la licencia con una probabilidad del 60% de ser válida y un
    40% de ser error.

    No se usa el estado de "no válido" en este experimento.
    '''
    licence_number = data.get('licenceNumber', '')
    if licence_number:
        if random.random() < 0.6:
            return "valid"
        else:
            return "error"
    return None


api.add_resource(VistaValidation, '/validate')
