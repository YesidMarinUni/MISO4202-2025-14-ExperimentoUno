from flask import Flask


def create_app(configuration_name):
    app = Flask(__name__)
    return app
