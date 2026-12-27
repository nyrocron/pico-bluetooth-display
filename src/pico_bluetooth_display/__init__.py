import asyncio
import json
import re
from urllib.request import urlopen

SERVICE = 'f0b10000-7445-43ac-86ab-5caae741ea30'
COMMAND = 'f0b10001-7445-43ac-86ab-5caae741ea30'


LABELS = dict(zip('abcde', ('CPU', 'GPU', 'RAM', 'CPU TMP', 'GPU TMP')))


def readings(tree):
    sensors = {}

    def visit(node):
        value = node.get('Value') or ''
        match = re.fullmatch(r'(-?\d+(?:[.,]\d+)?)\s*(%|°C|°F)', value)
        if match:
            number = float(match[1].replace(',', '.'))
            if match[2] == '°F':
                number = (number - 32) * 5 / 9
            unit = '%' if match[2] == '%' else 'C'
            sensors.setdefault((node.get('Text'), unit), f'{number:.0f}{unit}')
        for child in node.get('Children', []):
            visit(child)

    visit(tree)
    return {
        'a': sensors.get(('CPU Total', '%'), '--'),
        'b': sensors.get(('GPU Core', '%'), sensors.get(('D3D 3D', '%'), '--')),
        'c': sensors.get(('Memory', '%'), '--'),
        'd': sensors.get(('CPU Package', 'C'), sensors.get(('Core (Tctl/Tdie)', 'C'), '--')),
        'e': sensors.get(('GPU Core', 'C'), '--'),
    }


def sample():
    try:
        with urlopen('http://127.0.0.1:8085/data.json', timeout=3) as response:
            return readings(json.load(response))
    except (OSError, ValueError) as error:
        print(f'Check Libre Hardware Monitor web server: {error}')
        return dict.fromkeys(LABELS, '--')


async def demo(client):
    replies = asyncio.Queue()
    await client.start_notify(COMMAND, lambda _, data: replies.put_nowait(data))

    async def request(message):
        await client.write_gatt_char(COMMAND, message.encode('ascii'), response=True)
        reply = (await asyncio.wait_for(replies.get(), 5)).decode('ascii')
        print(f'{message} -> {reply}')
        if reply == 'ERR':
            raise RuntimeError(f'Display rejected {message}')
        return reply

    if '32' not in (await request('layouts')).split(','):
        raise RuntimeError('Missing layout 32')
    await request('select 32')
    if not set(LABELS).issubset((await request('slots')).split(',')):
        raise RuntimeError('Missing monitor slots')
    for slot, label in LABELS.items():
        await request(f'label {slot}={label}')
    previous = {}
    while True:
        current = await asyncio.to_thread(sample)
        for slot, value in current.items():
            if previous.get(slot) != value:
                await request(f'{slot}={value}')
        previous = current
        await asyncio.sleep(1)


async def connect():
    from bleak import BleakClient, BleakScanner

    device = await BleakScanner.find_device_by_filter(
        lambda _, advertisement: SERVICE in advertisement.service_uuids, timeout=15
    )
    if device is None:
        raise RuntimeError('No PicoOLED service found')
    async with BleakClient(device, timeout=60) as client:
        await demo(client)


def main() -> None:
    try:
        asyncio.run(connect())
    except KeyboardInterrupt:
        pass
