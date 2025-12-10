# state_contacts.py
class ContactBook:
    def __init__(self):
        self._contacts = {}  # fp -> info

    def add_contact(self, fp: str, name: str, ip: str, port: int, pubkey: str):
        """Añade un contacto completamente."""
        self._contacts[fp] = {
            "name": name,
            "addr": (ip, port),
            "pubkey": pubkey
            
        }

    def remove_contact_by_name(self, name: str):
        """Elimina un contacto según su nombre."""
        to_delete = None
        for fp, info in self._contacts.items():
            if info["name"].lower() == name.lower():
                to_delete = fp
                break
        if not to_delete:
            raise ValueError("Contacto no encontrado")
        del self._contacts[to_delete]

    def get_contact_by_fp(self, fp: str):
        """Devuelve el contacto si existe."""
        return self._contacts.get(fp)

    def get_contact_by_name(self, name: str):
        """Devuelve un contacto según el nombre."""
        for fp, info in self._contacts.items():
            if info["name"].lower() == name.lower():
                return fp, info
        return None

    def list_contacts(self):
        """Devuelve todos los contactos como lista."""
        return list(self._contacts.items())

