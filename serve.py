import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / '.dependencies'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

if __name__ == '__main__':
    from config.wsgi import application
    from django.conf import settings
    from waitress import serve

    host = '127.0.0.1' if settings.LOCAL else '0.0.0.0'
    port = int(os.environ.get('PORT', '8000'))
    print(f'Estudos veterinários disponível em http://{host}:{port}', flush=True)
    serve(application, host=host, port=port, threads=4, trusted_proxy='*' if not settings.LOCAL else None,
          trusted_proxy_headers={'x-forwarded-proto'} if not settings.LOCAL else set())
