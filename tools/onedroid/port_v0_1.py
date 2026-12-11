#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Apply OneDroid's first source port to the imported iDroid v0.4 snapshot."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def edit(path: str, old: str, new: str) -> None:
    file = ROOT / path
    source = file.read_text(encoding="utf-8")
    if new in source:
        return
    if old not in source:
        raise RuntimeError(f"patch anchor not found in {path}: {old[:90]!r}")
    if source.count(old) != 1:
        raise RuntimeError(f"expected one patch anchor in {path}, got {source.count(old)}")
    file.write_text(source.replace(old, new, 1), encoding="utf-8", newline="\n")


def flashlight_android() -> None:
    p = "app/src/dev/onedroid/panel/CameraLink.java"
    if not (ROOT / p).is_file():
        p = "app/src/dev/idroid/panel/CameraLink.java"
    edit(p,
         "import java.io.IOException;\nimport java.io.OutputStream;",
         "import java.io.IOException;\nimport java.io.InputStream;\nimport java.io.OutputStream;")
    edit(p,
         "        final boolean front;\n        Client(LocalSocket socket, boolean front) {\n            this.socket = socket;\n            this.front = front;\n        }",
         "        final boolean front;\n        boolean torchRequested;\n        Client(LocalSocket socket, boolean front) {\n            this.socket = socket;\n            this.front = front;\n        }")
    edit(p,
         "    private CameraCaptureSession session;\n    private Integer cameraRotation;",
         "    private CameraCaptureSession session;\n    private boolean torchAvailable;\n    private boolean torchEnabled;\n    private Integer cameraRotation;")
    edit(p,
         "            while (socket.getInputStream().read() == 1)\n                handler.post(() -> captureStill(active));",
         """            InputStream commands = socket.getInputStream();
            int command;
            while ((command = commands.read()) != -1) {
                switch (command) {
                    case 1: handler.post(() -> captureStill(active)); break;
                    case 2: handler.post(() -> setTorch(active, true)); break;
                    case 3: handler.post(() -> setTorch(active, false)); break;
                    default:
                        Log.w("iDroidCamera", "Unknown guest camera command: " + command);
                        return;
                }
            }""")
    edit(p,
         "        releaseCamera();\n        activeClient = client;",
         "        releaseCamera();\n        activeClient = client;\n        torchEnabled = client.torchRequested;")
    edit(p,
         "                Size[] sizes = yuvSizes(info);",
         "                boolean flashAvailable = Boolean.TRUE.equals(info.get(CameraCharacteristics.FLASH_INFO_AVAILABLE));\n                Size[] sizes = yuvSizes(info);")
    edit(p,
         "                        camera = device;\n                        cameraRotation = rotation;",
         """                        camera = device;
                        torchAvailable = flashAvailable;
                        if (!torchAvailable) {
                            torchEnabled = false;
                            client.torchRequested = false;
                        } else {
                            torchEnabled = client.torchRequested;
                        }
                        cameraRotation = rotation;""")
    edit(p,
         '            lens.put("width", still.getWidth()).put("height", still.getHeight());',
         '            lens.put("width", still.getWidth()).put("height", still.getHeight());\n            lens.put("torchAvailable", Boolean.TRUE.equals(info.get(CameraCharacteristics.FLASH_INFO_AVAILABLE)));')
    edit(p,
         """    private CaptureRequest request(int template, Surface target) throws CameraAccessException {
        CaptureRequest.Builder builder = camera.createCaptureRequest(template);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && cameraRotation != null)
            builder.set(CaptureRequest.SCALER_ROTATE_AND_CROP, cameraRotation);
        builder.addTarget(target);
        return builder.build();
    }""",
         """    private CaptureRequest request(int template, Surface target) throws CameraAccessException {
        CaptureRequest.Builder builder = camera.createCaptureRequest(template);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && cameraRotation != null)
            builder.set(CaptureRequest.SCALER_ROTATE_AND_CROP, cameraRotation);
        if (template == CameraDevice.TEMPLATE_PREVIEW) {
            builder.set(CaptureRequest.CONTROL_AE_MODE, CaptureRequest.CONTROL_AE_MODE_ON);
            builder.set(CaptureRequest.FLASH_MODE, torchEnabled
                    ? CaptureRequest.FLASH_MODE_TORCH : CaptureRequest.FLASH_MODE_OFF);
        }
        builder.addTarget(target);
        return builder.build();
    }

    /**
     * Camera2 torch control. Keep the requested state per guest client so a
     * command arriving while Camera2 is opening is not lost before onOpened().
     */
    private void setTorch(Client client, boolean enabled) {
        if (closed || current != client) return;
        client.torchRequested = enabled;
        if (activeClient != client) return;
        if (enabled && camera != null && !torchAvailable) {
            client.torchRequested = false;
            torchEnabled = false;
            Log.w("iDroidCamera", "Guest requested torch, but this camera has no flash");
            return;
        }
        torchEnabled = enabled;
        if (camera == null || session == null || reader == null) return;
        try {
            session.setRepeatingRequest(
                    request(CameraDevice.TEMPLATE_PREVIEW, reader.getSurface()), null, handler);
            Log.i("iDroidCamera", "Torch " + (enabled ? "enabled" : "disabled"));
        } catch (CameraAccessException | IllegalStateException e) {
            if (enabled) {
                torchEnabled = false;
                client.torchRequested = false;
            }
            Log.w("iDroidCamera", "Cannot change torch state", e);
        }
    }""")
    edit(p,
         "    private void releaseCamera() {\n        activeClient = null;",
         "    private void releaseCamera() {\n        if (activeClient != null) activeClient.torchRequested = false;\n        activeClient = null;\n        torchEnabled = false;\n        torchAvailable = false;")


