import runpy
import sys
import types
import unittest
from unittest.mock import Mock, patch


class MainTests(unittest.TestCase):
    def test_shared_spi_wiring(self):
        machine = types.ModuleType('machine')
        machine.Pin = Mock(side_effect=lambda *args, **kwargs: (args, kwargs))
        machine.Pin.OUT = 1
        machine.SPI = Mock()
        display_module = types.ModuleType('firmware.display')
        display_module.SSD1309 = Mock()
        display_module.SSD1309.SPI_SETTINGS = {}
        bluetooth_module = types.ModuleType('firmware.bluetooth')
        bluetooth_module.serve = Mock()
        with patch.dict(sys.modules, {
            'machine': machine,
            'firmware.display': display_module,
            'firmware.bluetooth': bluetooth_module,
        }), patch('asyncio.run'):
            runpy.run_module('firmware.main', run_name='__main__')
        machine.Pin.assert_any_call(17, machine.Pin.OUT, value=1)
        display_module.SSD1309.assert_called_once_with(
            machine.SPI.return_value,
            ((20, machine.Pin.OUT), {}),
            ((21, machine.Pin.OUT), {}),
            ((22, machine.Pin.OUT), {}),
        )