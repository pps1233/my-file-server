[app]

title = همهمه

package.name = hamhameh
package.domain = org.example

source.dir = .

source.include_exts = py,png,jpg,kv,atlas,ttf,wav,mp3,ogg

version = 0.3

requirements = python3,kivy==2.3.1,requests,certifi,urllib3,charset-normalizer,idna,openssl,arabic-reshaper,python-bidi

orientation = portrait

fullscreen = 0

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