def flashlight_guest_and_fwprep() -> None:
    p = "tools/fwprep/camera.go"
    edit(p,
         "\tHasAutoFocus                        *bool\n}",
         "\tHasAutoFocus                        *bool\n\tTorchAvailable                      *bool `json:\"torchAvailable\"`\n}")
    edit(p,
         """\t\tfor key, value := range map[string]*float64{"PixelSize": lens.PixelSize, "FocalLength": lens.FocalLength, "LensFNumber": lens.LensFNumber} {
\t\t\tif value != nil {
\t\t\t\tprops[key] = *value
\t\t\t}
\t\t}
\t\tdevice["iDroidLensProperties"] = props""",
         """\t\tfor key, value := range map[string]*float64{"PixelSize": lens.PixelSize, "FocalLength": lens.FocalLength, "LensFNumber": lens.LensFNumber} {
\t\t\tif value != nil {
\t\t\t\tprops[key] = *value
\t\t\t}
\t\t}
\t\tif lens.TorchAvailable != nil {
\t\t\tprops["TorchAvailable"] = *lens.TorchAvailable
\t\t}
\t\tdevice["iDroidLensProperties"] = props""")

    p = "guest/camera/provider.m"
    edit(p,
         "  bool hasStillOutput;\n  int width, height;",
         "  bool hasStillOutput;\n  bool torchAvailable;\n  int torchMode; /* AVCaptureDevice torch mode: off=0, on=1, auto=2 */\n  int width, height;")
    edit(p,
         """    @"MaximumFrameRate" : @30,

    @"SupportedColorSpaces" : @[ @0 ],""",
         """    @"MaximumFrameRate" : @30,
    @"TorchAvailable" : @(state->torchAvailable),
    @"TorchMode" : @(state->torchMode),
    @"TorchActive" : @(state->torchMode == 1 && state->control != 0),

    @"SupportedColorSpaces" : @[ @0 ],""")
    edit(p,
         "static int set(CFTypeRef o, CFStringRef k, CFTypeRef v) {",
         "static int start_stream(CFTypeRef stream);\nstatic int set(CFTypeRef o, CFStringRef k, CFTypeRef v) {")
    edit(p,
         """  if (CFEqual(k, CFSTR("FormatIndex")))
    return [(NSNumber *)v intValue] == 0 ? 0 : -12784;
  struct StreamState *state = CMBaseObjectGetDerivedStorage(o);""",
         """  if (CFEqual(k, CFSTR("FormatIndex")))
    return [(NSNumber *)v intValue] == 0 ? 0 : -12784;
  struct StreamState *state = CMBaseObjectGetDerivedStorage(o);
  if (CFEqual(k, CFSTR("TorchMode"))) {
    NSInteger requested = [(NSNumber *)v integerValue];
    if (requested < 0 || requested > 2) return -12784;
    int effective = requested == 1 ? 1 : 0;
    pthread_mutex_lock(&state->lock);
    if (effective && !state->torchAvailable) {
      pthread_mutex_unlock(&state->lock);
      return -12780;
    }
    int fd = state->control ? state->control - 1 : -1;
    if (fd >= 0) {
      const uint8_t command = effective ? 2 : 3;
      ssize_t n;
      do {
        n = send(fd, &command, 1, MSG_DONTWAIT);
      } while (n < 0 && errno == EINTR);
      if (n != 1) {
        pthread_mutex_unlock(&state->lock);
        return -12780;
      }
    }
    if (!state->properties)
      state->properties = [[NSMutableDictionary alloc] init];
    state->torchMode = requested;
    state->properties[@"TorchMode"] = @(requested);
    NSDictionary *enabled = state->properties[@"VideoOutputsEnabled"];
    BOOL hasOutputs = [enabled[@"PrimaryScaler"] boolValue] || [enabled[@"StillImage"] boolValue];
    BOOL shouldStart = effective && fd < 0;
    BOOL shouldStop = !effective && fd >= 0 && !hasOutputs;
    pthread_mutex_unlock(&state->lock);
    if (shouldStart) return start_stream(o);
    if (shouldStop) return stop_stream(o);
    return 0;
  }""")
    edit(p,
         """  int fd = state->control ? state->control - 1 : -1;
  state->control = 0;
  state->hasStillOutput = false;""",
         """  int fd = state->control ? state->control - 1 : -1;
  if (fd >= 0 && state->torchMode == 1) {
    const uint8_t torchOff = 3;
    send(fd, &torchOff, 1, MSG_DONTWAIT);
  }
  state->torchMode = 0;
  if (state->properties) state->properties[@"TorchMode"] = @0;
  state->control = 0;
  state->hasStillOutput = false;""")
    edit(p,
         """  if (!outputs.count) {
    pthread_mutex_unlock(&state->lock);
    return -12780;
  }
  bool front = state->front;""",
         """  bool torchOnly = state->torchMode == 1 && state->torchAvailable;
  if (!outputs.count && !torchOnly) {
    pthread_mutex_unlock(&state->lock);
    return -12780;
  }
  bool front = state->front;""")
    edit(p,
         """  state->control = control + 1;
  state->pumping = true;
  state->hasPumpThread = false;
  CFRetain(stream);
  pthread_mutex_unlock(&state->lock);
  dispatch_async(dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT, 0),""",
         """  state->control = control + 1;
  state->pumping = true;
  state->hasPumpThread = false;
  int initialTorchMode = state->torchMode;
  CFRetain(stream);
  pthread_mutex_unlock(&state->lock);
  dispatch_async(dispatch_get_global_queue(DISPATCH_QUEUE_PRIORITY_DEFAULT, 0),""")

    edit(p,
         """                 ^{
                   pump(stream, fd, session, outputs, front);
                 });
  return 0;""",
         """                 ^{
                   pump(stream, fd, session, outputs, front);
                 });
  if (initialTorchMode == 1) {
    const uint8_t torchOn = 2;
    ssize_t n;
    do {
      n = send(control, &torchOn, 1, MSG_DONTWAIT);
    } while (n < 0 && errno == EINTR);
    if (n != 1) {
      stop_stream(stream);
      return -12780;
    }
  }
  return 0;""")

    old_device = """static int device_copy(CFTypeRef o, CFStringRef k, CFAllocatorRef a,
                       CFTypeRef *out) {
  (void)a;
  *out = NULL;
  if (CFEqual(k, CFSTR("SupportedPropertiesDictionary")))
    *out = CFRetain((CFTypeRef) @{
      @"StreamArray" : [NSDictionary dictionary],
      @"Clock" : [NSDictionary dictionary]
    });
  else if (CFEqual(k, CFSTR("Clock")))
    *out = CFRetain(CMClockGetHostTimeClock());
  else if (CFEqual(k, CFSTR("StreamArray")))
    *out = CFRetain(*(CFArrayRef *)CMBaseObjectGetDerivedStorage(o));
  return *out ? 0 : -12784;
}
static void dispose(CFTypeRef dev) {
  CFArrayRef arr = *(CFArrayRef *)CMBaseObjectGetDerivedStorage(dev);
  if (arr)
    CFRelease(arr);
}
"""
    new_device = """struct DeviceState {
  CFArrayRef streams;
};

static int device_copy(CFTypeRef o, CFStringRef k, CFAllocatorRef a,
                       CFTypeRef *out) {
  (void)a;
  *out = NULL;
  struct DeviceState *device = CMBaseObjectGetDerivedStorage(o);
  if (CFEqual(k, CFSTR("SupportedPropertiesDictionary"))) {
    *out = CFRetain((CFTypeRef) @{
      @"StreamArray" : [NSDictionary dictionary],
      @"Clock" : [NSDictionary dictionary],
      @"TorchAvailable" : [NSDictionary dictionary],
      @"TorchMode" : [NSDictionary dictionary],
      @"TorchActive" : [NSDictionary dictionary]
    });
  } else if (CFEqual(k, CFSTR("Clock"))) {
    *out = CFRetain(CMClockGetHostTimeClock());
  } else if (CFEqual(k, CFSTR("StreamArray"))) {
    if (device->streams) *out = CFRetain(device->streams);
  } else if (device->streams && CFArrayGetCount(device->streams) > 0) {
    CFTypeRef stream = CFArrayGetValueAtIndex(device->streams, 0);
    return stream_copy(stream, k, a, out);
  }
  return *out ? 0 : -12784;
}

static int device_set(CFTypeRef o, CFStringRef k, CFTypeRef v) {
  struct DeviceState *device = CMBaseObjectGetDerivedStorage(o);
  if (!device->streams || CFArrayGetCount(device->streams) == 0)
    return -12780;
  CFTypeRef stream = CFArrayGetValueAtIndex(device->streams, 0);
  int err = set(stream, k, v);
  if (err || !CFEqual(k, CFSTR("TorchMode")))
    return err;
  if ([(NSNumber *)v integerValue] == 1)
    return start_stream(stream);

  struct StreamState *state = CMBaseObjectGetDerivedStorage(stream);
  pthread_mutex_lock(&state->lock);
  NSDictionary *enabled = state->properties[@"VideoOutputsEnabled"];
  BOOL hasOutputs = [enabled[@"PrimaryScaler"] boolValue] || [enabled[@"StillImage"] boolValue];
  pthread_mutex_unlock(&state->lock);
  return hasOutputs ? 0 : stop_stream(stream);
}

static void dispose(CFTypeRef dev) {
  struct DeviceState *device = CMBaseObjectGetDerivedStorage(dev);
  if (device->streams) {
    CFRelease(device->streams);
    device->streams = NULL;
  }
}
"""
    edit(p, old_device, new_device)
    edit(p,
         """static const struct Base dev_base = {.version = 1,
                                     .storage = sizeof(CFArrayRef),
                                     .copy = device_copy,
                                     .invalidate = stop,
                                     .finalize = dispose};""",
         """static const struct Base dev_base = {.version = 1,
                                     .storage = sizeof(struct DeviceState),
                                     .copy = device_copy,
                                     .set = device_set,
                                     .invalidate = stop,
                                     .finalize = dispose};""")
    edit(p,
         """    state->front = front;
    state->properties = [device[@"iDroidLensProperties"] mutableCopy];""",
         """    state->front = front;
    state->properties = [device[@"iDroidLensProperties"] mutableCopy];
    state->torchAvailable = [state->properties[@"TorchAvailable"] boolValue];
    state->torchMode = 0;""")
    edit(p,
         """  if (!err)
    *(CFArrayRef *)CMBaseObjectGetDerivedStorage(*out) = CFArrayCreateCopy(alloc, (CFArrayRef)streams);""",
         """  if (!err)
    ((struct DeviceState *)CMBaseObjectGetDerivedStorage(*out))->streams =
        CFArrayCreateCopy(alloc, (CFArrayRef)streams);""")


    p = "tools/fwprep/camera_test.go"
    edit(p,
         '\trear := \`{"Back Camera":{"width":4096,"height":3072}}\`',
         '\trear := \`{"Back Camera":{"width":4096,"height":3072,"torchAvailable":true}}\`')
    edit(p,
         '\tboth := \`{"Back Camera":{"width":4096,"height":3072},"Front Camera":{"width":3264,"height":2448}}\`',
         '\tboth := \`{"Back Camera":{"width":4096,"height":3072,"torchAvailable":true},"Front Camera":{"width":3264,"height":2448,"torchAvailable":false}}\`')
    edit(p,
         """\tfor _, class := range []string{"AppleCamera", "AppleM2ScalerCSCDriver"} {
\t\tif !bytes.Contains(first, []byte(class)) {
\t\t\tt.Fatalf("missing registry class %s", class)
\t\t}
\t}
}""",
         """\tfor _, class := range []string{"AppleCamera", "AppleM2ScalerCSCDriver"} {
\t\tif !bytes.Contains(first, []byte(class)) {
\t\t\tt.Fatalf("missing registry class %s", class)
\t\t}
\t}
\tdevices := got["AVCaptureDevices"].([]any)
\tavailability := map[string]bool{}
\tfor _, entry := range devices {
\t\tdevice := entry.(map[string]any)
\t\tprops := device["iDroidLensProperties"].(map[string]any)
\t\tavailable, ok := props["TorchAvailable"].(bool)
\t\tif !ok {
\t\t\tt.Fatalf("%s has no TorchAvailable property", device["uniqueName"])
\t\t}
\t\tavailability[device["uniqueName"].(string)] = available
\t}
\tif !availability["Back Camera"] {
\t\tt.Fatal("rear-camera torch availability was lost")
\t}
\tif availability["Front Camera"] {
\t\tt.Fatal("front-camera torch availability was changed")
\t}
}""")


