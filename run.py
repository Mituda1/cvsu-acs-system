import sys
import os
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from app import create_app

app = create_app()


if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG') == '1'
    app.run(debug=debug)
