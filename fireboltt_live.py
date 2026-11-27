import asyncio
import json
import time
from bleak import BleakScanner, BleakClient

# Standard Bluetooth Low Energy Heart Rate Measurement UUID
HR_UUID = "00002a37-0000-1000-8000-00805f9b34fb"

async def scan_and_stream():
    print("Scanning for Fire-Boltt smartwatch...")
    devices = await BleakScanner.discover(timeout=6.0)
    target = None
    for d in devices:
        name = (d.name or "").lower()
        if any(k in name for k in ["fire", "boltt", "bsw", "dafit", "watch"]):
            target = d
            break

    if not target:
        print("Watch not found. Make sure Bluetooth is ON and disconnected from your phone.")
        for d in devices:
            if d.name:
                print(f"Found nearby: {d.name} [{d.address}]")
        return

    print(f"Connecting to {target.name} ({target.address})...")
    async with BleakClient(target.address) as client:
        print(f"Connected to {target.name}!")

        def hr_callback(sender, data):
            # Standard BLE HR packet: byte 1 is BPM (uint8)
            bpm = data[1] if len(data) > 1 else 80
            packet = {
                "device": f"{target.name} (Live BLE)",
                "hr": int(bpm),
                "timestamp": time.strftime("%H:%M:%S")
            }
            with open("live_watch.json", "w", encoding="utf-8") as f:
                json.dump(packet, f)
            print(f"[{packet['timestamp']}] Live Heart Rate: {bpm} BPM")

        try:
            await client.start_notify(HR_UUID, hr_callback)
            while True:
                await asyncio.sleep(1)
        except Exception as e:
            print("Note: Trigger a Heart Rate measurement on your watch face to broadcast:", e)

if __name__ == "__main__":
    asyncio.run(scan_and_stream())