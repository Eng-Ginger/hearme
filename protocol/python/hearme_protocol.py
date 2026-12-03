"""HearMe BLE packet codec (Python reference implementation).

Layout is defined in protocol/SPEC.md. This file is the reference that
generates protocol/test_vectors.json; the C and TypeScript codecs must
produce byte-identical output for every vector.
"""
from __future__ import annotations

import hashlib
import hmac
import struct
from dataclasses import dataclass, field
from typing import Optional

COMPANY_ID = 0xFFFF          # Bluetooth SIG "test / internal use" company identifier
VERSION = 1
EPOCH_SECONDS = 600          # rolling ID + MAC epoch length (10 min)
MAC_LEN = 4
HEADER_LEN = 8
POS_LEN = 8
MAX_BODY = 27                # 31 - (len, type 0xFF, company id 2 bytes)
SPEC_REVISION = "1.1"        # v1.1 = v1 packet + scan response with the service UUID

# HearMe 128-bit service UUID (random v4, not SIG-assigned), carried only in the
# SCAN RESPONSE so the main advertising packet stays byte-identical to v1.
SERVICE_UUID = "4f2a6c1e-7d3b-4e9a-9c51-8b0d2e6f3a71"
SERVICE_UUID_LE = bytes.fromhex(SERVICE_UUID.replace("-", ""))[::-1]  # on-air byte order
AD_UUID128_INCOMPLETE = 0x06
AD_UUID128_COMPLETE = 0x07
SCAN_RESPONSE_LEN = 18       # len 0x11, type 0x07, 16 UUID bytes
AD_TX_POWER = 0x0A           # TX Power Level AD: 1 signed byte, dBm
SCAN_RESPONSE_TX_LEN = 21    # UUID AD (18) + TX Power Level AD (3)

TYPES = ["e_bike", "e_scooter", "tuk_tuk", "car", "bus", "bus_stop",
         "crossing", "school_zone", "motorcycle", "pedestrian"]
TYPE_CODE = {name: i for i, name in enumerate(TYPES)}
INFRA_TYPES = {"bus_stop", "crossing", "school_zone"}

# Two-way warning (v1.3, opt-in): anonymous "vulnerable pedestrian" beacon, type 9. No position, no
# speed/heading, flags 0; one byte of pedestrian flags. Its MAC uses this PUBLIC key (integrity only,
# anyone can send it): SHA-256("HearMe public pedestrian key v1").
PED_LOW_VISION = 0x01      # the sender is blind or has low vision
PED_CROSSING_NOW = 0x02    # the user pressed "I'm crossing"
PED_AT_CROSSING = 0x04     # the phone hears a crossing beacon nearby
PEDESTRIAN_KEY = hashlib.sha256(b"HearMe public pedestrian key v1").digest()

FLAG_BRAKING = 0x01
FLAG_GPS_VALID = 0x02
FLAG_HAS_POSITION = 0x04
FLAG_REVERSING = 0x08

DOORS = ["front", "middle", "rear", "unknown"]
SPEED_UNKNOWN = 0xFF
HEADING_UNKNOWN = 0xFF


class DecodeError(ValueError):
    pass


@dataclass
class Packet:
    type: str
    rolling_id: str                   # 8 hex chars
    speed_raw: int = SPEED_UNKNOWN    # 0.1 m/s units, 255 = unknown
    heading_raw: int = HEADING_UNKNOWN  # degrees / 2, 255 = unknown
    braking: bool = False
    gps_valid: bool = False
    reversing: bool = False
    lat_e7: Optional[int] = None
    lon_e7: Optional[int] = None
    route: str = ""                   # bus only
    door: str = "unknown"             # bus only
    ramp: bool = False                # bus only
    short_code: int = 0               # infrastructure only
    name: str = ""                    # infrastructure only
    ped_flags: int = 0                # pedestrian only (PED_*)
    mac: str = ""                     # filled by decode
    version: int = VERSION

    # convenience accessors -------------------------------------------------
    @property
    def speed_mps(self) -> Optional[float]:
        return None if self.speed_raw == SPEED_UNKNOWN else self.speed_raw / 10.0

    @property
    def heading_deg(self) -> Optional[float]:
        return None if self.heading_raw == HEADING_UNKNOWN else self.heading_raw * 2.0

    @property
    def has_position(self) -> bool:
        return self.lat_e7 is not None and self.lon_e7 is not None

    def fields(self) -> dict:
        """Canonical dict used in test vectors (raw integers only)."""
        d = {
            "type": self.type, "rolling_id": self.rolling_id,
            "speed_raw": self.speed_raw, "heading_raw": self.heading_raw,
            "braking": self.braking, "gps_valid": self.gps_valid,
            "reversing": self.reversing,
            "lat_e7": self.lat_e7, "lon_e7": self.lon_e7,
        }
        if self.type == "bus":
            d.update(route=self.route, door=self.door, ramp=self.ramp)
        if self.type in INFRA_TYPES:
            d.update(short_code=self.short_code, name=self.name)
        if self.type == "pedestrian":
            d.update(ped_flags=self.ped_flags)
        return d


