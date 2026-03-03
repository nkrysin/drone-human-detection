'''

Минимальный TCP сервер для DJI H.264 видео.

Необходим TCP-Server который будет работать локально на Lenovo
Схема подключения следующая Server - Windows Hotspot <- Android + RC-N2
Это тестовый вариант для проверки соединения и прием того, что
отсылает клиент: 4 байта длины + сырые H.264 NAL-чанки

Пример TCP-пакета:

    TCP STREAM PROTOCOL:

    HEADER (12 bytes):
      0–3  : uint32 payload_length (big endian)
      4    : uint8  is_keyframe (1=yes, 0=no)
      5–7  : reserved = 0x00 00 00
      8–11 : uint32 timestampMs (big endian)

    PAYLOAD:
      payload_length bytes raw H.264 NAL (Annex-B)

    RECEIVER MUST:
      - read 12-byte header exactly
      - parse lengths
      - read payload exactly
      - pass payload to H.264 decoder
'''

import socket
import struct
from typing import Callable
from app.cfg.app_classes import RawPacket, VideoSourceConfig


class TCPReceiver:
    def __init__(self, config: VideoSourceConfig):
        self.config = config
        self.packet_index = 0

    @property
    def host(self):
        return self.config.video_path

    @property
    def port(self):
        return self.config.video_port

    def _recieve(self, conn, size):
        data = b""
        while len(data) < size:
            chunk = conn.recv(size - len(data))
            if not chunk:
                raise ConnectionError("Disconnected")
            data += chunk
        return data

    def run(self, on_packet: Callable[[RawPacket], bool]):
        # TCP сервер
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(1)

        try:
            while True:
                print(f"[TCP SERVER] Waiting for connection on {self.host}:{self.port}...")
                connection, address = server.accept()
                print(f"[TCP SERVER] Connected: {address}")

                try:
                    while True:
                        # Читаем 12-байтовый заголовок
                        header = self._recieve(connection, 12)
                        if not header:
                            break

                        # Парсим заголовок
                        payload_len = struct.unpack(">I", header[0:4])[0]
                        is_keyframe = bool(header[4])
                        timestamp = struct.unpack(">I", header[8:12])[0]

                        # Читаем payload
                        payload = self._recieve(connection, payload_len)
                        if not payload:
                            break

                        self.packet_index += 1

                        packet = RawPacket(
                            payload=payload,
                            timestamp_ms=timestamp,
                            is_keyframe=is_keyframe
                        )

                        if not on_packet(packet):
                            return
                except ConnectionError:
                    print("[TCP SERVER] Client disconnected")
                finally:
                    connection.close()
                    print(f"[TCP SERVER] Connection closed. Packets: {self.packet_index}")

        except KeyboardInterrupt:
            print("\n[TCP SERVER] Shutting down...")
        finally:
            server.close()
            print("[TCP SERVER] Server closed")