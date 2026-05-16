from flask import Flask

app = Flask(__name__)

# Secret key for session management
app.secret_key = "secret123"

from app import views