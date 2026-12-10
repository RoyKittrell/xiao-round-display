# Gym Display profile

Gym currently targets the standard XIAO ESP32-S3 with OPI PSRAM and the Seeed
Round Display. Use the FQBN in `device_profiles/catalog.json`. Connect its external
antenna for Wi-Fi/Bluetooth. USB or a suitable external USB power source can run
it; the optional RTC coin cell is not required for operation.

## Sensor and wiring

The input expects a verified passive contact closure between **D2 (GPIO3)** and
**GND**, using the internal pull-up and 5 ms stable debounce. The original bike
console must be disconnected. Establish that the bike jack really exposes a
passive switch before wiring; an active sensor or powered console signal requires
appropriate electrical interfacing. Do not connect an unknown output to a GPIO.
Cable colours are not standard: map the socket contacts with a meter. A mono plug
can short a stereo socket's ring and sleeve together. No SD card is initialised,
because the Round Display's SD chip select also uses D2.

Pedal logging runs separately from rendering and Bluetooth. LittleFS appends
`/pedals.csv` across resets, up to 1 MiB, with no automatic log erasure. Stop and
wait at least two seconds before removing power. The user LED shows recording
readiness and accepted closures; a readiness heartbeat alone does not prove the
sensor is connected. Completely erased storage can be initialized for first use;
existing or unrecognized filesystem data is never automatically formatted.

Count ten complete forward pedal turns and compare accepted closures to establish
pulses per revolution. The originating bike produced one closure per full turn;
other bikes require their own calibration. `PPR n` accepts 1–16 and saves it.

## Estimated power

The current user-selected prototype model is:

```
watts = (28 + (resistance - 1) * 18 / 7) * (crank_RPM / 60)^2
```

Resistance is manually selected from 1–8. The result is rounded to whole watts.
It gives 28–46 W at 60 RPM and 63–104 W at 90 RPM. This is a heuristic informed
by a slow force test and comparison with home exercise bikes, not a measured
power curve for arbitrary bikes. Adjust `EstimatedPower.h` for another setup.
Do not interpret it as a calibrated power meter or a precise calorie estimate.
The Watch power field does not convey the display's estimated-power label.

All calculation runs on the XIAO. Standard CSC service 0x1816 and Cycling Power
service 0x1818 transmit accepted real crank events and estimated watts. They do
not implement certified GymKit or NFC pairing. Start an Indoor Cycle workout and
select the sensor in Watch Bluetooth settings. Depending on cached services,
forgetting and pairing again may be needed after a firmware service change.

## Apple Watch wheel-size setup

Configure the paired sensor's wheel size before testing speed and distance:

1. On the Watch, open **Settings → Bluetooth** and find **Gym Xiao** under
   **Health Devices** if that section is shown.
2. Tap **ⓘ**, then **Set Up Device / Wheel Size**; names vary with watchOS.
3. Enter **2100 mm circumference** if a custom value is available. If the menu
   lists tyre sizes such as inches, 650A or 700C, choose **700C**. Select
   **23 mm / 23C** if a tyre width is requested. The common 700 × 23C preset is
   approximately 2096 mm, close to the firmware's 2100 mm virtual wheel; broad
   presets can differ slightly between receiving devices.
4. Record a short **Indoor Cycle** workout and compare the receiver's speed and
   distance with the XIAO. Check the saved workout summary too.

This setting describes a **virtual wheel**, even on a folding bike with no road
wheel. It is separate from **Ride Data → distance per pedal turn**, which must
be calibrated against the bike's console. Do not enter metres per pedal turn as
wheel circumference. An incorrect receiver wheel size scales speed/distance
incorrectly; it does not change the cadence or power calculations.

Wheel-size setup does not guarantee that Apple's native Indoor Cycle summary
will display or save speed/distance. That integration remains unverified; see
[ride-data validation](../device_profiles/gym/RIDE_METRICS.md).

Only real sensor events feed the Watch. Demo Mode animates the display without
fabricating workout events. Power returns to zero after no event for the greater
of four seconds or three previous crank intervals. Two crank events are needed
to establish cadence after boot/calibration.

## Controls and connections

Tap the large number to cycle Watts, RPM, Total Km (Total Mi in imperial units) and elapsed ride time (hh:mm).
The selection persists. Every startup resets distance, time, work, averages and
peaks; stopping pedalling retains the current ride. Reset-button and OTA restarts
also start fresh. Settings/calibration and raw pedal logs are retained.
Use the on-screen +/- buttons to match the bike's actual resistance setting.
A right-edge downward drag dims the backlight. The helper's Pulses submenu
controls the glow separately. Device Settings exposes a saved 1–24 character
printable ASCII title as well as the Mac-local device name.

