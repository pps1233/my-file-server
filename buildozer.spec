[app]
title = همهمه
package.name = hamhameh
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,wav,mp3,ogg

version = 0.1
requirements = python3,kivy==2.3.2,arabic-reshaper,python-bidi,openssl

orientation = portrait

android.permissions = INTERNET
android.api = 36
android.minapi = 21
android.ndk = 29
android.archs = arm64-v8a
android.accept_sdk_license = True

p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
