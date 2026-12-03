package org.hearme.sample

import android.Manifest
import android.app.Activity
import android.app.AlertDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Color
import android.graphics.Typeface
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

/** Field-test screen: "Broadcasting HearMe", live packet counter, rolling ID, Start/Stop. */
class MainActivity : Activity() {
    private lateinit var title: TextView
    private lateinit var counter: TextView
    private lateinit var info: TextView
    private lateinit var toggle: Button
    private val ui = Handler(Looper.getMainLooper())
    private val refresh = object : Runnable { override fun run() { render(); ui.postDelayed(this, 250L) } }

    private val btPerms: Array<String>
        get() = if (Build.VERSION.SDK_INT >= 31)
            arrayOf(Manifest.permission.BLUETOOTH_ADVERTISE, Manifest.permission.BLUETOOTH_CONNECT, Manifest.permission.BLUETOOTH_SCAN) else emptyArray()
    private val optionalPerms: Array<String>
        get() = arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION) +
            (if (Build.VERSION.SDK_INT >= 33) arrayOf(Manifest.permission.POST_NOTIFICATIONS) else emptyArray())

    private fun missing(ps: Array<String>) = ps.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        fun tv(size: Float, bold: Boolean = false) = TextView(this).apply {
            textSize = size; gravity = Gravity.CENTER; setTextColor(Color.WHITE)
            if (bold) typeface = Typeface.DEFAULT_BOLD
            setPadding(0, 24, 0, 24)
        }
        title = tv(30f, true)
        counter = tv(56f, true).apply { typeface = Typeface.MONOSPACE }
        info = tv(18f).apply { typeface = Typeface.MONOSPACE }
        toggle = Button(this).apply { textSize = 28f; setPadding(0, 48, 0, 48) }
        toggle.setOnClickListener { if (BeaconService.instance == null) askThenStart() else stopService(Intent(this, BeaconService::class.java)) }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
            setBackgroundColor(Color.rgb(16, 20, 28)); setPadding(48, 96, 48, 96)
            addView(title); addView(counter); addView(info); addView(toggle)
        })
    }

    override fun onResume() { super.onResume(); ui.post(refresh) }
    override fun onPause() { ui.removeCallbacks(refresh); super.onPause() }

    private fun askThenStart() {
        val need = missing(btPerms + optionalPerms)
        if (need.isEmpty()) { start(); return }
        AlertDialog.Builder(this)
            .setTitle("Permissions for the radio test")
            .setMessage(
                "Nearby devices (Bluetooth): REQUIRED. Lets this phone send HearMe radio packets and show the name HearMe.\n\n" +
                "Location: optional. Puts your GPS speed and heading into the packets. If you say no, the test still works; packets just say \"no GPS\".\n\n" +
                "Notifications: optional. Shows that broadcasting is on while the screen is off.")
            .setPositiveButton("Continue") { _, _ -> requestPermissions(need.toTypedArray(), 1) }
            .setNegativeButton("Cancel", null).show()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        if (missing(btPerms).isNotEmpty()) {
            AlertDialog.Builder(this).setTitle("Bluetooth permission needed")
                .setMessage("Without \"Nearby devices\" the phone cannot broadcast. Tap Start again and allow it, or enable it in Settings > Apps > HearMe Rider > Permissions.")
                .setPositiveButton("OK", null).show()
            return
        }
        start()
    }

    private fun start() {
        val i = Intent(this, BeaconService::class.java)
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(i) else startService(i)
    }

    private fun render() {
        val s = BeaconService.instance
        val b = s?.beacon
        if (s == null) {
            title.text = "HearMe Rider — stopped"; counter.text = "0"
            info.text = "Tap Start to broadcast as ${BeaconService.NAME}"
            toggle.text = "START"; return
        }
        toggle.text = "STOP"
        val since = b?.advertisingSinceMs ?: 0L
        val onAir = if (since > 0) (System.currentTimeMillis() - since) / 100 else 0
        title.text = if (b?.isAdvertising == true) "Broadcasting HearMe" else "Starting… ${b?.lastError ?: ""}"
        counter.text = "%,d".format(onAir)
        val fix = s.lastFix
        val fresh = fix != null && System.currentTimeMillis() - fix.time < 3000 && fix.accuracy < 20f
        val gps = when {
            fresh -> "GPS OK  %.1f km/h  %s  ±%.0f m".format(fix!!.speed * 3.6, if (fix.hasBearing()) "%.0f°".format(fix.bearing) else "—°", fix.accuracy)
            s.gpsOn -> "GPS waiting for fix (flag off)"
            else -> "No GPS (flag off)"
        }
        info.text = "packets on air (≈10/s)\n\nrolling ID  ${b?.rollingIdHex?.uppercase() ?: "—"}\n" +
            "updates     ${b?.packetsBuilt ?: 0}\n" +
            "name        ${if (s.nameOk) BeaconService.NAME else "(not set — find by HearMe UUID)"}\n" +
            "PHY         1M legacy${if (b?.isAdvertisingCoded == true) " + LE Coded" else if (b?.codedSupported == true) " (Coded starting)" else " (no Coded PHY)"}\n$gps"
    }
}