def speed_to_raw(mps: Optional[float]) -> int:
    if mps is None:
        return SPEED_UNKNOWN
    return max(0, min(254, int(mps * 10.0 + 0.5)))


def heading_to_raw(deg: Optional[float]) -> int:
    if deg is None:
        return HEADING_UNKNOWN
    return int((deg % 360.0) / 2.0 + 0.5) % 180


ADAPTIVE_MIN_MS, ADAPTIVE_MAX_MS = 100, 250   # 10 Hz .. 4 Hz


def adaptive_interval_ms(neighbours: int) -> int:
    """Optional adaptive advertising (SPEC 'Busy junctions'): a beacon that hears `neighbours` other
    HearMe vehicle beacons in the last 3 s advertises every neighbours x 0.64 ms, clamped to 100-250 ms,
    which keeps the load per channel near 0.5 packets per 320 us airtime (sim/stress.py)."""
    return min(ADAPTIVE_MAX_MS, max(ADAPTIVE_MIN_MS, (max(0, neighbours) * 64 + 50) // 100))


def epoch_of(unix_s: float) -> int:
    return int(unix_s // EPOCH_SECONDS) & 0xFFFFFFFF


def rolling_id_for(device_secret: bytes, epoch: int) -> str:
    """Rolling anonymous ID: first 4 bytes of HMAC(device_secret, 'HMid'||epoch)."""
    return hmac.new(device_secret, b"HMid" + struct.pack("<I", epoch),
                    hashlib.sha256).digest()[:4].hex()


def compute_mac(key: bytes, epoch: int, body: bytes) -> bytes:
    msg = b"HMv1" + struct.pack("<IH", epoch, COMPANY_ID) + body
    return hmac.new(key, msg, hashlib.sha256).digest()[:MAC_LEN]


def _ascii_fixed(s: str, n: int) -> bytes:
    b = s.encode("ascii", errors="replace")[:n]
    return b + b"\x00" * (n - len(b))


def encode(p: Packet, key: bytes, epoch: int) -> bytes:
    """Return the manufacturer-specific data *after* the 2-byte company ID."""
    if p.type not in TYPE_CODE:
        raise ValueError("unknown type " + p.type)
    if p.type == "pedestrian" and (p.has_position or p.braking or p.gps_valid or p.reversing
                                   or p.speed_raw != SPEED_UNKNOWN or p.heading_raw != HEADING_UNKNOWN):
        raise ValueError("pedestrian packets carry no position, motion or flags")
    has_pos = p.has_position and p.type not in INFRA_TYPES
    flags = ((FLAG_BRAKING if p.braking else 0) | (FLAG_GPS_VALID if p.gps_valid else 0)
             | (FLAG_HAS_POSITION if has_pos else 0) | (FLAG_REVERSING if p.reversing else 0))
    body = bytearray()
    body.append((VERSION << 4) | TYPE_CODE[p.type])
    body += bytes.fromhex(p.rolling_id)
    body += bytes([flags, p.speed_raw & 0xFF, p.heading_raw & 0xFF])
    if has_pos:
        body += struct.pack("<ii", p.lat_e7, p.lon_e7)
    if p.type == "bus":
        body += _ascii_fixed(p.route, 6)
        body.append((DOORS.index(p.door) & 0x03) | (0x04 if p.ramp else 0))
    elif p.type in INFRA_TYPES:
        body += struct.pack("<H", p.short_code & 0xFFFF) + _ascii_fixed(p.name, 12)
    elif p.type == "pedestrian":
        body.append(p.ped_flags & 0x07)
    out = bytes(body) + compute_mac(key, epoch, bytes(body))
    assert len(out) <= MAX_BODY, len(out)
    return out


def encode_adv(p: Packet, key: bytes, epoch: int) -> bytes:
    """Full legacy advertising data: one manufacturer-specific AD structure."""
    body = encode(p, key, epoch)
    return bytes([len(body) + 3, 0xFF]) + struct.pack("<H", COMPANY_ID) + body


def decode(data: bytes) -> Packet:
    """Decode manufacturer data (after company ID). Does not verify the MAC."""
    if len(data) < HEADER_LEN + MAC_LEN:
        raise DecodeError("too short")
    ver, tcode = data[0] >> 4, data[0] & 0x0F
    if ver != VERSION:
        raise DecodeError("bad version")
    if tcode >= len(TYPES):
        raise DecodeError("bad type")
    t = TYPES[tcode]
    flags = data[5]
    has_pos = bool(flags & FLAG_HAS_POSITION)
    if t in INFRA_TYPES and has_pos:
        raise DecodeError("infrastructure packet with position")
    if t == "pedestrian" and (flags != 0 or data[6] != SPEED_UNKNOWN or data[7] != HEADING_UNKNOWN):
        raise DecodeError("pedestrian packet with position or motion")
    expected = HEADER_LEN + (POS_LEN if has_pos else 0) + MAC_LEN
    if t == "bus":
        expected += 7
    elif t in INFRA_TYPES:
        expected += 14
    elif t == "pedestrian":
        expected += 1
    if len(data) != expected:
        raise DecodeError("bad length")
    p = Packet(type=t, rolling_id=data[1:5].hex(), speed_raw=data[6], heading_raw=data[7],
               braking=bool(flags & FLAG_BRAKING), gps_valid=bool(flags & FLAG_GPS_VALID),
               reversing=bool(flags & FLAG_REVERSING))
    if p.heading_raw != HEADING_UNKNOWN and p.heading_raw >= 180:
        raise DecodeError("bad heading")
    off = HEADER_LEN
    if has_pos:
        p.lat_e7, p.lon_e7 = struct.unpack_from("<ii", data, off)
        off += POS_LEN
    if t == "bus":
        p.route = data[off:off + 6].split(b"\x00")[0].decode("ascii", "replace")
        db = data[off + 6]
        p.door, p.ramp = DOORS[db & 0x03], bool(db & 0x04)
        off += 7
    elif t in INFRA_TYPES:
        p.short_code = struct.unpack_from("<H", data, off)[0]
        p.name = data[off + 2:off + 14].split(b"\x00")[0].decode("ascii", "replace")
        off += 14
    elif t == "pedestrian":
        if data[off] & 0xF8:
            raise DecodeError("reserved pedestrian flags")
        p.ped_flags = data[off]
        off += 1
    p.mac = data[off:off + 4].hex()
    return p


def verify(data: bytes, key: bytes, epoch: int, window: int = 1) -> bool:
    """True if the MAC matches the key for any epoch in [epoch-window, epoch+window]."""
    body, mac = data[:-MAC_LEN], data[-MAC_LEN:]
    return any(hmac.compare_digest(compute_mac(key, (epoch + d) & 0xFFFFFFFF, body), mac)
               for d in range(-window, window + 1))


def parse_adv(adv: bytes) -> Optional[bytes]:
    """Walk AD structures; return HearMe manufacturer data (after company ID) or None."""
    i = 0
    while i < len(adv):
        ln = adv[i]
        if ln == 0 or i + 1 + ln > len(adv):
            return None
        if adv[i + 1] == 0xFF and ln >= 3 and struct.unpack_from("<H", adv, i + 2)[0] == COMPANY_ID:
            return bytes(adv[i + 4:i + 1 + ln])
        i += 1 + ln
    return None


def encode_scan_response(tx_power: Optional[int] = None) -> bytes:
    """Scan response AdvData: one "Complete List of 128-bit Service UUIDs" AD (18 bytes).

    Constant for every beacon (no name, no per-device data), so it adds nothing
    linkable beyond the fact that the device is a HearMe beacon.
    """
    sr = bytes([1 + len(SERVICE_UUID_LE), AD_UUID128_COMPLETE]) + SERVICE_UUID_LE
    if tx_power is not None:
        # v1.1+: TX Power Level (AD 0x0A, int8 dBm). The receiver uses it for its 1 m reference.
        if not -127 <= tx_power <= 20:
            raise ValueError("tx_power out of range")
        sr += bytes([2, AD_TX_POWER, tx_power & 0xFF])
    return sr


def tx_power_from_ad(ad: bytes) -> Optional[int]:
    """TX Power Level (dBm) from AdvData / scan-response data, or None if absent or malformed."""
    i = 0
    while i < len(ad):
        ln = ad[i]
        if ln == 0 or i + 1 + ln > len(ad):
            return None
        if ad[i + 1] == AD_TX_POWER and ln == 2:
            v = ad[i + 2]
            return v - 256 if v >= 128 else v
        i += 1 + ln
    return None


def has_hearme_uuid(ad: bytes) -> bool:
    """True if AdvData / scan-response data lists the HearMe 128-bit service UUID
    (AD type 0x06 or 0x07). Malformed AD structures end the walk (result False
    unless the UUID was already found)."""
    i = 0
    while i < len(ad):
        ln = ad[i]
        if ln == 0 or i + 1 + ln > len(ad):
            return False
        if ad[i + 1] in (AD_UUID128_INCOMPLETE, AD_UUID128_COMPLETE) and (ln - 1) % 16 == 0:
            for j in range(i + 2, i + 1 + ln, 16):
                if ad[j:j + 16] == SERVICE_UUID_LE:
                    return True
        i += 1 + ln
    return False


parse_scan_response = has_hearme_uuid   # alias


TEST_FLEET_KEY = bytes.fromhex(
    "4865617224d650a1c3e79f0b8a2d5e6f1b3c4d5e6f708192a3b4c5d6e7f80910")
