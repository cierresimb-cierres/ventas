"""Cifrado AES-GCM con clave derivada (PBKDF2-SHA256). Compatible con WebCrypto del navegador."""
import base64, hashlib, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
ITER = 200000
def _key(secret, salt):
    return hashlib.pbkdf2_hmac('sha256', secret.encode(), salt, ITER, 32)
def cifrar(obj, secret):
    salt, iv = os.urandom(16), os.urandom(12)
    ct = AESGCM(_key(secret, salt)).encrypt(iv, json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return {'v': 1, 'iter': ITER, 'salt': b(salt), 'iv': b(iv), 'ct': b(ct)}
def descifrar(env, secret):
    d = lambda x: base64.b64decode(x)
    pt = AESGCM(_key(secret, d(env['salt']))).decrypt(d(env['iv']), d(env['ct']), None)
    return json.loads(pt)
def nombre_archivo(usuario):
    return hashlib.sha256(('ventas:' + usuario.strip().lower()).encode()).hexdigest()[:20] + '.json'
