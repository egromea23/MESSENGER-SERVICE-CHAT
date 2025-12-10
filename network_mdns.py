class MDNSService:
    def __init__(self, service_name):
        self.service = service_name

    async def start(self):
        print("[*] mDNS anunciado:", self.service)
        # TODO: usar zeroconf para anunciar servicio
