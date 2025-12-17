from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)
    
    # Configure Database
    basedir = os.path.abspath(os.path.dirname(__file__))
    db_path = os.path.join(basedir, '../data/database.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + db_path
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'dev-key-for-project-submission' # Required for session/flash
    
    db.init_app(app)
    
    from . import models
    
    from .routes import main
    app.register_blueprint(main)
    
    return app
