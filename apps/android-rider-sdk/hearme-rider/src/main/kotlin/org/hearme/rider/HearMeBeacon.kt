package org.hearme.rider

import android.Manifest
import android.annotation.SuppressLint
import android.bluetooth.BluetoothAdapter
import android.bluetooth.BluetoothDevice
import android.bluetooth.BluetoothManager
import android.bluetooth.le.AdvertiseData
import android.bluetooth.le.AdvertisingSet
import android.bluetooth.le.AdvertisingSetCallback
import android.bluetooth.le.AdvertisingSetParameters
import android.bluetooth.le.BluetoothLeAdvertiser
import android.content.Context
import android.content.SharedPreferences
import android.location.Location
import android.os.ParcelUuid
import java.security.SecureRandom

/**
 * Turns a rider's phone into a HearMe v1.1 beacon: real HearMe packets (type, rolling ID, speed,
 * heading, GPS position, 4-byte HMAC) as legacy BLE advertising on the 1M PHY every 100 ms (every
 * phone, iPhones included, sees it), plus a scan response with the HearMe service UUID and the TX
 * Power Level. If the phone supports LE Coded PHY and extended advertising, the same payload also
 * goes out on a second, Coded PHY set (long range). Call [update] with each new location fix (~1 Hz).
 *
 * Usage (inside a foreground service in a rider/delivery app):
 *   val beacon = HearMeBeacon(context, type = "e_bike", fleetKey = myFleetKey)
 *   beacon.start(); locationUpdates { beacon.update(it) }; ... beacon.stop()
 */
