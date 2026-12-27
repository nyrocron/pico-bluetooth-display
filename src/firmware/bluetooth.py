import asyncio

from firmware.layout import LAYOUTS

SERVICE = 'f0b10000-7445-43ac-86ab-5caae741ea30'
COMMAND = 'f0b10001-7445-43ac-86ab-5caae741ea30'


def handle(layout, packet):
    if len(packet) > 32 or any(c < 32 or c > 126 for c in packet):
        return b'ERR'
    message = packet.decode()
    if message == 'layouts':
        return ','.join(LAYOUTS).encode()
    if message == 'slots':
        return ','.join(layout.rows).encode()
    if message.startswith('select ') and layout.select(message[7:]):
        return b'OK'
    if '=' in message:
        slot, value = message.split('=', 1)
        label = slot.startswith('label ')
        if layout.update(slot[6:] if label else slot, value, label):
            return b'OK'
    return b'ERR'


async def serve(layout):
    import aioble
    import bluetooth

    service = aioble.Service(bluetooth.UUID(SERVICE))
    command = aioble.BufferedCharacteristic(
        service, bluetooth.UUID(COMMAND), write=True, notify=True,
        capture=True, max_len=33,
    )
    aioble.register_services(service)
    while True:
        async with await aioble.advertise(
            250_000, name='PicoOLED', services=[bluetooth.UUID(SERVICE)]
        ) as connection:
            while connection.is_connected():
                try:
                    sender, packet = await command.written(timeout_ms=500)
                except asyncio.TimeoutError:
                    continue
                if sender is connection and connection.is_connected():
                    reply = handle(layout, packet)
                    try:
                        command.notify(connection, reply)
                    except OSError:
                        break