def package_and_identity() -> None:
    for file in ROOT.rglob("*"):
        relative = file.relative_to(ROOT).parts
        if file == ROOT / "tools/onedroid/port_v0_1.py" or not file.is_file() or ".git" in relative or "build" in relative or "work" in relative:
            continue
        try:
            source = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        updated = source.replace("dev.idroid.panel", "dev.onedroid.panel")
        updated = updated.replace("dev/idroid/panel", "dev/onedroid/panel")
        updated = updated.replace("idroid.apk", "onedroid.apk")
        if updated != source:
            file.write_text(updated, encoding="utf-8", newline="\n")

    old_dir = ROOT / "app/src/dev/idroid/panel"
    new_dir = ROOT / "app/src/dev/onedroid/panel"
    if old_dir.exists():
        new_dir.parent.mkdir(parents=True, exist_ok=True)
        if new_dir.exists():
            raise RuntimeError(f"both Java package directories exist: {old_dir}, {new_dir}")
        old_dir.rename(new_dir)

    manifest = ROOT / "app/AndroidManifest.xml"
    source = manifest.read_text(encoding="utf-8").replace('android:label="iDroid"', 'android:label="OneDroid"')
    manifest.write_text(source, encoding="utf-8", newline="\n")
    for file in (ROOT / "app/res").glob("values*/strings.xml"):
        source = file.read_text(encoding="utf-8").replace("iDroid", "OneDroid")
        file.write_text(source, encoding="utf-8", newline="\n")

    updater = ROOT / "app/src/dev/onedroid/panel/UpdateCheck.java"
    source = updater.read_text(encoding="utf-8")
    source = source.replace("https://api.github.com/repos/tiann/iDroid/releases/latest",
                            "https://api.github.com/repos/ArtemITuser/OneDroid/releases/latest")
    source = source.replace("https://github.com/tiann/iDroid", "https://github.com/ArtemITuser/OneDroid")
    updater.write_text(source, encoding="utf-8", newline="\n")


