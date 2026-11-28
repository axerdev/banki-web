"""Waitress alkalmazásszerver; élesben a mellékelt Caddy mögött fut."""
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from config.wsgi import application
from django.conf import settings
from waitress import serve

if __name__=='__main__':
    proxy = {}
    if os.getenv('TRUST_PROXY')=='1':
        proxy = {'trusted_proxy':'127.0.0.1','trusted_proxy_count':1,
                 'trusted_proxy_headers':{'x-forwarded-for','x-forwarded-proto'}}
    serve(application,host='127.0.0.1',port=int(os.getenv('PORT','8000')),threads=4,
          max_request_body_size=85*1024*1024,clear_untrusted_proxy_headers=True,**proxy)
