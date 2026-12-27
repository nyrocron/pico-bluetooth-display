import asyncio
import unittest
from unittest.mock import AsyncMock, Mock, patch

from firmware.bluetooth import COMMAND, SERVICE, handle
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