def branding() -> None:
    (ROOT / "app/res/values/colors.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        '    <color name="ic_launcher_background">#101827</color>\n</resources>\n', encoding="utf-8")
    foreground = """<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp" android:height="108dp"
    android:viewportWidth="108" android:viewportHeight="108">
    <path android:fillColor="#42C8F5" android:fillType="evenOdd"
        android:pathData="M35,12 C18,12 7,24 7,41 V67 C7,84 18,96 35,96 H39 C56,96 67,84 67,67 V41 C67,24 56,12 39,12 Z M35,28 H39 C46,28 51,33 51,41 V67 C51,75 46,80 39,80 H35 C28,80 23,75 23,67 V41 C23,33 28,28 35,28 Z" />
    <path android:fillColor="#F5F7FB"
        android:pathData="M53,12 H68 C87,12 100,25 100,44 V64 C100,83 87,96 68,96 H53 V80 H68 C78,80 84,74 84,64 V44 C84,34 78,28 68,28 H53 Z" />
</vector>
"""
    monochrome = foreground.replace("#42C8F5", "#FFFFFFFF").replace("#F5F7FB", "#FFFFFFFF")
    (ROOT / "app/res/drawable/ic_launcher_foreground.xml").write_text(foreground, encoding="utf-8")
    (ROOT / "app/res/drawable/ic_launcher_monochrome.xml").write_text(monochrome, encoding="utf-8")

    boot = ROOT / "app/src/dev/onedroid/panel/BootAnimation.java"
    boot.write_text("""// SPDX-License-Identifier: GPL-3.0-or-later

package dev.onedroid.panel;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;

/** OneDroid's own O/D mark, used while the guest system is starting. */
final class BootAnimation {
    static final float INTRO = 1.5f;
    static final float WIDTH = 150, TOP = -64, BOTTOM = 64;
    private static final int CYAN = 0xFF42C8F5, WHITE = 0xFFF5F7FB;
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path ring = new Path();
    private final Path letterD = new Path();

    BootAnimation() {
        ring.setFillType(Path.FillType.EVEN_ODD);
        ring.addRoundRect(-70, -64, -4, 64, 32, 32, Path.Direction.CW);
        ring.addRoundRect(-52, -46, -22, 46, 15, 15, Path.Direction.CCW);
        letterD.moveTo(-4, -64);
        letterD.lineTo(22, -64);
        letterD.cubicTo(62, -64, 76, -42, 76, 0);
        letterD.cubicTo(76, 42, 62, 64, 22, 64);
        letterD.lineTo(-4, 64);
        letterD.lineTo(-4, 42);
        letterD.lineTo(22, 42);
        letterD.cubicTo(48, 42, 54, 25, 54, 0);
        letterD.cubicTo(54, -25, 48, -42, 22, -42);
        letterD.lineTo(-4, -42);
        letterD.close();
    }

    void draw(Canvas canvas, float cx, float cy, float unit, float seconds) {
        float pulse = 1.0f + 0.025f * (float) Math.sin(Math.max(0, seconds) * Math.PI * 1.4);
        canvas.save();
        canvas.translate(cx, cy);
        canvas.scale(unit * pulse, unit * pulse);
        paint.setStyle(Paint.Style.FILL);
        paint.setColor(CYAN);
        paint.setAlpha(255);
        canvas.drawPath(ring, paint);
        paint.setColor(WHITE);
        canvas.drawPath(letterD, paint);
        canvas.restore();
    }
}
""", encoding="utf-8", newline="\n")

    logo_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108">
  <rect width="108" height="108" rx="24" fill="#101827"/>
  <path fill="#42C8F5" fill-rule="evenodd" d="M35 12C18 12 7 24 7 41v26c0 17 11 29 28 29h4c17 0 28-12 28-29V41c0-17-11-29-28-29zm0 16h4c7 0 12 5 12 13v26c0 8-5 13-12 13h-4c-7 0-12-5-12-13V41c0-8 5-13 12-13z"/>
  <path fill="#F5F7FB" d="M53 12h15c19 0 32 13 32 32v20c0 19-13 32-32 32H53V80h15c10 0 16-6 16-16V44c0-10-6-16-16-16H53z"/>
</svg>
"""
    boot_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108">
  <rect width="108" height="108" rx="24" fill="#101827"/>
  <g>
    <path fill="#42C8F5" fill-rule="evenodd" d="M35 12C18 12 7 24 7 41v26c0 17 11 29 28 29h4c17 0 28-12 28-29V41c0-17-11-29-28-29zm0 16h4c7 0 12 5 12 13v26c0 8-5 13-12 13h-4c-7 0-12-5-12-13V41c0-8 5-13 12-13z"/>
    <path fill="#F5F7FB" d="M53 12h15c19 0 32 13 32 32v20c0 19-13 32-32 32H53V80h15c10 0 16-6 16-16V44c0-10-6-16-16-16H53z"/>
    <animateTransform attributeName="transform" type="scale" values="1;1.035;1" dur="1.8s" repeatCount="indefinite" additive="sum"/>
  </g>
</svg>
"""
    (ROOT / "assets/onedroid-logo.svg").write_text(logo_svg, encoding="utf-8")
    (ROOT / "assets/onedroid-boot.svg").write_text(boot_svg, encoding="utf-8")
    for old in (ROOT / "assets/idroid-logo.svg", ROOT / "assets/idroid-boot.svg"):
        if old.exists():
            old.unlink()

    generator = """#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
\"\"\"Validate the checked-in OneDroid launcher and web marks.\"\"\"
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
required = [
    ROOT / "app/res/drawable/ic_launcher_foreground.xml",
    ROOT / "app/res/drawable/ic_launcher_monochrome.xml",
    ROOT / "assets/onedroid-logo.svg",
    ROOT / "assets/onedroid-boot.svg",
]
missing = [str(path.relative_to(ROOT)) for path in required if not path.is_file()]
if missing:
    raise SystemExit("Missing OneDroid brand assets: " + ", ".join(missing))
print("OneDroid brand assets are present.")
"""
    (ROOT / "tools/gen_logo.py").write_text(generator, encoding="utf-8", newline="\n")

    for file in ROOT.rglob("*"):
        relative = file.relative_to(ROOT).parts
        if file == ROOT / "tools/onedroid/port_v0_1.py" or not file.is_file() or ".git" in relative or "build" in relative or "work" in relative:
            continue
        try:
            source = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        updated = source.replace("assets/idroid-logo.svg", "assets/onedroid-logo.svg")
        updated = updated.replace("assets/idroid-boot.svg", "assets/onedroid-boot.svg")
        if updated != source:
            file.write_text(updated, encoding="utf-8", newline="\n")

    readme = """# OneDroid

An independent experimental fork of [iDroid](https://github.com/tiann/iDroid), an arm64
compatibility project that runs unmodified iOS user space on Android.

OneDroid keeps the upstream GPL-3.0-or-later code and adds its own application identity,
hardware-bridge work and device-focused fixes. It is not affiliated with Apple, Google or
the upstream project's maintainers.

## Current development target

- Xiaomi 2510EPC8BG (flourite), Qualcomm SM7635
- Android 16 / API 36
- Linux 6.1.157
- Upstream baseline: iDroid v0.4

## Hardware bridge status

| Component | State |
|---|---|
| Camera preview / capture | Preserved from upstream v0.4 |
| Camera torch | Initial Camera2 + guest control bridge; requires on-device verification |
| Bluetooth LE / Classic | Not implemented yet |
| Wi-Fi interface in guest iOS | Not implemented; Android outbound network sharing is not a Wi-Fi device |
| Cellular status / data | Not implemented; modem and CommCenter integration remain open |

The torch bridge uses the active Camera2 session, advertises availability only when Android
reports a flash unit, and keeps command state per camera connection. Do not treat it as
verified until tested on the target phone.

## Build

See docs/building.md for upstream build requirements. The guest camera provider requires
macOS and Xcode; the Android application requires Android SDK 36, NDK 29, Go, CMake and
Ninja. Hardware GPU libraries are built separately as described by the upstream docs.

## Upstream and licensing

- Upstream source: https://github.com/tiann/iDroid
- Upstream baseline: tag v0.4
- License: GPL-3.0-or-later (see LICENSE)
- Original contributors and copyright notices are retained.

OneDroid is an unofficial fork. Its name, Android package (dev.onedroid.panel), icon and
boot mark are distinct from the upstream project.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8", newline="\n")

    trademarks = """# OneDroid identity

OneDroid is an unofficial fork of tiann/iDroid (https://github.com/tiann/iDroid).
It uses its own app name, Java package, launcher artwork and boot animation. It does not
use the upstream project's name or picture as its product identity.

The upstream source remains under GPL-3.0-or-later. Existing copyright, SPDX and third-party
notices are retained. OneDroid is not affiliated with or endorsed by Apple, Google, or the
upstream project's maintainers.
"""
    (ROOT / "TRADEMARKS.md").write_text(trademarks, encoding="utf-8", newline="\n")

    roadmap = """# OneDroid hardware bridge roadmap

## Torch

The first implementation extends the existing camera socket command channel:

- 1: still capture (existing command)
- 2: torch on
- 3: torch off

Android applies torch state through the active Camera2 preview request with
FLASH_MODE_TORCH; it does not open a second camera session. The guest provider exposes
TorchAvailable, TorchMode and TorchActive on its capture device and can establish a
torch-only Camera2 session when iOS requests the torch without a video output.

The capability is advertised from CameraCharacteristics.FLASH_INFO_AVAILABLE, not guessed.
The change still needs Xcode compilation and testing on the target phone, including repeated
on/off, app backgrounding, camera close, permission denial and a camera without flash.

## Bluetooth

The v0.4 logs show bluetoothd stopping at guest brk instructions; the first captured
message is CoreFoundation (ipc/rcv) invalid name. The available log does not symbolicate
the guest address, so it does not yet identify a specific missing HCI call or driver.

A real implementation needs a host Bluetooth transport and a guest IOKit/HCI provider.
Adding Android permissions alone is not sufficient. BLE should be brought up first, then
Classic profiles.

## Wi-Fi and Cellular

iDroid's existing network sharing provides outbound connectivity through Android; it does not
make Android's Wi-Fi chipset appear as an iOS Wi-Fi interface. A real Wi-Fi integration needs
a guest network-interface provider and a bidirectional packet transport. An Android VPN/TUN
path is a possible host-side mechanism but would require explicit user consent and careful
routing.

Cellular status requires a telephony bridge and a guest-facing service. Modem control,
baseband firmware and full CommCenter behavior are separate work and must not be simulated
with static IOKit properties.
"""
    (ROOT / "docs/onedroid-hardware-bridges.md").write_text(roadmap, encoding="utf-8", newline="\n")

    build = ROOT / "scripts/build-apk.sh"
    source = build.read_text(encoding="utf-8").replace("idroid.apk", "onedroid.apk")
    build.write_text(source, encoding="utf-8", newline="\n")


def main() -> None:
    flashlight_android()
    flashlight_guest_and_fwprep()
    package_and_identity()
    branding()
    print("OneDroid v0.1 source port applied.")


if __name__ == "__main__":
    main()
