
import zigpied
import zigpied.metrics
import zigpy.types as types

import unittest
import json

from utils import noop_controller, add_device

class ControllerObserverTest(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.repository = zigpied.metrics.Repository(':memory:')

        self.controller = noop_controller({
            'database_path': ':memory:',
            'device': { 'path': '/dev/ttyUSB0' },
        })

        observer = zigpied.metrics.Observer(self.repository)
        observer.observe(self.controller)

        await self.controller.initialize(auto_form=False)

    async def asyncTearDown(self):
        await self.controller.shutdown()
        self.repository.close()

    async def test_observing_temperature_measurement_packet(self):
        # arrange
        endpoint, address = add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')
        endpoint.add_input_cluster(0x0402) # temperature measurement

        data = b'\x10\x00\x0A\x00\x00\x29\xBE\x0A'
        #          ^ frame control (global command, direction: server to client)
        #              ^ sequence number
        #                  ^ command id (10 = attribution report)
        #                      ^ attribute id (0 = measured value)
        #                              ^ attr value (data type + value)

        packet = types.ZigbeePacket(
            src=address, src_ep=0x1,
            dst=address, dst_ep=0x1,
            tsn=self.controller.get_sequence(),
            profile_id=260,
            cluster_id=0x0402,
            data=types.SerializableBytes(data))

        # act
        self.controller.device_initialized(endpoint.device)
        self.controller.packet_received(packet)

        log = self.repository.query().fetchone()

        # assert
        self.assertIsNotNone(log)
        self.assertEqual('01:02:03:04:05:06:07:08', str(log.address))
        self.assertEqual('temperature.measured_value', str(log.metric))
        self.assertEqual(2750, int(log.value))

    async def test_observing_co2_concentration_packet(self):
        # arrange
        endpoint, address = add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')
        endpoint.add_input_cluster(0x040D) # carbon dioxide concentration

        data = b'\x10\x00\x0A\x00\x00\x39\x00\x00\xAC\x41'
        #                                      ^ attr data type (0 = single-precision)
        #                                          ^ attr data value (float: 21.5)

        packet = types.ZigbeePacket(
            src=address, src_ep=0x1,
            dst=address, dst_ep=0x1,
            tsn=self.controller.get_sequence(),
            profile_id=260,
            cluster_id=0x040D,
            data=types.SerializableBytes(data))

        # act
        self.controller.device_initialized(endpoint.device)
        self.controller.packet_received(packet)

        log = self.repository.query().fetchone()

        # assert
        self.assertIsNotNone(log)
        self.assertEqual('01:02:03:04:05:06:07:08', str(log.address))
        self.assertEqual('carbon_dioxide_concentration.measured_value', str(log.metric))
        self.assertEqual(21.5, float(log.value))

    async def test_observing_unknown_cluster_packet(self):
        # arrange
        endpoint, address = add_device(self.controller, '01:02:03:04:05:06:07:08', 'ABCD')
        endpoint.add_input_cluster(0x1234)

        data = b'\x10\x00\x0A\x34\x12\x29\xBE\x0A'

        packet = types.ZigbeePacket(
            src=address, src_ep=0x1,
            dst=address, dst_ep=0x1,
            tsn=self.controller.get_sequence(),
            profile_id=260,
            cluster_id=0x1234,
            data=types.SerializableBytes(data))

        # act
        self.controller.device_initialized(endpoint.device)
        self.controller.packet_received(packet)

        log = self.repository.query().fetchone()

        # assert
        self.assertIsNotNone(log)
        self.assertEqual('01:02:03:04:05:06:07:08', str(log.address))
        self.assertEqual('unknown.unknown', str(log.metric))
        self.assertEqual(2750, int(log.value))

if __name__ == '__main__':
    unittest.main()
