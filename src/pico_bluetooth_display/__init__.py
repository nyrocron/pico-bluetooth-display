import asyncio

SERVICE = 'f0b10000-7445-43ac-86ab-5caae741ea30'
COMMAND = 'f0b10001-7445-43ac-86ab-5caae741ea30'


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

    if 'music' not in (await request('layouts')).split(','):
        raise RuntimeError('Missing music layout')
    await request('select music')
    if not {'title', 'time'}.issubset((await request('slots')).split(',')):
        raise RuntimeError('Missing music slots')
    await request('title=Night Drive')
    seconds = 0
    while True:
        await request(f'time={seconds // 60}:{seconds % 60:02d}')
        await asyncio.sleep(1)
        seconds += 1


async def connect():
    from bleak import BleakClient, BleakScanner

    device = await BleakScanner.find_device_by_filter(
        lambda _, advertisement: SERVICE in advertisement.service_uuids, timeout=15
    )
    if device is None:
        raise RuntimeError('No PicoOLED service found')
    async with BleakClient(device, pair=True, timeout=60) as client:
        await demo(client)


def main() -> None:
    try:
        asyncio.run(connect())
    except KeyboardInterrupt:
        pass
