package org.hearme.sample

import android.Manifest
import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.bluetooth.BluetoothManager
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.location.Location
import android.location.LocationListener
import android.location.LocationManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import org.hearme.rider.HearMeBeacon
import org.hearme.rider.HearMeRiderScanner

/**
 * Foreground service that keeps advertising real HearMe v1 packets with the screen off.
 * Advertising: legacy, ~100 ms interval (AdvertisingSetParameters.INTERVAL_LOW, the same as
 * AdvertiseSettings.ADVERTISE_MODE_LOW_LATENCY) and TX_POWER_HIGH. The packet is rebuilt every
 * second from the latest GPS fix; with no fresh fix the GPS-valid flag is off.
 */
class BeaconService : Service() {
    companion object {
        const val NAME = "HearMe"   // <= 8 chars: UUID 18 + TX power 3 + name 2+8 = 31 B
        private const val CHANNEL = "hearme"
        @Volatile var instance: BeaconService? = null; private set
    }

    var beacon: HearMeBeacon? = null; private set
    /** Two-way warning: "pedestrian ahead" alerts + busy-junction neighbour count (needs BLUETOOTH_SCAN). */
    var riderScanner: HearMeRiderScanner? = null; private set
    var lastFix: Location? = null; private set
    var nameOk = false; private set
    var gpsOn = false; private set
    private var savedName: String? = null
    private val handler = Handler(Looper.getMainLooper())
    private var wake: PowerManager.WakeLock? = null
    private val lm by lazy { getSystemService(LOCATION_SERVICE) as LocationManager }
    private val listener = LocationListener { lastFix = it; riderScanner?.riderSpeedMps = if (it.hasSpeed()) it.speed.toDouble() else null }
    private val tick = object : Runnable {
        override fun run() { beacon?.update(lastFix); handler.postDelayed(this, 1000L) }
    }

    private fun granted(p: String) = checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED
    private fun hasLocation() = granted(Manifest.permission.ACCESS_FINE_LOCATION)
    private fun hasBtConnect() = Build.VERSION.SDK_INT < 31 || granted(Manifest.permission.BLUETOOTH_CONNECT)

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (beacon != null) return START_STICKY
        goForeground()
        instance = this
        wake = (getSystemService(POWER_SERVICE) as PowerManager)
            .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "hearme:beacon").apply { acquire() }
        setBtName()
        // give the controller a moment to take the new name before the scan response is built
        handler.postDelayed({ startBeacon() }, 700L)
        return START_STICKY
    }

    private fun goForeground() {
        val nm = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) nm.createNotificationChannel(NotificationChannel(CHANNEL, "HearMe beacon", NotificationManager.IMPORTANCE_LOW))
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, CHANNEL)
            .setContentTitle("Broadcasting HearMe")
            .setContentText("Advertising as $NAME. Open the app to stop.")
            .setSmallIcon(android.R.drawable.stat_sys_data_bluetooth)
            .setContentIntent(open).setOngoing(true).build()
        if (Build.VERSION.SDK_INT >= 29) {
            var type = ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE
            if (hasLocation()) type = type or ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION
            startForeground(1, n, type)
        } else startForeground(1, n)
    }

    @SuppressLint("MissingPermission")
    private fun setBtName() {
        if (!hasBtConnect()) return
        val ad = (getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter ?: return
        try {
            savedName = ad.name
            nameOk = ad.setName(NAME)
        } catch (e: SecurityException) { nameOk = false }
    }

    @SuppressLint("MissingPermission")
    private fun restoreBtName() {
        val old = savedName ?: return
        if (!hasBtConnect()) return
        try { (getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter?.setName(old) } catch (_: SecurityException) {}
    }

    @SuppressLint("MissingPermission")
    private fun startBeacon() {
        val b = HearMeBeacon(this, type = "e_bike", includeName = nameOk)
        beacon = b
        b.start()
        val scanOk = if (Build.VERSION.SDK_INT >= 31) granted(Manifest.permission.BLUETOOTH_SCAN) else hasLocation()
        if (scanOk) riderScanner = HearMeRiderScanner(this, b).also { it.start() }
        if (hasLocation() && lm.isProviderEnabled(LocationManager.GPS_PROVIDER)) {
            try {
                lm.requestLocationUpdates(LocationManager.GPS_PROVIDER, 1000L, 0f, listener, Looper.getMainLooper())
                gpsOn = true
            } catch (_: SecurityException) { gpsOn = false }
        }
        handler.post(tick)
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        try { lm.removeUpdates(listener) } catch (_: Exception) {}
        riderScanner?.stop(); riderScanner = null
        beacon?.stop(); beacon = null
        restoreBtName()
        wake?.let { if (it.isHeld) it.release() }
        instance = null
        super.onDestroy()
    }
}
