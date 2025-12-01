
from app import app

if __name__ == '__main__':
    '''
    Running app in debug mode.
    - It will trace and display errors if produced.
    - Changes made in code will automatically reload.
    '''
    app.run(debug=True, host='0.0.0.0', port=5001)
