from flask import Flask

def create_app():
    app=Flask(__name__)
    app.config['SECRET_KEY'] = 'HELLO'

    from .routes import main as main_routes

    app.register_blueprint(main_routes, url_prefix='/')
   

    return app