#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Лёгкая «modding»-копия Crusader Kings II: структура и все значимые файлы сохранены,
тяжёлые медиа заменены валидными микрозаглушками (1x1 картинка / тишина), а не нулями.

Что делает (правила по папкам и расширениям):
  COPY       - все скрипты/тексты (.txt .csv .gfx .gui .lua .info .map .dlc .ini .xml ...),
               корень (exe/dll), модели (.mesh/.xsm/.xac), шрифты gfx/fonts*,
               данные карты map/*.bmp (провинции, топология, реки, terrain, высота),
               папки pdx_browser, launcher, tutorial, connectui - целиком как есть,
               файлы <= порога (по умолчанию 4096 байт) - как есть (служебные маски/данные).
  PLACEHOLDER- картинки .dds/.tga/.bmp/.png и аудио .wav/.ogg/.mp3 больше порога:
               валидный 1x1 / тихий файл того же формата (49..4640 байт вместо мегабайт).
  EXCLUDE    - soundtrack\ (игрой не используется), gfx\videos\ (трейлеры), *.pdb (отладка),
               dlc\*.zip - по выбору флага --dlc-zips.
  DLC TEXT   - отдельно из dlc\*.zip извлекаются только текстовые записи в
               DLC_text_reference\<zip>\<путь внутри> - справочник для моддинга.

Выход:
  <out>\game\                  - сама лёгкая копия (запускается CK2game.exe)
  <out>\DLC_text_reference\    - текстовое содержимое DLC-зипов по архивам
  <out>\Reports\               - манифесты и сводка (действия по каждому файлу)

Оригинал никогда не изменяется. Если папка вывода не пустая, скрипт откажется
работать без --force (и --force сработает только при наличии маркерного файла
скелета, чтобы случайно не снести чужую папку).

Примеры:
  python make_skeleton.py --dry-run
  python make_skeleton.py
  python make_skeleton.py --dlc-zips hardlink
  python make_skeleton.py --root "C:\\Games\\Crusader Kings II" --out "D:\\CK2_modding_skeleton"
"""

import argparse
import base64
import csv
import datetime as dt
import os
import shutil
import sys
import zipfile
from collections import defaultdict

MARKER = "CK2_SKELETON_MARKER.txt"

# Валидные микрозаглушки (сгенерированы один раз, встроены base64):
# 1x1 чёрная картинка для .dds/.tga/.bmp, 1x1 прозрачная для .png, тишина для аудио.
PLACEHOLDERS = {
    ".dds": base64.b64decode("RERTIHwAAAAHEAAAAQAAAAEAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAgAAAAQQAAAAAAAAAAAAAAIAAAAAAA/wAA/wAA/wAAAAAAAP8AEAAAAAAAAAAAAAAAAAD/"),
    ".tga": base64.b64decode("AAACAAAAAAAAAAAAAQABACAIAAAA/wAAAAAAAAAAVFJVRVZJU0lPTi1YRklMRS4qAA=="),
    ".bmp": base64.b64decode("Qk06AAAAAAAAADYAAAAoAAAAAQAAAAEAAAABABgAAAAAAAQAAAATCwAAEwsAAAAAAAAAAAAAAAAAAA=="),
    ".png": base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAAC0lEQVR4nGNgAAIAAAUAAXpeqz8AAAAASUVORK5CYII="),
    ".wav": base64.b64decode("UklGRuQIAABXQVZFZm10IBAAAAABAAEAIlYAAESsAAACABAATElTVBoAAABJTkZPSVNGVA0AAABMYXZmNjMuMS4xMDIAAGRhdGGeCAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=="),
    ".ogg": base64.b64decode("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McaclFIpxpxzTkqpFGPOOSelZIwx55yTUjLGmHPOSSkdc84556SUjDnnnHNSSuecc845KaWUzjnnnJRSSgidc05KKaVzzjknAACowAEAIMBGkc0JRoIKDVkJAKQCABgcx7I0TdM8TxQ1SdI0z/M8UTRNTbI0zfM8TxRNk+d5niiKommqKs/zPFEURdNUVa4riqZpmqqqqmRZFEXRNFVVdWGapqmqquq6ME1RVFXVdV3IsmmqquvKMmzbNFXVdWUZqKqqyq4sA9dVVdeVZQEA4AkOAEAFNqyOcFI0FlhoyEoAIAMAgCAEIaUUQkophJRSCCmlEBIAADDgAAAQYEIZKDRkRQAQJwAAICSlgk5KJaGUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimlk1JKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllJJSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSSmllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUUkoppZRSSimllFJKKaWUCgDQjXAA0H0woQwUGrISAEgFAACMUYoxCKnFViHEmHMSWmutQogx5yS0lGLPmHMQSmkttp4xxyCUklqLvZTOSUmttRh7Kh2jklJLMfbeSyklpdhi7L2nkEKOLcbYe88xpRZbq7H3XmNKsdUYY++99xhjq7HW3nvvMbZWa44FAGA2OABAJNiwOsJJ0VhgoSErAYCQAADCGKUYY8w555xzTkrJGHPOQQghhBBKKRljzDkIIYQQQiklY845ByGEUEIopWTMOegghFBCKKWUzjkHHYQQQgmllJIx5yCEEEIJpZRSOucghBBCKKWEVEopnYMQQighhFJKSSmEEEIIoYRQUikphRBCCCGEUEJKJaUQQgghhBBKSKWklFIIIYQQQgillJRSCiWUEEIooaSSSimlhBBKCKGkVFIqqZQSQgglhJJKSimVVEooIYRSAADAgQMAQIARdJJRZRE2mnDhASg0ZCUAEAUAABkHHZSWG4CQctRahxyEFFsLkUMMWoydcoxBSilkkDHGpJWSQscYpNRiS6GDFHvPuZXUAgAAIAgACDABBAYICr4QAmIMAEAQIjNEQmEVLDAogwaHeQDwABEhEQAkJijSLi6gywAXdHHXgRCCEIQgFgdQQAIOTrjhiTc84QYn6BSVOhAAAAAAgAUAeAAAQCiAiIhmrsLiAiNDY4Ojw+MDRAAAAAAAsADgAwAACQEiIpq5CosLjAyNDY4Ojw+QAABAAAEAAAAAEEAAAgICAAAAAAABAAAAAgJPZ2dTAAQiVgAAAAAAAIzWk8UCAAAAxE/koRcBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQAKDg4ODg4ODg4ODg4ODg4ODg4ODg4O"),
    ".mp3": base64.b64decode("SUQzBAAAAAAAIlRTU0UAAAAOAAADTGF2ZjYzLjEuMTAyAAAAAAAAAAAAAAD/+1DAAAAAAAAAAAAAAAAAAAAAAABJbmZvAAAADwAAABUAABH0ABcXFxciIiIiIi4uLi4uOjo6OjpFRUVFUVFRUVFdXV1dXWhoaGhodHR0dH9/f39/i4uLi4uXl5eXl6KioqKurq6urrq6urq6xcXFxcXR0dHR3d3d3d3o6Ojo6PT09PT0/////wAAAABMYXZjNjMuMS4AAAAAAAAAAAAAAAAkBh4AAAAAAAAR9ER9OYcAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA//tQxAADwAABpAAAACAAADSAAAAETEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsRdg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTQuMSAoYWxwaGEgMClVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVMQU1FNC4xIChhbHBoYSAwKVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVX/+1LEoYPAAAGkAAAAIAAANIAAAARVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVUxBTUU0LjEgKGFscGhhIDApVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVf/7UsShg8AAAaQAAAAgAAA0gAAABFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//tSxKGDwAABpAAAACAAADSAAAAEVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVU="),
}
# Папки, копируемые целиком без плейсхолдеров (лаунчер, браузер, туториал, ConnectUI)
KEEP_INTACT_PREFIXES = ("pdx_browser/", "launcher/", "tutorial/", "connectui/")
# Папки шрифтов - тоже целиком (иначе нечитаемый интерфейс)
KEEP_FONT_PREFIXES = ("gfx/fonts/", "gfx/eurfonts/", "gfx/polishfonts/")
# Текстовые расширения для распаковки из DLC-зипов
TEXT_EXTS = {".txt", ".csv", ".gfx", ".gui", ".lua", ".info", ".map", ".xml",
             ".html", ".fxh", ".ini", ".dlc", ".sfx", ".yml"}


def human(n: int) -> str:
    for u in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if n < 1024 or u == "ТБ":
            return f"{n:,.0f} {u}".replace(",", " ") if u == "Б" else f"{n:.2f} {u}"
        n /= 1024.0
    return f"{n} ТБ"


def classify(rel_posix: str, size: int, threshold: int, dlc_zips: str) -> str:
    """Определяет действие для файла: copy / placeholder / exclude / zip-copy / zip-hardlink."""
    p = rel_posix.lower()
    ext = os.path.splitext(rel_posix)[1].lower()
    if p.startswith("soundtrack/"):
        return "exclude"
    if p == "gfx/videos" or p.startswith("gfx/videos/"):
        return "exclude"
    if ext == ".pdb":
        return "exclude"
    if p.startswith("dlc/") and ext == ".zip":
        if dlc_zips == "copy":
            return "zip-copy"
        if dlc_zips == "hardlink":
            return "zip-hardlink"
        return "exclude"
    if p.startswith(KEEP_INTACT_PREFIXES):
        return "copy"
    if p.startswith(KEEP_FONT_PREFIXES):
        return "copy"
    # Данные карты в корне map\ (provinces.bmp, topology.bmp, rivers.bmp, terrain.bmp, ...)
    if p.startswith("map/") and "/" not in p[len("map/"):] and ext == ".bmp":
        return "copy"
    if ext in PLACEHOLDERS and size > threshold:
        return "placeholder"
    return "copy"


def write_report(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description="Лёгкая modding-копия CK2 (скелет со всеми скриптами и структурой).")
    ap.add_argument("--root", default=r"C:\Games\Crusader Kings II", help="Папка исходной игры")
    ap.add_argument("--out", default=None, help="Куда собирать скелет (по умолчанию ./CK2_modding_skeleton)")
    ap.add_argument("--dlc-zips", choices=["none", "copy", "hardlink"], default="none",
                    help="Что делать с dlc/*.zip в игровой копии: ничего / копировать / жёсткие ссылки (тот же диск)")
    ap.add_argument("--placeholder-threshold", type=int, default=4096,
                    help="Файлы медиа меньше этого размера (байт) копируются как есть")
    ap.add_argument("--force", action="store_true", help="Пересобрать поверх существующего скелета (нужен маркер)")
    ap.add_argument("--dry-run", action="store_true", help="Только план и цифры, ничего не писать")
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.root))
    if not os.path.isdir(root):
        print(f"ОШИБКА: папка игры не найдена: {root}")
        sys.exit(1)
    out = os.path.abspath(os.path.expanduser(args.out)) if args.out else os.path.join(os.getcwd(), "CK2_modding_skeleton")
    game_out = os.path.join(out, "game")
    ref_out = os.path.join(out, "DLC_text_reference")
    reports_out = os.path.join(out, "Reports")

    if not args.dry_run:
        if os.path.exists(out) and os.path.isfile(out):
            print(f"ОШИБКА: путь вывода занят файлом: {out}")
            sys.exit(1)
        if os.path.isdir(out) and os.listdir(out):
            if not args.force:
                print(f"ОШИБКА: папка вывода не пустая: {out}\nВыберите другой --out или удалите папку вручную (или --force при маркере скелета).")
                sys.exit(1)
            marker = os.path.join(out, MARKER)
            if not os.path.isfile(marker):
                print(f"ОШИБКА: в {out} нет маркера {MARKER} - --force не применён, чужие папки не трогаем.")
                sys.exit(1)
            print(f"--force: удаляю предыдущий скелет {out}")
            shutil.rmtree(out)

    print(f"Источник:  {root}")
    print(f"Скелет:    {out}{' (DRY-RUN, ничего не пишу)' if args.dry_run else ''}")
    print(f"DLC-зипы:  {args.dlc_zips}   Порог плейсхолдеров: {args.placeholder_threshold} Б")

    # ---------- План по файлам игры ----------
    plan = []  # dict(rel, ext, size, action, out_size)
    total_orig_size = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, root).replace("\\", "/")
            try:
                size = os.path.getsize(full)
            except OSError:
                size = 0
            action = classify(rel, size, args.placeholder_threshold, args.dlc_zips)
            if action == "placeholder":
                out_size = len(PLACEHOLDERS[os.path.splitext(rel)[1].lower()])
            elif action == "exclude":
                out_size = 0
            else:
                out_size = size
            plan.append({"rel": rel, "ext": os.path.splitext(rel)[1].lower(),
                         "size": size, "action": action, "out_size": out_size, "src": full})
            total_orig_size += size
    plan.sort(key=lambda r: r["rel"].lower())

    # ---------- План по тексту из DLC-зипов ----------
    dlc_dir = os.path.join(root, "dlc")
    zip_names = []
    if os.path.isdir(dlc_dir):
        zip_names = sorted(fn for fn in os.listdir(dlc_dir) if fn.lower().endswith(".zip"))
    ref_plan = []  # dict(zip, entry, size, action: extract/skip-order...)
    zip_errors = []
    for zip_name in zip_names:
        zpath = os.path.join(dlc_dir, zip_name)
        try:
            with zipfile.ZipFile(zpath) as zf:
                for info in zf.infolist():
                    entry = info.filename.replace("\\", "/").strip("/")
                    if not entry or info.is_dir():
                        continue
                    ext = os.path.splitext(entry)[1].lower()
                    ref_plan.append({"zip": zip_name, "entry": entry, "size": info.file_size,
                                     "text": ext in TEXT_EXTS})
        except Exception as e:
            zip_errors.append((zip_name, str(e)))

    # ---------- Сводные цифры ----------
    act = defaultdict(lambda: [0, 0])
    for r in plan:
        act[r["action"]][0] += 1
        act[r["action"]][1] += r["out_size"] if r["action"] != "exclude" else r["size"]
    game_out_size = sum(r["out_size"] for r in plan)
    by_top = defaultdict(lambda: [0, 0, 0, 0])  # orig files, orig size, out files, out size
    for r in plan:
        top = r["rel"].split("/")[0] if "/" in r["rel"] else "(корень)"
        by_top[top][0] += 1
        by_top[top][1] += r["size"]
        if r["action"] != "exclude":
            by_top[top][2] += 1
            by_top[top][3] += r["out_size"]
    ref_text = [r for r in ref_plan if r["text"]]
    ref_text_size = sum(r["size"] for r in ref_plan if r["text"])

    print(f"\nФайлов в оригинале: {len(plan):,} ({human(total_orig_size)})")
    for a in ("copy", "placeholder", "zip-copy", "zip-hardlink", "exclude"):
        if a in act:
            print(f"  {a:14} {act[a][0]:>6,} файлов, в скелете {human(act[a][1])}")
    print(f"Игровая копия (логически): {human(game_out_size)}; текст из DLC: {len(ref_text):,} файлов, {human(ref_text_size)}")

    if args.dry_run:
        print("\nDRY-RUN завершён: файлы не записывались.")
        return

    # ---------- Сборка ----------
    os.makedirs(game_out, exist_ok=True)
    os.makedirs(ref_out, exist_ok=True)
    os.makedirs(reports_out, exist_ok=True)
    with open(os.path.join(out, MARKER), "w", encoding="utf-8") as f:
        f.write("CK2 modding skeleton created by make_skeleton.py\n")
        f.write(f"Source: {root}\n")
        f.write(f"Created: {dt.datetime.now().isoformat(timespec='seconds')}\n")

    copied = placed = excluded = ziplinked = zipcopied = errors = 0
    for i, r in enumerate(plan, 1):
        if i % 2000 == 0:
            print(f"  ...{i:,}/{len(plan):,}")
        dest = os.path.join(game_out, r["rel"].replace("/", os.sep))
        try:
            if r["action"] == "exclude":
                excluded += 1
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            if r["action"] == "copy" or r["action"] == "zip-copy":
                shutil.copy2(r["src"], dest)
                if r["action"] == "copy":
                    copied += 1
                else:
                    zipcopied += 1
            elif r["action"] == "zip-hardlink":
                try:
                    os.link(r["src"], dest)
                except OSError:
                    shutil.copy2(r["src"], dest)
                ziplinked += 1
            elif r["action"] == "placeholder":
                data = PLACEHOLDERS[r["ext"]]
                with open(dest, "wb") as f:
                    f.write(data)
                try:
                    st = os.stat(r["src"])
                    os.utime(dest, (st.st_atime, st.st_mtime))
                except OSError:
                    pass
                placed += 1
        except OSError as e:
            errors += 1
            zip_errors.append((r["rel"], str(e)))

    # ---------- Текстовая распаковка DLC ----------
    ref_written = 0
    ref_skipped_unsafe = 0
    ref_rows = []
    for zip_name in zip_names:
        zbase = os.path.splitext(zip_name)[0]
        zpath = os.path.join(dlc_dir, zip_name)
        try:
            zf = zipfile.ZipFile(zpath)
        except Exception:
            continue
        with zf:
            dest_root = os.path.join(ref_out, zbase)
            for info in zf.infolist():
                entry = info.filename.replace("\\", "/").strip("/")
                if not entry or info.is_dir():
                    continue
                ext = os.path.splitext(entry)[1].lower()
                dest = os.path.join(dest_root, entry.replace("/", os.sep))
                dest_norm = os.path.normpath(dest)
                root_norm = os.path.normpath(dest_root)
                if os.path.commonpath([dest_norm, root_norm]) != root_norm or dest_norm == root_norm:
                    ref_skipped_unsafe += 1
                    continue
                if ext not in TEXT_EXTS:
                    continue
                try:
                    os.makedirs(os.path.dirname(dest_norm), exist_ok=True)
                    with zf.open(info) as s, open(dest_norm, "wb") as o:
                        shutil.copyfileobj(s, o, 1024 * 1024)
                    ref_written += 1
                    ref_rows.append({"Zip": zip_name, "EntryPath": entry, "Size": info.file_size})
                except Exception as e:
                    errors += 1
                    zip_errors.append((f"{zip_name}!{entry}", str(e)))

    # ---------- Проверка результата ----------
    expected = {r["rel"]: r["out_size"] for r in plan if r["action"] != "exclude"}
    found = {}
    for dirpath, _dn, filenames in os.walk(game_out):
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            found[os.path.relpath(full, game_out).replace("\\", "/")] = os.path.getsize(full)
    missing = [p for p in expected if p not in found]
    wrong = [p for p in expected if p in found and found[p] != expected[p]]
    extra = [p for p in found if p not in expected]
    check_ok = not missing and not wrong and not extra
    print(f"\nПроверка: файлов в скелете {len(found):,}; отсутствуют {len(missing):,}, размер не тот {len(wrong):,}, лишних {len(extra):,} -> {'OK' if check_ok else 'ЕСТЬ РАСХОЖДЕНИЯ'}")

    # ---------- Отчёты ----------
    manifest_rows = [{"RelativePath": r["rel"], "Action": r["action"], "Extension": r["ext"],
                      "OriginalSize": r["size"], "SkeletonSize": r["out_size"]} for r in plan]
    write_report(os.path.join(reports_out, "skeleton_manifest.csv"), manifest_rows,
                 ["RelativePath", "Action", "Extension", "OriginalSize", "SkeletonSize"])
    write_report(os.path.join(reports_out, "dlc_text_manifest.csv"), ref_rows,
                 ["Zip", "EntryPath", "Size"])
    if zip_errors:
        write_report(os.path.join(reports_out, "errors.csv"),
                     [{"Path": a, "Error": b} for a, b in zip_errors], ["Path", "Error"])

    L = []
    A = L.append
    A("# CK2 modding skeleton — сводка сборки")
    A("")
    A(f"- Источник: `{root}`")
    A(f"- Собрано: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    A(f"- Режим DLC-зипов в игровой копии: `{args.dlc_zips}`; порог плейсхолдеров: {args.placeholder_threshold} Б")
    A("")
    A("## Размеры")
    A("")
    A("| | Файлов | Размер |")
    A("|---|---:|---:|")
    A(f"| Оригинал | {len(plan):,} | {human(total_orig_size)} |")
    A(f"| Скелет: папка game\\ | {len(found):,} | {human(game_out_size)} (логически) |")
    A(f"| Скелет: DLC_text_reference\\ | {ref_written:,} | {human(ref_text_size)} |")
    if args.dlc_zips == "hardlink":
        A("| Примечание | | Жёсткие ссылки на зипы места на том же диске не занимают; логический размер выше включает их размер |")
    A("")
    A("## Действия по файлам")
    A("")
    A("| Действие | Файлов | Размер в скелете / исходный для исключённых |")
    A("|---|---|")
    for a in ("copy", "placeholder", "zip-copy", "zip-hardlink", "exclude"):
        if a in act:
            A(f"| {a} | {act[a][0]:,} | {human(act[a][1])} |")
    A("")
    A("## По папкам верхнего уровня")
    A("")
    A("| Папка | Было файлов | Было | Стало файлов | Стало |")
    A("|---|---:|---:|---:|---:|")
    for top in sorted(by_top, key=lambda k: -by_top[k][1]):
        o_f, o_s, n_f, n_s = by_top[top]
        A(f"| `{top}` | {o_f:,} | {human(o_s)} | {n_f:,} | {human(n_s)} |")
    A("")
    A("## Правила (как принято у нас)")
    A("")
    A("- Копируется как есть: все скрипты и тексты; корень (exe/dll); шрифты gfx/fonts*; bmp-данные корня map\\; папки pdx_browser, launcher, tutorial, connectui целиком; файлы не больше порога.")
    A("- Плейсхолдеры вместо медиа: картинки .dds/.tga/.bmp/.png → валидный 1x1; .wav/.ogg/.mp3 → валидная тишина. Имя и путь файла сохраняются.")
    A("- Не копируется: soundtrack\\, gfx/videos\\, *.pdb, dlc\\*.zip (в режиме none) — см. манифест, там каждый файл с действием.")
    A("- DLC_text_reference\\ — только текст из dlc-зипов, разложенный по архивам; игрой не загружается, это справочник.")
    A("")
    A("## Проверка и ошибки")
    A("")
    A(f"- Сверка манифеста с диском: {'OK' if check_ok else 'РАСХОЖДЕНИЯ'} (отсутствует {len(missing):,}, размер не тот {len(wrong):,}, лишних {len(extra):,})")
    A(f"- Ошибок при сборке: {errors:,}" + (f" (см. Reports\\errors.csv)" if zip_errors else ""))
    A(f"- Небезопасных записей в зипах пропущено: {ref_skipped_unsafe}")
    A("")
    A("## Запуск")
    A("")
    A("- Игра: Reports\\..\\game\\CK2game.exe (тот же лаунчер; моды берутся из обычной папки пользователя в Документах).")
    A("- Если DLC-зипы не включены (режим none), в лаунчере записи DLC есть (манифесты .dlc скопированы), но архивов за ними нет — контент этих паков не подгрузится. Для полноценных DLC выберите --dlc-zips copy или hardlink при пересборке.")
    with open(os.path.join(reports_out, "skeleton_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))

    print(f"\nГотово. Скопировано {copied:,}, плейсхолдеров {placed:,}, жёстких ссылок/копий зипов {ziplinked + zipcopied:,}, исключено {excluded:,}, ошибок {errors:,}")
    print(f"Текст из DLC: {ref_written:,} файлов ({human(ref_text_size)}), небезопасных пропущено {ref_skipped_unsafe}")
    print(f"Отчёты: {reports_out}")
    print(f"Игра-скелет: {game_out}\\CK2game.exe")


if __name__ == "__main__":
    main()
