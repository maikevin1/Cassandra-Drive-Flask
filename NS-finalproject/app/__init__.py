from flask import Flask

# Create the Flask application instance
app = Flask(__name__)

# Import routes after app is created to avoid circular imports
from app import shipments
