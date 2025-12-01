from app import app

if __name__ == '__main__':
    ''' 
    Running app inside Docker container in debug mode.
    - host='0.0.0.0' makes Flask accessible from outside the container.
    - port defaults to 5000.
    '''
    app.run(debug=True, host='0.0.0.0')
