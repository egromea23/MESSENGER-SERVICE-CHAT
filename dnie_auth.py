# dnie_auth.py
"""
Módulo para autenticación con DNIe usando PyKCS11 (OpenSC).
Funciones principales:
 - find_pkcs11_module(): intenta localizar automáticamente la DLL/so del módulo OpenSC.
 - open_dnie_session(pin): abre sesión y devuelve (lib, slot, session)
 - get_private_key_handle(session): devuelve handle de la primera clave privada
 - get_certificate_der(session): devuelve bytes DER del certificado (si existe)
 - sign_data_with_dnie(session, priv_handle, data): firma datos y devuelve bytes de firma
"""
import os
import base64
from typing import Optional, Tuple, List

import PyKCS11
from PyKCS11.LowLevel import CKO_PRIVATE_KEY, CKO_CERTIFICATE, CKA_CLASS, CKA_VALUE


# 🔐 Ruta FIJA del módulo PKCS#11 de OpenSC
PKCS11_PATH = r"C:\Program Files\OpenSC Project\OpenSC\pkcs11\opensc-pkcs11.dll"


def load_pkcs11_lib(path: Optional[str] = None) -> PyKCS11.PyKCS11Lib:
    """
    Carga siempre la librería PKCS#11 de OpenSC desde la ruta fija.
    Así evitamos errores 126 de LoadLibrary().
    """
    module_path = PKCS11_PATH  # ignoramos autodetección
    if not os.path.exists(module_path):
        raise RuntimeError(f"No se encontró el módulo PKCS#11 en: {module_path}")

    lib = PyKCS11.PyKCS11Lib()
    lib.load(module_path)
    return lib



def open_dnie_session(pin: str, module_path: Optional[str] = None) -> Tuple[PyKCS11.PyKCS11Lib, int, PyKCS11.Session]:
    """
    Carga la librería, encuentra el primer slot con token presente, abre sesión y hace login con PIN.
    Devuelve (lib, slot, session).
    Lanza excepciones en caso de error.
    """
    lib = load_pkcs11_lib(module_path)
    slots = lib.getSlotList(tokenPresent=True)
    if not slots:
        raise RuntimeError("No se detectó ningún token PKCS#11 con tarjeta insertada. Inserta el DNIe y prueba de nuevo.")
    slot = slots[0]  # elegimos el primer slot con token presente; en sistemas con varios lectores podrías pedir selección
    session = lib.openSession(slot)
    session.login(pin)
    return lib, slot, session


def get_private_key_handle(session: PyKCS11.Session) -> Optional[int]:
    """
    Busca y devuelve el handle de la primera clave privada disponible en la tarjeta.
    """
    # buscamos objetos con CKA_CLASS == CKO_PRIVATE_KEY
    priv_keys = session.findObjects([(CKA_CLASS, CKO_PRIVATE_KEY)])
    if not priv_keys:
        return None
    return priv_keys[0]


def get_certificate_der(session: PyKCS11.Session) -> Optional[bytes]:
    """
    Busca el primer certificado (CKO_CERTIFICATE) y devuelve su valor (DER) si existe.
    """
    certs = session.findObjects([(CKA_CLASS, CKO_CERTIFICATE)])
    if not certs:
        return None
    cert = certs[0]
    # leer atributo CKA_VALUE
    attr = session.getAttributeValue(cert, [CKA_VALUE], True)
    # getAttributeValue devuelve lista con el valor en la misma posicion
    if attr and len(attr) > 0:
        return bytes(attr[0])
    return None

def choose_sign_mechanism(lib, slot):
    """
    Elige un mecanismo de firma compatible con el DNIe.
    """
    mechs = lib.getMechanismList(slot)
    if "CKM_SHA256_RSA_PKCS" in mechs:
        return PyKCS11.CKM_SHA256_RSA_PKCS
    elif "CKM_RSA_PKCS" in mechs:  # fallback si no hay SHA256
        return PyKCS11.CKM_RSA_PKCS
    else:
        raise Exception("Mecanismo de firma compatible no encontrado")
    

def sign_data_with_dnie(lib, slot, session, private_key, data):
    """
    Firma los datos con el DNIe usando la clave privada seleccionada.
    """
    mech_const = choose_sign_mechanism(lib, slot)  # devuelve la constante entera
    mech = PyKCS11.Mechanism(mech_const, None)    # crea objeto Mechanism
    signature = bytes(session.sign(private_key, data, mech))
    return signature


def sign_bytes_with_dnie(pin, data):
    """
    Flujo completo: carga librería OpenSC, abre sesión, login, firma y devuelve certificado y firma.
    """
    PKCS11_PATH = r"C:\Program Files\OpenSC Project\OpenSC\pkcs11\opensc-pkcs11.dll"

    lib = PyKCS11.PyKCS11Lib()
    lib.load(PKCS11_PATH)

    # Elegimos el primer slot con token
    slots = lib.getSlotList(tokenPresent=True)
    if not slots:
        raise Exception("No se detectó ningún DNIe conectado")
    slot = slots[0]

    # Abrimos sesión y hacemos login
    session = lib.openSession(slot)
    session.login(pin)

    # Buscamos la clave privada (suponiendo que hay solo una)
    priv_keys = session.findObjects([(PyKCS11.CKA_CLASS, PyKCS11.CKO_PRIVATE_KEY)])
    if not priv_keys:
        raise Exception("No se encontró clave privada en el DNIe")
    private_key = priv_keys[0]

    # Firmamos los datos
    signature = sign_data_with_dnie(lib, slot, session, private_key, data)

    # Obtenemos certificado (primer objeto CKO_CERTIFICATE)
    certs = session.findObjects([(PyKCS11.CKA_CLASS, PyKCS11.CKO_CERTIFICATE)])
    if not certs:
        raise Exception("No se encontró certificado en el DNIe")
    cert_der = bytes(session.getAttributeValue(certs[0], [PyKCS11.CKA_VALUE])[0])

    # Logout y cierre de sesión
    session.logout()
    session.closeSession()

    return signature, cert_der