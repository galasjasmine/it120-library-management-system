"""Entry point used by Gunicorn (`wsgi:app`) and the Flask CLI (`flask --app wsgi ...`)."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
