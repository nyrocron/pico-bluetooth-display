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
        self.assertEqual(self.layout.values, dict.fromkeys('abc', ''))
        handle(self.layout, b'b=123')
        handle(self.layout, b'label a=Main')
        handle(self.layout, b'a=abcdefghijklmnopq')
        self.assertEqual(self.layout.values['a'], 'abcdefghijklmnop')
        self.display.text.assert_any_call('abcde', 4, 13, 1)
        self.display.reset_mock()
        handle(self.layout, b'a=A')
        self.display.text.assert_any_call('Main', 2, 2, 1)
        self.display.fill.assert_called_once_with(0)
        self.display.text.assert_any_call('A', 52, 13, 1)
        self.display.text.assert_any_call('123', 20, 53, 1)
        self.assertEqual(self.display.fill_rect.call_count, 64)
        self.display.show.assert_called_once_with()
        for packet in (b'bad=x', b'label z=x', b'select bad', b'a=\xff', b'a=' + b'x' * 31):
            self.assertEqual(handle(self.layout, packet), b'ERR')
        self.assertEqual(self.layout.values['a'], 'A')
        self.assertEqual(handle(self.layout, b'select 11'), b'OK')
        self.assertEqual(self.layout.values, {'a': '', 'b': ''})
        self.assertEqual(self.layout.labels['a'], 'A')
        self.assertEqual(handle(self.layout, b'c=B'), b'ERR')

    def test_grids(self):
        for name in handle(self.layout, b'layouts').split(b','):
            self.assertEqual(handle(self.layout, b'select ' + name), b'OK')
            self.assertLessEqual(len(handle(self.layout, b'slots')), 20)
            for slot in self.layout.values:
                self.layout.values[slot] = '8' * 16
            self.display.reset_mock()
            self.layout.draw()
            for cell, call in zip(self.layout.rows.values(), self.display.text.call_args_list[1::2], strict=True):
                x, y, width, height, scale = cell
                text, left, top, _ = call.args
                self.assertTrue(x < left < left + len(text) * 8 * scale <= x + width <= 128)
                self.assertTrue(y + 10 <= top < top + 8 * scale <= y + height <= 64)

    async def test_demo(self):
        self.assertEqual(host.SERVICE, SERVICE)
        client = AsyncMock()

        def write(uuid, data, response):
            self.assertEqual(uuid, COMMAND)
            self.assertTrue(response)
            client.start_notify.call_args.args[1](uuid, handle(self.layout, data))

        client.write_gatt_char.side_effect = write
        data = host.readings({'Children': [
            {'Text': 'CPU Total', 'Value': '42,1 %'},
            {'Text': 'GPU Core', 'Value': '100 %'},
            {'Text': 'Memory', 'Value': '30 %'},
            {'Text': 'CPU Package', 'Value': '122 °F'},
            {'Text': 'GPU Core', 'Value': '63 °C'},
        ]})
        self.assertEqual(host.readings({}), dict.fromkeys('abcde', '--'))
        with patch.object(host, 'sample', return_value=data), patch.object(asyncio, 'sleep', side_effect=[None, asyncio.CancelledError]):
            with self.assertRaises(asyncio.CancelledError):
                await host.demo(client)
        self.assertEqual(self.layout.labels, host.LABELS)
        self.assertEqual(self.layout.values, dict(a='42%', b='100%', c='30%', d='50C', e='63C'))
        self.assertEqual(client.write_gatt_char.await_count, 13)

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
        command.notify.assert_called_once_with(connection, b'12,11,22,33,1,21,32')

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