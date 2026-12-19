// CẤU HÌNH PROJECT: lấy thư viện ở đâu, project gồm những module nào
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google() // thư viện của Google: AndroidX, CameraX, ML Kit, LiteRT...
        mavenCentral()
    }
}

rootProject.name = "HUSTAttend"
include(":app") // project chỉ có 1 module là app
