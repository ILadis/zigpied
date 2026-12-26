
import logging
import time

def bleak_discovery(callback):
    from bleak import BleakScanner
    return BleakScanner(callback)

class Scanner:

    def __init__(self, repository, discoverer=bleak_discovery):
        self.logger = logging.getLogger(__name__)
        self.repository = repository
        self.discoverer = discoverer
        self.handlers = list()
        self.discovery = None

    def register(self, handler, *context):
        def callback(device, advertising):
            try:
                return handler(device, advertising, *context)
            except Exception as exception:
                self.logger.error(exception, exc_info=True)

        self.handlers.append(callback)

    async def start(self):
        if self.discovery is not None:
            return False

        def store(device, result):
            address = device.address.lower()
            attribute, value = result
            timestamp = int(time.time())
            self.repository.append(address, attribute, value, timestamp)

        def discovered(device, advertising):
            for handler in self.handlers:
                result = handler(device, advertising)
                if result is not None:
                    store(device, result)

        discovery = self.discoverer(discovered)

        try:
            await discovery.start()
            self.discovery = discovery
        except Exception as exception:
            self.logger.error(exception, exc_info=True)

        return self.discovery is not None

    async def stop(self):
        if self.discovery is None:
            return False

        try:
            await self.discovery.stop()
        except Exception as exception:
            self.logger.error(exception, exc_info=True)

        self.discovery = None
        return True
