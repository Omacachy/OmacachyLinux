# Handheld Edition Setup & Device Notes

Omacachy's handheld edition replaces HHD with `inputplumber` and `steamos-manager`, configured by `omacachy-apply-handheld`.

## GPD Win Mini 2025 (`G1617-01`)

### Back Paddles (`L4` / `R4`) Not Registering

Factory `G1617-01` units ship with `L4` and `R4` unmapped (`0x0000`) in the WinControls MCU (`2f24:0135`) until configured on Windows or via Linux tools. On Omacachy, Omacachy's `inputplumber` build debounces both stock WinControls defaults (`PrintScreen` / `Pause`) and HHD defaults (`F20` / `F21`) as held `L4` and `R4` events.

If `L4` or `R4` does not register at all (for example on a fresh machine that never ran Windows WinControls or HHD), install `OpenWinControlsCLI` (or `OpenWinControls`) and program the controller mapping memory (this writes the button map, not the MCU firmware image; MCU firmware `>= 5.03`, such as `X510K504`, is required and supported on `G1617-01`):

```bash
git clone --recursive https://github.com/OpenWinControls/OpenWinControlsCLI.git
cd OpenWinControlsCLI
cmake -B build -DCMAKE_BUILD_TYPE=Release
make -C build -j"$(nproc)"
sudo ./build/OpenWinControlsCLI set l4 f20 r4 f21
```

Alternatively, bind `l4 printscreen r4 pause` (InputPlumber's default GPD mapping):

```bash
sudo ./build/OpenWinControlsCLI set l4 printscreen r4 pause
```

Avoid binding mouse-button codes (`BTN_LEFT`/`BTN_RIGHT`/`BTN_MIDDLE`) to `L4` or `R4`; GPD controller firmware ignores mouse codes on back paddles after boot until the hardware slider is toggled to Mouse mode once.

To run `OpenWinControlsCLI` without `sudo`, add udev permissions and reload rules:

```ini
# /etc/udev/rules.d/70-gpd-controller.rules
SUBSYSTEMS=="usb", ATTRS{idVendor}=="2f24", ATTRS{idProduct}=="0135", TAG+="uaccess"
SUBSYSTEMS=="usb", ATTRS{idVendor}=="2f24", ATTRS{idProduct}=="0137", TAG+="uaccess"
```

### Physical Mode Slider & Touchpad

- **Gamepad vs Mouse slider**: Switching the slider to Mouse mode physically disconnects `045e:028e` (`Microsoft X-Box 360 pad`) over USB and exposes cursor/wheel controls on `hidraw0` plus `WASD`/arrow keys on `hidraw1`. Omacachy leaves the cursor interface unmanaged so Hyprland/libinput handles it natively while forwarding `WASD`/arrows/Home/End through `inputplumber`.
- **I2C touchpad (`HTIX5288:00 0911:5288`)**: Intentionally left unmanaged by `inputplumber` so Hyprland/libinput keeps native multitouch gestures and two-finger scrolling on desktop.
- **Suspend recovery**: `omacachy-apply-handheld` enables `inputplumber-suspend.service` so virtual targets tear down cleanly before `sleep.target` and recreate on wake.

## InputPlumber Fork Maintenance

Omacachy tracks `ShadowBlip/InputPlumber` on `main` in `https://github.com/Omacachy/InputPlumber.git`, with Omacachy device/driver patches maintained on the `omacachy` branch and exported as patches under `packages/inputplumber/patches/`.
