from fastapi import FastAPI

app = FastAPI(title='provepr-demo-shop', version='0.1.0')

@app.get('/health')
def health():
    return {'status': 'ok', 'service': 'provepr-demo-shop'}
