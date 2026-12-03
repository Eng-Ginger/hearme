package org.hearme.rider

import android.annotation.SuppressLint
import android.bluetooth.BluetoothManager
import android.bluetooth.le.ScanCallback
import android.bluetooth.le.ScanResult
import android.bluetooth.le.ScanSettings
import android.content.Context
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * Two-way warning, rider side (opt-in, SPEC v1.3). Scans for HearMe packets while the rider app runs:
 *  - pedestrian beacons -> [PedestrianAlerter] -> voice ("Pedestrian with low vision crossing ahead.
 *    Slow down and give way.") + vibration (two long pulses), at most once per approach;
 *  - vehicle beacons -> neighbour count -> [HearMeBeacon.setNeighbourCount] (adaptive rate at busy junctions).
 * Alerts are suppressed while the rider is slower than [minRiderSpeedMps] (stopped riders are not nagged).
 * Needs BLUETOOTH_SCAN (Android 12+) or location permission (older), granted by the host app.
 */
class HearMeRiderScanner(
    private val context: Context,
    private val beacon: HearMeBeacon? = null,
    config: PedestrianAlerter.Config = PedestrianAlerter.Config.PHONE,
    private val arabic: Boolean = false,
    private val minRiderSpeedMps: Double = 2.0,
    private val clock: () -> Double = { System.currentTimeMillis() / 1000.0 },
    private val onAlert: (PedestrianAlerter.Alert) -> Unit = {},
) {
    val alerter = PedestrianAlerter(config)
    /** Rider speed from the app's location updates (m/s); null = unknown (alerts allowed). */
    @Volatile var riderSpeedMps: Double? = null
    var alertsGiven = 0; private set
    private val handler = Handler(Looper.getMainLooper())
    private var tts: TextToSpeech? = null
    private val scanner get() = (context.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter?.bluetoothLeScanner

    private val cb = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, r: ScanResult) {
            val md = r.scanRecord?.getManufacturerSpecificData(HearMeCodec.COMPANY_ID) ?: return
            val tx = r.scanRecord?.txPowerLevel?.takeIf { it != Int.MIN_VALUE }
            val a = alerter.onPacket(clock(), r.rssi.toDouble(), md, tx) ?: return
            val sp = riderSpeedMps
            if (sp != null && sp < minRiderSpeedMps) return
            alertsGiven++
            speakAndVibrate(a)
            onAlert(a)
        }
    }

    private val tick = object : Runnable {
        override fun run() {
            val t = clock()
            alerter.tick(t)
            beacon?.setNeighbourCount(alerter.neighbourCount(t, beacon.rollingIdHex))
            handler.postDelayed(this, 1000L)
        }
    }

    @SuppressLint("MissingPermission")
    fun start() {
        tts = TextToSpeech(context) { ok -> if (ok == TextToSpeech.SUCCESS) tts?.language = if (arabic) Locale("ar") else Locale.ENGLISH }
        val s = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).setReportDelay(0).build()
        scanner?.startScan(null, s, cb)
        handler.post(tick)
    }

    @SuppressLint("MissingPermission")
    fun stop() {
        handler.removeCallbacks(tick)
        try { scanner?.stopScan(cb) } catch (_: Exception) {}
        tts?.shutdown(); tts = null
    }

    @SuppressLint("MissingPermission")
    private fun speakAndVibrate(a: PedestrianAlerter.Alert) {
        tts?.speak(if (arabic) a.textAr else a.textEn, TextToSpeech.QUEUE_FLUSH, null, "hearme-ped")
        val v = context.getSystemService(Context.VIBRATOR_SERVICE) as? Vibrator ?: return
        val pattern = longArrayOf(0, 400, 150, 400)       // two long pulses = "pedestrian ahead"
        if (Build.VERSION.SDK_INT >= 26) v.vibrate(VibrationEffect.createWaveform(pattern, -1)) else @Suppress("DEPRECATION") v.vibrate(pattern, -1)
    }
}
