import zigpied.web

import unittest
import json

from utils import add_device, fetch, noop_controller

class DeviceOutputsApiTest(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.controller = noop_controller({
            'database_path': ':memory:',
            'device': { 'path': '/dev/ttyUSB0' },
        })

        handlers = zigpied.web.Handlers()

        self.server = zigpied.web.Server()
        self.server.register('GET', '/devices/{ieee}/outputs', handlers.device_outputs, self.controller)

        await self.server.start('localhost', 8080)

    async def asyncTearDown(self):
        await self.server.stop()
        await self.controller.shutdown()

    async def test_list_device_outputs_with_commands(self):
        # arrange
        endpoint, device = add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')
        endpoint.add_output_cluster(0x0006)

        # act
        api = await fetch( 'GET', 'http://localhost:8080/devices/01:02:03:04:05:06:07:08/outputs')
        outputs = json.loads(api.read() or '[]')

        # assert
        self.assertEqual(200, api.status)
        self.assertEqual(1, len(outputs))
        self.assertEqual(1, outputs[0]['endpoint'])
        self.assertEqual(0x0006, outputs[0]['cluster'])
        self.assertIn({'id': 0x00, 'name': 'off'}, outputs[0]['commands'])
        self.assertIn({'id': 0x01, 'name': 'on'}, outputs[0]['commands'])
        self.assertIn({'id': 0x02, 'name': 'toggle'}, outputs[0]['commands'])

if __name__ == '__main__':
    unittest.main()
