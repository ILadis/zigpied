
import sys, os.path
import logging
import asyncio

import zigpied
import zigpied.devices
import zigpied.metrics
import zigpied.web

def run():
    asyncio.run(main())

async def main():
    logging.basicConfig(level=logging.INFO, stream=sys.stdout, format='%(asctime)s [%(levelname)9s] --- %(name)s: %(message)s')

    controller = await zigpied.Controller({
        'database_path': 'zigbee.db',
        'device': { 'path': '/dev/ttyUSB0' },
    }) if os.path.exists('/dev/ttyUSB0') else zigpied.NoopController()

    repository = zigpied.metrics.Repository('metrics.db')

    observer = zigpied.metrics.Observer(repository)
    observer.observe(controller)

    event = asyncio.Event()

    scale = zigpied.devices.Sinocare('cf:e5:25:24:19:1b')

    scanner = zigpied.devices.Scanner(repository)
    scanner.register(scale.handler)

    console = zigpied.Console({
        'controller': controller,
        'scanner': scanner,
    })

    handlers = zigpied.web.Handlers()

    server = zigpied.web.Server()
    server.register('POST', '/permit-join', handlers.permit_join, controller)
    server.register('GET',  '/devices', handlers.list_devices, controller)
    server.register('GET',  '/devices/{ieee}/inputs', handlers.device_inputs, controller)
    server.register('GET',  '/devices/{ieee}/bindings', handlers.device_bindings, controller)
    server.register('GET',  '/metrics', handlers.query_metrics, repository, stream=True)
    server.register('GET',  '/console', handlers.repl_console, console, websocket=True)
    server.register('POST', '/stop', handlers.stop_signal, event)

    await server.start(host='127.0.0.1', port=8089)
    await scanner.start()

    try:
        await event.wait()
    except:
        pass

    await scanner.stop()
    await server.stop()
    await controller.shutdown()
    repository.close()

if __name__ == '__main__':
    run()
