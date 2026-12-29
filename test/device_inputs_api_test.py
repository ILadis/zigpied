import zigpied.web

import unittest
import json

from utils import add_device, fetch, noop_controller

class DeviceInputsApiTest(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.controller = noop_controller({
            'database_path': ':memory:',
            'device': { 'path': '/dev/ttyUSB0' },
        })

        handlers = zigpied.web.Handlers()

        self.server = zigpied.web.Server()
        self.server.register('GET', '/devices/{ieee}/inputs', handlers.device_inputs, self.controller)

        await self.server.start('localhost', 8080)

    async def asyncTearDown(self):
        await self.server.stop()
        await self.controller.shutdown()

    async def test_device_inputs(self):
        # arrange
        endpoint, device = add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')
        cluster = endpoint.add_input_cluster(0x0402)
        cluster.update_attribute('measured_value', 2750)

        # act
        api = await fetch('GET', 'http://localhost:8080/devices/01:02:03:04:05:06:07:08/inputs')
        inputs = json.loads(api.read() or '[]')

        # assert
        self.assertEqual(200, api.status)
        self.assertEqual(1, inputs[0]['endpoint'])
        self.assertEqual(0x0402, inputs[0]['cluster'])
        self.assertEqual(1, len(inputs[0]['attributes']))
        self.assertEqual(0, inputs[0]['attributes'][0]['id'])
        self.assertEqual('temperature.measured_value', inputs[0]['attributes'][0]['name'])
        self.assertEqual(2750, inputs[0]['attributes'][0]['value'])

    async def test_non_existing_device_inputs(self):
        # arrange
        add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')

        # act
        api = await fetch('GET', 'http://localhost:8080/devices/A1:B2:C3:D4:E5:F6:F7:F8/inputs')

        # assert
        self.assertEqual(404, api.status)

    async def test_malformed_device_address(self):
        # arrange
        add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')

        # act
        api = await fetch('GET', 'http://localhost:8080/devices/01-02-03-04-05-06-07-08/inputs')

        # assert
        self.assertEqual(404, api.status)

if __name__ == '__main__':
    unittest.main()
