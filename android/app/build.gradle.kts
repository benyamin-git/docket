plugins {
    id("com.android.application")
}

val appVersion = (findProperty("appVersion") as String?) ?: "0.1.0"

android {
    namespace = "dev.benyamin.docket"
    compileSdk = 36

    defaultConfig {
        applicationId = "dev.benyamin.docket"
        minSdk = 30
        targetSdk = 36
        versionCode = 1
        versionName = appVersion
    }

    enableKotlin = false

    signingConfigs {
        getByName("debug") {
            storeFile = rootProject.file("debug.keystore")
            storePassword = "android"
            keyAlias = "androiddebugkey"
            keyPassword = "android"
        }
    }

    buildTypes {
        debug {
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
