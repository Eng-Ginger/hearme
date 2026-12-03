package org.hearme.rider

import kotlin.math.pow

/**
 * Two-way warning, rider side (SPEC v1.3): turns received HearMe packets into "pedestrian ahead" alerts.
 * Pure Kotlin, no Android types, so it is unit-tested against the shared cross-language traces
 * (tests/traces/two_way_*.json). Port of the rider_mode branch of sim/receiver.py (same numbers):
 * RSSI EMA -> log-distance -> alpha-beta filter; alert when a CROSSING pedestrian is estimated within
 * pedAlertDistM and closing (or nearer than pedNearM); hysteresis: the same pedestrian alerts again only
 * after going beyond pedRearmDistM and at least pedRealertS later. Pedestrian packets carry no position,
 * so this is distance only: "ahead" means "near you", not a measured direction.
 *
 * Also counts other HearMe vehicle beacons heard in the last 3 s ([neighbourCount]) for the adaptive
 * advertising rate (HearMeBeacon.setNeighbourCount).
 */
class PedestrianAlerter(val cfg: Config = Config()) {
    data class Config(
        val txPower1m: Double = -50.0, val pathLossN: Double = 2.2, val txRefOffsetDb: Double = -60.0,
        val rssiAlpha: Double = 0.3, val abAlpha: Double = 0.35, val abBeta: Double = 0.06,
        val minApproachMps: Double = 0.8, val forgetS: Double = 30.0,
        val pedAlertDistM: Double = 40.0, val pedNearM: Double = 15.0,
        val pedRearmDistM: Double = 60.0, val pedRealertS: Double = 30.0,
    ) {
        companion object {
            /** "phone" profile (both ends are phones), fitted from the real two-phone field test. */
            val PHONE = Config(txPower1m = -69.0, pathLossN = 1.37)
        }
    }

    data class Alert(val t: Double, val id: String, val lowVision: Boolean, val textEn: String, val textAr: String)

    private class Track(var lastT: Double, var rssiEma: Double, var dist: Double, var p1m: Double?) {
        var rate = 0.0; var packets = 0; var announced = false; var lastAnnounceT = -1e9
    }

    private val tracks = LinkedHashMap<String, Track>()
    private val vehiclesSeen = HashMap<String, Double>()

    private fun distance(rssi: Double, p1m: Double?) = 10.0.pow(((p1m ?: cfg.txPower1m) - rssi) / (10.0 * cfg.pathLossN))

    /** payload = manufacturer data after the company ID. Returns an alert to speak + vibrate, or null. */
    fun onPacket(t: Double, rssi: Double, payload: ByteArray, txPower: Int? = null): Alert? {
        val h = HearMeCodec.decodeHeader(payload) ?: return null
        if (h.type != "pedestrian") {
            if (h.type != "bus_stop" && h.type != "crossing" && h.type != "school_zone") vehiclesSeen[h.rollingIdHex] = t
            return null
        }
        if (!HearMeCodec.verify(payload, HearMeCodec.PEDESTRIAN_KEY, HearMeCodec.epochOf(t))) return null
        val p1m = txPower?.let { it + cfg.txRefOffsetDb }
        var tr = tracks[h.rollingIdHex]
        if (tr == null) {
            tr = Track(t, rssi, distance(rssi, p1m), p1m)
            tracks[h.rollingIdHex] = tr
        } else {
            if (p1m != null) tr.p1m = p1m
            tr.rssiEma = tr.rssiEma + cfg.rssiAlpha * (rssi - tr.rssiEma)
            val z = distance(tr.rssiEma, tr.p1m)
            var dt = t - tr.lastT
            if (dt < 0.01) dt = 0.01
            val pred = tr.dist + tr.rate * dt
            val r = z - pred
            tr.dist = pred + cfg.abAlpha * r
            tr.rate = tr.rate + cfg.abBeta * r / dt
            if (tr.dist < 0.5) tr.dist = 0.5
        }
        tr.lastT = t
        tr.packets += 1
        val crossing = (h.pedFlags and (HearMeCodec.PED_CROSSING_NOW or HearMeCodec.PED_AT_CROSSING)) != 0
        val closing = tr.packets >= 3 && -tr.rate >= cfg.minApproachMps
        if (crossing && tr.dist <= cfg.pedAlertDistM && (tr.dist <= cfg.pedNearM || closing)) {
            if (!tr.announced && t - tr.lastAnnounceT >= cfg.pedRealertS) {
                tr.announced = true; tr.lastAnnounceT = t
                val low = (h.pedFlags and HearMeCodec.PED_LOW_VISION) != 0
                return Alert(t, h.rollingIdHex, low, if (low) TEXT_EN else TEXT_EN_PLAIN, if (low) TEXT_AR else TEXT_AR_PLAIN)
            }
        } else if (tr.dist > cfg.pedRearmDistM) {
            tr.announced = false
        }
        return null
    }

    /** Call about every 100 ms: forgets pedestrians not heard for forgetS (same as the receiver core). */
    fun tick(t: Double) {
        tracks.entries.removeIf { t - it.value.lastT > cfg.forgetS }
        vehiclesSeen.entries.removeIf { t - it.value > 3.0 }
    }

    /** Other HearMe vehicle beacons heard in the last 3 s (for the adaptive advertising rate). */
    fun neighbourCount(t: Double, ownRollingIdHex: String = ""): Int =
        vehiclesSeen.count { (id, seen) -> t - seen <= 3.0 && id != ownRollingIdHex }

    companion object {
        const val TEXT_EN = "Pedestrian with low vision crossing ahead. Slow down and give way."
        const val TEXT_AR = "شخص ضعيف البصر يعبر أمامك. خفّف السرعة وأفسح له الطريق."
        const val TEXT_EN_PLAIN = "Pedestrian crossing ahead. Slow down and give way."
        const val TEXT_AR_PLAIN = "شخص يعبر أمامك. خفّف السرعة وأفسح له الطريق."
    }
}
