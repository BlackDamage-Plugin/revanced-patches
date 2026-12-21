#!/usr/bin/env python3
"""UIAutomator tabanı hızlı dokunma yardımcısı (Mobil + TV AVD akışları).

Kullanım:
  ui_tap.py tap-text "Connect"       metninde (büyük/küçük duyarsız) ara, merkezine dokun
  ui_tap.py tap-desc "Settings"      content-desc içinde ara
  ui_tap.py tap-id "confirm"         resource-id içinde ara (EditText öncelikli)
  ui_tap.py tap-edit                 ilk EditText'e dokun
  ui_tap.py tap-edit-id "username"   resource-id eşleşen EditText'e dokun
  ui_tap.py dump-save <yerel-yol>    o anki hiyerarşiyi kaydet
"""
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

REMOTE = "/sdcard/trsub-win.xml"
LOCAL = "/tmp/trsub-win.xml"


def adb(*args, timeout=60):
    return subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)


def dump_root():
    adb("shell", "uiautomator", "dump", REMOTE, timeout=90)
    r = adb("pull", REMOTE, LOCAL, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"uiautomator pull başarısız: {r.stderr[-300:]}")
    return ET.parse(LOCAL).getroot()


def parse_bounds(node):
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds") or "")
    if not m:
        return None
    x1, y1, x2, y2 = map(int, m.groups())
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2, y2)


def find(root, mode, value):
    value = (value or "").lower()
    candidates = []
    for node in root.iter("node"):
        text = (node.get("text") or "")
        desc = (node.get("content-desc") or "")
        rid = (node.get("resource-id") or "")
        cls = (node.get("class") or "")
        matched = False
        if mode == "text" and value and value in text.lower():
            matched = True
        elif mode == "desc" and value and value in desc.lower():
            matched = True
        elif mode == "id" and value and value in rid.lower():
            matched = True
        elif mode == "edit" and "edittext" in cls.lower():
            matched = True
        elif mode == "edit-id" and value and value in rid.lower() and "edittext" in cls.lower():
            matched = True
        if not matched:
            continue
        b = parse_bounds(node)
        if b is None:
            continue
        x1, y1, x2, y2 = b
        area = (x2 - x1) * (y2 - y1)
        is_edit = 0 if "edittext" in cls.lower() else 1
        is_clickable = 0 if (node.get("clickable") or "") == "true" else 1
        candidates.append((is_clickable, is_edit, area, node, b))
    if not candidates:
        return None
    candidates.sort(key=lambda c: (c[0], c[1], c[2]))
    return candidates[0][3], candidates[0][4]


def tap_bounds(bounds):
    x1, y1, x2, y2 = bounds
    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
    r = adb("shell", "input", "tap", str(cx), str(cy))
    print(f"tap ({cx},{cy}) rc={r.returncode}")
    return r.returncode == 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    mode = sys.argv[1]
    value = sys.argv[2] if len(sys.argv) > 2 else ""
    try:
        root = dump_root()
    except Exception as ex:  # noqa: BLE001
        print(f"dump hatası: {ex}")
        return 1
    if mode == "dump-save":
        dest = sys.argv[2] if len(sys.argv) > 2 else LOCAL
        try:
            with open(LOCAL, "rb") as f:
                data = f.read()
            with open(dest, "wb") as f:
                f.write(data)
            print(f"dump kaydedildi: {dest} ({len(data)} bayt)")
            return 0
        except Exception as ex:  # noqa: BLE001
            print(f"dump-save hatası: {ex}")
            return 1
    mapping = {"tap-text": "text", "tap-desc": "desc", "tap-id": "id",
               "tap-edit": "edit", "tap-edit-id": "edit-id"}
    find_mode = mapping.get(mode)
    if find_mode is None:
        print(f"bilinmeyen mod: {mode}")
        return 2
    found = find(root, find_mode, value)
    if not found:
        print(f"bulunamadı: mode={mode} value={value!r}")
        return 1
    node, bounds = found
    print(f"hedef: text={node.get('text')!r} desc={node.get('content-desc')!r} "
          f"rid={node.get('resource-id')!r} class={node.get('class')!r} bounds={bounds}")
    ok = tap_bounds(bounds)
    time.sleep(0.6)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
