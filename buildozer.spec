[app]
title = File Server
package.name = fileserver
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 0.1
requirements = python3,kivy

orientation = portrait

android.permissions = INTERNET
android.api = 33
android.minapi = 21
android.ndk = 28c

[buildozer]
log_level = 2
warn_on_root = 1
