"""Crash-durable per-language news receipts. No automatic retry of ambiguity.
Publication requires a successful repository checkpoint BEFORE the one send.
"""
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

PATH = Path(__file__).with_name('news_receipts.json')

def identity(url):
    u = urlsplit(url.strip())
    host = (u.hostname or '').lower().removeprefix('www.')
    query = urlencode(sorted((k,v) for k,v in parse_qsl(u.query) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid')))
    canonical = urlunsplit(('https',host,u.path.rstrip('/') or '/',query,''))
    return hashlib.sha256(canonical.encode()).hexdigest()

def load():
    if not PATH.exists(): return {}
    data = json.loads(PATH.read_text())  # Corrupt ledger fails closed, never starts fresh.
    if not isinstance(data,dict): raise ValueError('Invalid news receipt ledger')
    return data

def save(data):
    temp=PATH.with_suffix('.tmp')
    with temp.open('w') as f:
        json.dump(data,f,ensure_ascii=False,indent=1);f.flush();os.fsync(f.fileno())
    temp.replace(PATH)

def blocked(ledger,url,lang):
    return (ledger.get(identity(url),{}).get(lang) or {}).get('status') in ('sent','sending','unverified')

def deliver(ledger,url,lang,text,token,chat,checkpoint,sender):
    if blocked(ledger,url,lang):return None
    if checkpoint is None:raise RuntimeError('Durable checkpoint required for news publication')
    row=ledger.setdefault(identity(url),{})
    row[lang]={'status':'sending'}
    save(ledger);checkpoint()  # Must push successfully; otherwise NO request.
    try:
        result=sender(token,chat,text)
        if not isinstance(result,dict) or not result.get('ok') or not isinstance(result.get('result'),dict) or not result['result'].get('message_id'):
            raise RuntimeError('Missing Telegram receipt')
    except Exception as error:
        response=getattr(error,'response',None)
        status=getattr(response,'status_code',None)
        row[lang]={'status':'rejected' if status and 400<=status<500 and status!=408 else 'unverified','error_type':type(error).__name__}
        save(ledger);checkpoint()
        raise
    row[lang]={'status':'sent','message_id':result['result']['message_id']}
    save(ledger);checkpoint()  # If interrupted, durable 'sending' still blocks retry.
    return result
