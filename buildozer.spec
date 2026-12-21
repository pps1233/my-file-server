[app]
title = همهمه
package.name = hamhameh
package.domain = org.example

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,wav,mp3,ogg

version = 0.4

requirements = python3,kivy==2.3.1,requests,certifi,urllib3,charset-normalizer,idna,arabic-reshaper,python-bidi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET
android.api = 34
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True

p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