The Mac prefers USB, then the paired certificate-pinned Wi-Fi connection.
Bluetooth on the Gym profile is reserved for cycling sensors, including the
standard wheel-counter control point; it offers no helper/settings control writes. Wi-Fi settings are provisioned over USB. Neither the laptop nor Wi-Fi
is needed for local sensing, display, calculation or Watch notifications.
Same-profile updates can use paired Wi-Fi after one USB bootstrap; see
[OTA.md](../device_profiles/OTA.md). Automatic sleep/wake and battery logging are described below.

## Battery indicator (Gym firmware r24)

The top of every ride screen shows a small battery icon and approximate charge
percentage, rounded to 5%. At 20% or less it is amber; at 10% or less it is red.
The tilde means this is a voltage estimate, not a calibrated fuel gauge.
Charging and exercise load can change the displayed estimate. No charging icon
is inferred: this circuit does not expose charger state to the firmware.

Connect the single-cell 3.7 V LiPo to the Round Display battery socket. Enable
its A0 battery-read switch (KE1 on revision 1.1); keep the D6/backlight switch
in its existing working position. Firmware samples A0 as an input through the
board's 470k/470k divider, uses calibrated ADC millivolts multiplied by two,
median-filters 16 samples and smooths readings every two seconds. It never drives
A0 or changes the D2 pedal input. Out-of-range readings show `--%`; check the
battery-read switch and connector if that appears. A disconnected/floating A0
cannot always be distinguished from a real voltage, so enable the switch.

