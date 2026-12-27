import asyncio
import builtins
import sys
import types
import unittest
from unittest.mock import AsyncMock, Mock, patch

from firmware.bluetooth import COMMAND, SERVICE, handle, serve
from firmware.layout import Layout
import pico_bluetooth_display as host


class DisplayTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.display = Mock()
        self.layout = Layout(self.display)

    def test_updates(self):
        self.assertEqual(self.layout.values, {'title': '', 'time': ''})
        handle(self.layout, b'title=abcdefghijklmnopq')
        self.assertEqual(self.layout.values['title'], 'abcdefghijklmnop')
        self.display.reset_mock()
        handle(self.layout, b'title=A')
        self.display.fill.assert_called_once_with(0)
        self.display.text.assert_any_call('A', 0, 12, 1)
        self.display.show.assert_called_once_with()
        for packet in (b'bad=x', b'select bad', b'title=\xff', b'title=' + b'x' * 27):
            self.assertEqual(handle(self.layout, packet), b'ERR')
        self.assertEqual(self.layout.values['title'], 'A')
        self.assertEqual(handle(self.layout, b'select status'), b'OK')
        self.assertEqual(self.layout.values, {'name': '', 'value': ''})
        self.assertEqual(handle(self.layout, b'title=B'), b'ERR')

    async def test_demo(self):
        self.assertEqual(host.SERVICE, SERVICE)
        client = AsyncMock()

        def write(uuid, data, response):
            self.assertEqual(uuid, COMMAND)
            self.assertTrue(response)
            client.start_notify.call_args.args[1](uuid, handle(self.layout, data))

        client.write_gatt_char.side_effect = write
        with patch.object(asyncio, 'sleep', side_effect=[None, asyncio.CancelledError]):
            with self.assertRaises(asyncio.CancelledError):
                await host.demo(client)
        self.assertEqual(self.layout.values, {'title': 'Night Drive', 'time': '0:01'})

    async def test_serve_starts_without_bond_configuration(self):
        aioble = types.ModuleType('aioble')
        aioble.Service = Mock()
        aioble.BufferedCharacteristic = Mock()
        aioble.register_services = Mock()
        aioble.advertise = AsyncMock(side_effect=asyncio.CancelledError)
        bluetooth = types.ModuleType('bluetooth')
        bluetooth.UUID = lambda value: value
        bluetooth.BLE = Mock(side_effect=AssertionError('unexpected BLE configuration'))
        with patch.dict(sys.modules, {'aioble': aioble, 'bluetooth': bluetooth}):
            with self.assertRaises(asyncio.CancelledError):
                await serve(self.layout)
        aioble.advertise.assert_awaited_once()

    async def test_serve_recovers_from_idle_timeout_without_builtin_timeout_error(self):
        connection = Mock()
        connection.is_connected.return_value = True
        context = AsyncMock()
        context.__aenter__.return_value = connection
        command = Mock()
        command.written = AsyncMock(side_effect=[
            asyncio.TimeoutError(), (connection, b'layouts'), asyncio.CancelledError(),
        ])
        aioble = types.ModuleType('aioble')
        aioble.Service = Mock()
        aioble.BufferedCharacteristic = Mock(return_value=command)
        aioble.register_services = Mock()
        aioble.advertise = AsyncMock(return_value=context)
        bluetooth = types.ModuleType('bluetooth')
        bluetooth.UUID = lambda value: value
        namespace = dict(serve.__globals__)
        namespace['__builtins__'] = dict(vars(builtins))
        del namespace['__builtins__']['TimeoutError']
        board_serve = types.FunctionType(serve.__code__, namespace)
        with patch.dict(sys.modules, {'aioble': aioble, 'bluetooth': bluetooth}):
            with self.assertRaises(asyncio.CancelledError):
                await board_serve(self.layout)
        command.notify.assert_called_once_with(connection, b'music,status')

    async def test_connect_does_not_request_pairing(self):
        bleak = types.ModuleType('bleak')
        device = object()
        bleak.BleakScanner = Mock()
        bleak.BleakScanner.find_device_by_filter = AsyncMock(return_value=device)
        client = AsyncMock()
        bleak.BleakClient = Mock(return_value=client)
        with patch.dict(sys.modules, {'bleak': bleak}), patch.object(host, 'demo', new_callable=AsyncMock):
            await host.connect()
        bleak.BleakClient.assert_called_once_with(device, timeout=60)