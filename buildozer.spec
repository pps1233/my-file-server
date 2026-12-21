[app]

title = همهمه

package.name = hamhameh
package.domain = org.example

source.dir = .

source.include_exts = py,kv,png,jpg,atlas,ttf,json

source.exclude_dirs = .git,.github,bin,__pycache__

version = 1.0

requirements = python3,kivy==2.3.1,requests,certifi,urllib3,charset-normalizer,idna,arabic-reshaper,python-bidi

orientation = portrait

fullscreen = 0

android.permissions = INTERNET

android.api = 35

android.minapi = 21

android.ndk = 27c

android.archs = arm64-v8a

android.accept_sdk_license = True

android.private_storage = True

android.allow_backup = False

p4a.branch = develop

p4a.bootstrap = sdl2


[buildozer]

log_level = 2

warn_on_root = 1