`STATUS` includes `BATTERY millivolts=... percent=... estimated=1 pin=A0 divider=2`.
[Seeed circuit reference](https://wiki.seeedstudio.com/seeedstudio_round_display_usage/).

## Automatic sleep (Gym firmware r27)

After 30 minutes without a debounced physical pedal-switch change, Gym XIAO
flushes its logs, retains Bluetooth sensor continuity in RTC memory, blanks/sleeps the LCD,
turns off the backlight and radios, and enters ESP32 deep sleep. Demo Mode stays
awake for desk use. Detected/declared USB power and the active Watch recovery
window also defer automatic sleep. OTA transfers reserve the device against sleep.

Movement changes D2/GPIO3 and wakes it. The wake level is selected opposite the
stationary switch state, so a pedal parked over the magnet cannot cause a wake
loop. The first closure that wakes the device is credited once. Opening the
switch wakes without adding a turn. Boot/reconnection takes a few seconds; very
fast turns during early boot can be missed. Touch and Wi-Fi cannot wake it.

After this 30-minute inactivity timeout, pedal wake starts a **fresh ride at
zero**: distance, work, elapsed/moving time, averages and peaks reset. The wake
closure counts toward the new ride. Bluetooth wheel/crank sensor counters and
accumulated sensor energy remain continuous across sleep for connected clients;
they are separate from local ride totals. Cadence starts at zero and acquires a
new complete interval after the uncertain wake closure, avoiding a startup spike.
The old ride is never restored, even if the sleep itself was brief. Retained
RTC memory is used only for sensor continuity. Power-on, reset and OTA restarts
also start fresh. Settings and distance calibration remain unchanged.

A physical off/on resets the ride only if it actually removes power: unplug USB
first, because USB can keep the XIAO powered when the display switch is off.
The peripheral boards still draw some standby power; sleep is not battery
isolation. `STATUS` reports the 1800-second limit and whether this boot resumed.
`SLEEP NOW` schedules the same sleep path after 1.5 seconds for bench testing;
it does not change the normal 30-minute timeout.

## Battery history and runtime estimates (Gym firmware r28)

The controller logs a sample each minute plus boot, sleep, wake, source changes,
user-confirmed full charge and firmware restarts. `/battery.csv` and
`/battery-prev.csv` are rotated at 256 KiB each, independently of pedal logs.
Samples include millivolts, approximate percentage, lifetime awake/sleep/USB/
battery time, actual pedalling time, cycle awake/sleep totals, brightness, Wi-Fi
connection and Watch subscriptions. No network credentials enter these logs.
Sleep duration is recorded on the next pedal wake; there are no periodic radio
wakeups just to log it. Logging continues independently of fresh ride resets.

Aggregate counters and learned estimates are checkpointed in NVS every five
minutes and at boot, sleep, source changes, full-charge marking and OTA restart.
An abrupt physical power loss can lose up to five minutes of aggregate counters;
CSV samples are flushed every minute. Time physically switched off is unknown,
not counted as sleep. An NVS checkpoint failure or insufficient filesystem space
is exposed as `BATTERYLOG ok=0`; the logger never formats or deletes pedal data.

Power source defaults to AUTO: the ESP32-S3 hardware USB SOF connection detects a
live laptop USB link even if no serial monitor is open. That time is excluded
from discharge training. Without a live USB host it is **battery assumed**,
not proof that external power is absent: wall chargers and suspended laptops can
be invisible. Override with `BATTERY SOURCE USB` for an undetectable charger,
`BATTERY SOURCE BATTERY` to confirm battery-only testing, or
`BATTERY SOURCE AUTO` to resume laptop detection. Source changes during deep
sleep cannot be observed, so sleep estimates also depend on that assumption.

`BATTERY FULL` marks **user-confirmed** full charge (use the charging LED, not
just the displayed percentage). If USB is detected, it arms a cycle that begins
on disconnection; on battery it begins immediately. Charge detection never marks
full automatically. Each cycle records mixed awake and sleep hours, allowing a
real usage pattern to be compared with projected all-awake/all-asleep runtimes.
A new full marker preserves lifetime observations and history.

Active observations need a continuous battery-only period of at least 30 minutes
and a 10-percentage-point decline, after allowing two minutes for voltage settling
at a source change. Sleep observations need at least six hours and a 10-point
decline with no USB observed at either end. Rising/invalid voltage percentages
are excluded. `active_full_h=0` or `sleep_full_h=0` means **learning**, never an
infinite runtime. Projections scale observed percentage loss to a full charge;
they are approximate, not measured capacity or promises of time remaining.
Brightness, radio activity, battery age/temperature and voltage recovery affect
them. Very low sleep drain may require days to measure; do not extrapolate from
noise or a short sleep test. No current sensor or charger-status GPIO was added.

`BATTERY STATS` returns counters and estimates. `BATTERY LOG CURRENT 0` and
`BATTERY LOG PREV 0` read 512-byte chunks with byte offsets over authenticated
Wi-Fi or USB, keeping replies within the transport buffer. Export with:

```
python3 tools/export_battery_log.py \
  --device usb:YOUR_CONTROLLER_SERIAL --output /tmp/xiao-battery-history
```

The exporter saves both CSVs and `battery-report.json`. It checks for rotation
mid-export and does not change source/full-charge state or wake a sleeping unit.

## Watch reconnection watchdog (Gym firmware r29)

After a Bluetooth disconnect, a non-blocking main-loop watchdog immediately
restarts connectable advertising if it is inactive, then checks once a second
for 15 minutes. It retries a failed advertising start without rebooting the
controller, invalidating GATT or clearing bonds. Healthy advertising and active
connections are left alone. A successful connection ends the recovery window.
The normal 30-minute inactivity sleep is deferred while that window is active;
ride totals and sensor counters continue unchanged. After the window expires,
ordinary advertising remains available with a 30-second health check.

The Watch is the BLE central and decides when to connect/subscribe. This cannot
force a reconnection, pause its Workout app or backfill live cadence/power samples
missed while disconnected. BLE diagnostics include remaining retry seconds,
advertising activity, restart attempts and failed attempts. The physical recovery
test is separate from host tests; do not install during an active workout.

## Main ride time metric (Gym firmware r30)

The large number now cycles Watts → RPM → Total Km/Mi → Ride Time → Watts.
Ride Time uses elapsed ride time from the first pedal event, formatted `hh:mm`
(e.g. `00:45` or `03:24`); short breaks are included. It does not wrap at 24 hours.
The fourth selection persists like the existing metrics. Display-only Demo Mode
uses its separate simulated ride clock. Speed and distance remain on the small
summary row. The existing ride reset rules are unchanged. This build includes
the r29 reconnect watchdog; install only after the current workout has finished.

## USB/battery panel and charging availability (Gym firmware r31)

A cyan `USB` suffix appears beside the approximate battery percentage when a
live laptop USB host is detected or external USB power is explicitly declared.
Tap the top battery badge to open a panel showing approximate percentage, battery
voltage and power source. Tap elsewhere to close. It does not report charger
current, charging completion, or an electrically measured charging state.

For a wall charger or power bank, tap `WALL CHARGER: ON` in that panel. This uses
the saved USB source override and prevents automatic inactivity sleep, keeping
Wi-Fi/Bluetooth and OTA available. Tap the button again after unplugging to return
to AUTO and normal battery sleep. This setting persists through restarts; leaving
it enabled after unplugging prevents sleep and misclassifies runtime logs.

A live laptop USB host also prevents automatic sleep immediately, before source
debounce completes. USB without host data (including wall chargers and some
suspended laptops) cannot be detected automatically. Connecting such a charger to
an already deeply sleeping unit does not wake it: move the pedals or press Reset,
then select wall-charger mode. Fully automatic charger attachment/removal and
wake detection require an additional hardware signal; no such wire was added.
The diagnostic `SLEEP NOW` command still explicitly overrides normal idle policy.
`BATTERY PANEL` opens the panel through the authenticated control channel.

## Automatic charging screen (Gym firmware r32)

When the power source is USB and no workout is inferred, the large battery panel
appears automatically. Watch measurement subscriptions, Demo Mode, or real ride
turns within the last 30 minutes select the workout dashboard instead. Thus short
pedalling breaks or Bluetooth dropouts do not replace the ride display. A new
workout closes any previously open battery panel. The USB badge and percentage
remain visible on the dashboard. The Watch does not send explicit workout start/
end messages, so this is an activity heuristic, not synchronized workout state.

Tapping elsewhere explicitly dismisses the large battery panel until the power
or inferred-workout state changes; tapping the battery badge can still open it
manually for inspection or the wall-charger toggle. Battery state/keep-awake
rules are unchanged, including the manual source declaration for wall chargers.
No ride counters or charge-history fields are changed by display switching.

## Validation limits

On the originating S3 installation, a counted ten-turn test yielded ten accepted
closures, Watch cadence followed faster pedalling and returned to zero, and the
Watch subscribed to the new power characteristic and displayed zero at rest.
The metric toggle was physically confirmed. The r18 build added
[ride totals and virtual wheel data](../device_profiles/gym/RIDE_METRICS.md).
Distance defaults to a provisional 5 metres per full crank revolution and must
be calibrated for each bike. Bluetooth wheel circumference is fixed at2100mm;
set that value on the receiving device if offered. Virtual travel and estimated
mechanical work are not outdoor distance or metabolic calories.

Offline tests exercise packet bytes,
the power model, stop timeout, calibration, title encoding, persistence and storage
protection. These observations do not establish watt accuracy or qualify another
bike/controller. Physical Desktop/Gym purpose-swap testing remains outstanding.

### Battery and sleep validation

Gym r28 was installed on the originating S3 over paired Wi-Fi. The battery ADC
returned a plausible voltage, the display remained near 30 FPS, laptop USB was
correctly classified and excluded from battery-use time, and CSV export was
retrieved and parsed over Wi-Fi. Earlier sleep builds physically woke from the
pedal and a battery-only physical off/on cleared the ride. The latest fresh-ride
on sleep-wake policy is covered by host tests; the 30-minute expiry was tested
with the same sleep path via a manual command rather than a 30-minute live wait.

Battery-history host tests cover USB exclusion, full-charge anchors, mixed
awake/sleep accounting, projection gates, rejection of rising/invalid voltage,
persistence-compatible history state and bounded Wi-Fi export/rotation handling.
No full battery discharge, long-duration sleep drain or active-workout Watch
reconnection after deep sleep has been measured. Runtime projections remain
voltage-based approximations; the charger LED, not the percentage, confirms full.

### Reconnection and battery-screen validation

The originating r30 S3 remained connected through a three-minute stationary
break, and subsequent Watch/display distance increments agreed within rounding.
A deliberate Watch Bluetooth-off test triggered one successful advertising
restart; the Watch reconnected automatically when Bluetooth was enabled again,
with both sensor subscriptions active and local ride totals preserved. Distance
ridden while disconnected was not recovered in the Watch workout. CSC transmits
cumulative virtual-wheel counts, not a command to overwrite Apple's workout total;
matching increments with a fixed gap do not call for wheel-size recalibration.
This test does not guarantee that every future Watch disconnect will recover.

The r31 battery panel was physically confirmed. The installed r32 build reported
USB power, an automatically visible battery panel, no active workout indication,
and healthy display/storage/radio status. Workout/idle display transitions, manual
overrides, pause-window boundaries and formatting are covered by host tests.
Full charging state, wall-charger removal and an explicit Watch workout-end
signal are not exposed by this hardware/protocol. No new battery-capacity or
long-duration sleep-current measurement is claimed.
