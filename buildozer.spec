[app]
title = NMS Fordító
package.name = nmsfordito
package.domain = hu.nms
source.dir = .
source.include_exts = py
source.exclude_dirs = .github, bin, .buildozer, __pycache__
version = 1.0
requirements = python3,kivy==2.3.0,pyjnius,android
orientation = portrait
fullscreen = 0

# Az APK/PAK a telefon tárhelyén van, az eredmény is oda kerül.
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
# Csak 64 bites ARM (minden mai telefon); ez gyorsítja a buildet. Régi 32 bites eszközhöz: arm64-v8a, armeabi-v7a
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
