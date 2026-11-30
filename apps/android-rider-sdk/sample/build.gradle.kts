plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "org.hearme.sample"
    compileSdk = 34
    defaultConfig {
        applicationId = "org.hearme.sample"
        minSdk = 26
        targetSdk = 34
        versionCode = 2
        versionName = "0.2-field-test"
    }
    // Fixed, public debug keystore (password "android"; no secret) so each CI build installs
    // over the previous one on the test phone instead of failing with a signature mismatch.
    signingConfigs {
        getByName("debug") {
            storeFile = file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }
    buildTypes { getByName("debug") { signingConfig = signingConfigs.getByName("debug") } }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_17; targetCompatibility = JavaVersion.VERSION_17 }
    kotlinOptions { jvmTarget = "17" }
}

dependencies { implementation(project(":hearme-rider")) }
