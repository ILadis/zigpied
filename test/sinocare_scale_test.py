import unittest

from types import SimpleNamespace

import zigpied.devices
import zigpied.metrics

from utils import noop_discoverer


class SinocareScaleTest(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.discoveries = list()
        self.repository = zigpied.metrics.Repository(':memory:')
        self.scanner = zigpied.devices.Scanner(self.repository, noop_discoverer(self.discoveries))

    async def asyncTearDown(self):
        self.repository.close()

    async def test_reporting_weight_after_scale_reset(self):
        # arrange
        sinocare = zigpied.devices.Sinocare('cf:e5:25:24:19:1b')

        weight_1800  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x08\x07\x00\x00\x00\x00\x00\x0F'
        weight_1850  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x3A\x07\x00\x00\x00\x00\x00\x3D'
        weight_1900  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x6C\x07\x00\x00\x00\x00\x00\x6B'
        weight_1950  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x9E\x07\x00\x00\x00\x00\x00\x99'
        weight_2000  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\xD0\x07\x00\x00\x00\x00\x00\xD7'
        weight_2042  = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\xFA\x07\x00\x00\x00\x00\x00\xFD'
        weight_reset = b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'

        self.discoveries.extend([
            (sinocare.address, { 0x0000: weight_1800  }),
            (sinocare.address, { 0x0000: weight_1850  }),
            (sinocare.address, { 0x0000: weight_1900  }),
            (sinocare.address, { 0x0000: weight_1950  }),
            (sinocare.address, { 0x0000: weight_2000  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_2042  }),
            (sinocare.address, { 0x0000: weight_reset }),
        ])

        # act
        self.scanner.register(sinocare.handler)
        await self.scanner.start()

        log = self.repository.query().fetchone()

        # assert
        self.assertIsNotNone(log)
        self.assertEqual('cf:e5:25:24:19:1b', str(log.address))
        self.assertEqual('weight.measured_value', str(log.metric))
        self.assertEqual(20.42, float(log.value))

if __name__ == '__main__':
    unittest.main()
