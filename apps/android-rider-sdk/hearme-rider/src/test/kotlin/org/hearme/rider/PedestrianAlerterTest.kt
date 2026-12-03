package org.hearme.rider

import com.google.gson.JsonObject
import com.google.gson.JsonParser
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** The Kotlin rider-side alerter must give the same "pedestrian ahead" alerts as sim/receiver.py (= TS = C). */
class PedestrianAlerterTest {
    private val repo = System.getProperty("hearme.repo") ?: "../../.."
    private fun trace(name: String): JsonObject = JsonParser.parseString(File(repo, "tests/traces/$name.json").readText()).asJsonObject

    private fun run(tr: JsonObject, a: PedestrianAlerter): List<PedestrianAlerter.Alert> {
        val out = ArrayList<PedestrianAlerter.Alert>()
        for (e in tr["events"].asJsonArray) {
            val o = e.asJsonObject
            when (o["k"].asString) {
                "pkt" -> a.onPacket(o["t"].asDouble, o["rssi"].asDouble, HearMeCodec.hexToBytes(o["hex"].asString),
                    if (o.has("tx")) o["tx"].asInt else null)?.let { out.add(it) }
                "tick" -> a.tick(o["t"].asDouble)
            }
        }
        return out
    }

    @Test fun matchesCrossLanguageTrace() {
        val tr = trace("two_way_rider_alert")
        val want = tr["expected"].asJsonArray.map { it.asJsonObject }.filter { it["kind"].asString == "pedestrian_ahead" }
        val got = run(tr, PedestrianAlerter())
        assertEquals(want.size, got.size)
        assertTrue(want.isNotEmpty())
        for ((w, g) in want.zip(got)) {
            assertEquals(w["t"].asDouble, g.t, 1e-9)
            assertEquals(w["id"].asString, g.id)
            assertEquals(w["text_en"].asString, g.textEn)
            assertEquals(w["text_ar"].asString, g.textAr)
        }
    }

    @Test fun countsVehicleNeighbours() {
        val tr = trace("two_way_rider_alert")
        val a = PedestrianAlerter()
        var last = 0.0
        for (e in tr["events"].asJsonArray) {
            val o = e.asJsonObject
            if (o["k"].asString == "pkt") { last = o["t"].asDouble; a.onPacket(last, o["rssi"].asDouble, HearMeCodec.hexToBytes(o["hex"].asString)) }
        }
        assertEquals(1, a.neighbourCount(last))          // the one e-bike in the trace
    }

    @Test fun hysteresisNoNagging() {
        // a pedestrian sitting 10 m away for 60 s: one alert only (must go beyond 60 m to re-arm)
        val p = HearMeCodec.Packet("pedestrian", byteArrayOf(1, 2, 3, 4), pedFlags = HearMeCodec.PED_LOW_VISION or HearMeCodec.PED_AT_CROSSING)
        val a = PedestrianAlerter()
        var n = 0
        var t = 1_800_000_000.0
        while (t < 1_800_000_060.0) {
            val body = HearMeCodec.encode(p, HearMeCodec.PEDESTRIAN_KEY, HearMeCodec.epochOf(t))
            if (a.onPacket(t, -72.0, body) != null) n++
            t += 0.1
        }
        assertEquals(1, n)
        // forged MAC (wrong key) is ignored
        assertNull(PedestrianAlerter().onPacket(t, -60.0, HearMeCodec.encode(p, HearMeCodec.TEST_FLEET_KEY, HearMeCodec.epochOf(t))))
    }
}
