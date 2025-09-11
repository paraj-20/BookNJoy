def handler(request):
    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'text/html'},
        'body': '''
        <html>
        <head><title>Test</title></head>
        <body>
        <h1>Vercel Function Test</h1>
        <p>This function is working correctly!</p>
        <p>If you see this, the basic setup is working.</p>
        </body>
        </html>
        '''
    }