class HearMeBeacon(
    private val context: Context,
    private val type: String = "e_bike",
    private val fleetKey: ByteArray = HearMeCodec.TEST_FLEET_KEY,
    private val clock: () -> Double = { System.currentTimeMillis() / 1000.0 },
    /** Adds the adapter's Bluetooth name to the scan response (UUID 18 B + TX power 3 B + name <= 8 chars fits 31 B). */
    private val includeName: Boolean = false,
) {
    private val adapter: BluetoothAdapter? = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter
    private val advertiser: BluetoothLeAdvertiser? = adapter?.bluetoothLeAdvertiser
    private var set: AdvertisingSet? = null
    private var codedSet: AdvertisingSet? = null
    /** True if this phone can also send the packet on LE Coded PHY (BLE 5 long range). */
    val codedSupported: Boolean get() = adapter?.isLeCodedPhySupported == true && adapter.isLeExtendedAdvertisingSupported
    /** True while the Coded PHY copy is on air. */
    val isAdvertisingCoded: Boolean get() = codedSet != null
    private var last: Location? = null
    var packetsBuilt = 0L; private set
    var lastError: String? = null; private set
    /** Rolling ID in the packet currently on air (hex). */
    var rollingIdHex: String = ""; private set
    /** Wall-clock ms when advertising was confirmed started, 0 while not advertising. */
    var advertisingSinceMs = 0L; private set
    val isAdvertising: Boolean get() = set != null
    private var callback: AdvertisingSetCallback? = null
    /** Advertising interval (ms). 100 ms = 10 Hz; busy junctions: see [setNeighbourCount]. */
    var intervalMs: Int = 100; private set
    private var codedCallback: AdvertisingSetCallback? = null

    /** Per-install secret, never broadcast; rolling IDs are derived from it every 10 minutes. */
    private val deviceSecret: ByteArray by lazy {
        val prefs: SharedPreferences = context.getSharedPreferences("hearme_rider", Context.MODE_PRIVATE)
        prefs.getString("device_secret", null)?.let { HearMeCodec.hexToBytes(it) } ?: ByteArray(16).also {
            SecureRandom().nextBytes(it)
            prefs.edit().putString("device_secret", HearMeCodec.bytesToHex(it)).apply()
        }
    }

    /** Builds the current HearMe body from the last location fix (pure; unit-testable). */
    fun buildBody(now: Double = clock(), loc: Location? = last): ByteArray {
        val epoch = HearMeCodec.epochOf(now)
        val fresh = loc != null && (System.currentTimeMillis() - loc.time) < 3000 && loc.hasAccuracy() && loc.accuracy < 20f
        val speed = if (loc != null && loc.hasSpeed()) loc.speed.toDouble() else null
        val heading = if (loc != null && loc.hasBearing() && (speed ?: 0.0) >= 1.0) loc.bearing.toDouble() else null
        val rid = HearMeCodec.rollingId(deviceSecret, epoch)
        rollingIdHex = HearMeCodec.bytesToHex(rid)
        val p = HearMeCodec.Packet(
            type = type,
            rollingId = rid,
            speedRaw = HearMeCodec.speedToRaw(speed),
            headingRaw = HearMeCodec.headingToRaw(heading),
            gpsValid = fresh,
            latE7 = if (fresh) Math.round(loc!!.latitude * 1e7).toInt() else null,
            lonE7 = if (fresh) Math.round(loc!!.longitude * 1e7).toInt() else null,
        )
        packetsBuilt++
        return HearMeCodec.encode(p, fleetKey, epoch)
    }

    private fun advertiseData(body: ByteArray): AdvertiseData =
        AdvertiseData.Builder()
            .setIncludeDeviceName(false)
            .setIncludeTxPowerLevel(false)
            .addManufacturerData(HearMeCodec.COMPANY_ID, body)
            .build()

    @SuppressLint("MissingPermission")
    fun start(): Boolean {
        val adv = advertiser ?: run { lastError = "Bluetooth LE advertising not supported or Bluetooth off"; return false }
        val params = AdvertisingSetParameters.Builder()
            .setLegacyMode(true)                                        // v1 = legacy 31-byte advertising
            .setConnectable(false)
            .setScannable(true)                                         // v1.1: scan response with service UUID
            .setInterval(intervalMs * 8 / 5)                            // 0.625 ms units; 100 ms default
            .setTxPowerLevel(AdvertisingSetParameters.TX_POWER_HIGH)
            .build()
        val scanResponse = AdvertiseData.Builder().addServiceUuid(ParcelUuid.fromString(HearMeCodec.SERVICE_UUID))
            .setIncludeTxPowerLevel(true)                               // AD 0x0A: receivers' 1 m reference
            .setIncludeDeviceName(includeName).build()
        val cb = object : AdvertisingSetCallback() {
            override fun onAdvertisingSetStarted(s: AdvertisingSet?, txPower: Int, status: Int) {
                if (status == ADVERTISE_SUCCESS) { set = s; advertisingSinceMs = System.currentTimeMillis(); lastError = null }
                else lastError = "advertising failed: status $status"
            }
            override fun onAdvertisingSetStopped(s: AdvertisingSet?) { set = null; advertisingSinceMs = 0L }
        }
        callback = cb
        val body = buildBody()
        adv.startAdvertisingSet(params, advertiseData(body), scanResponse, null, null, cb)
        if (codedSupported) startCoded(adv, body)
        return true
    }

    /** Same payload as an extended, non-scannable set on LE Coded PHY (primary and secondary). */
    @SuppressLint("MissingPermission")
    private fun startCoded(adv: BluetoothLeAdvertiser, body: ByteArray) {
        val params = AdvertisingSetParameters.Builder()
            .setLegacyMode(false)
            .setConnectable(false)
            .setScannable(false)
            .setPrimaryPhy(BluetoothDevice.PHY_LE_CODED)
            .setSecondaryPhy(BluetoothDevice.PHY_LE_CODED)
            .setInterval(intervalMs * 8 / 5)
            .setTxPowerLevel(AdvertisingSetParameters.TX_POWER_HIGH)
            .build()
        val cb = object : AdvertisingSetCallback() {
            override fun onAdvertisingSetStarted(s: AdvertisingSet?, txPower: Int, status: Int) {
                if (status == ADVERTISE_SUCCESS) codedSet = s   // failure: legacy 1M keeps going
            }
            override fun onAdvertisingSetStopped(s: AdvertisingSet?) { codedSet = null }
        }
        codedCallback = cb
        adv.startAdvertisingSet(params, advertiseData(body), null, null, null, cb)
    }

    /** Busy junctions (SPEC v1.3): pass the number of other HearMe vehicle beacons heard in the last 3 s
     *  (HearMeRiderScanner.neighbourCount). The interval follows HearMeCodec.adaptiveIntervalMs
     *  (100 ms .. 250 ms); advertising restarts only when it moves by 10 ms or more. Returns true if changed. */
    fun setNeighbourCount(neighbours: Int): Boolean {
        val want = HearMeCodec.adaptiveIntervalMs(neighbours)
        if (kotlin.math.abs(want - intervalMs) < 10) return false
        intervalMs = want
        if (isAdvertising) { stop(); start() }
        return true
    }

    /** Feed each new GPS fix; the advertised packet is rebuilt (speed, heading, position, rolling ID). */
    @SuppressLint("MissingPermission")
    fun update(location: Location?) {
        if (location != null) last = location
        val data = advertiseData(buildBody())
        set?.setAdvertisingData(data)
        codedSet?.setAdvertisingData(data)
    }

    @SuppressLint("MissingPermission")
    fun stop() {
        // must pass the same callback that started the set, otherwise Android keeps advertising
        callback?.let { advertiser?.stopAdvertisingSet(it) }
        codedCallback?.let { advertiser?.stopAdvertisingSet(it) }
        callback = null; codedCallback = null; set = null; codedSet = null; advertisingSinceMs = 0L
    }
}
