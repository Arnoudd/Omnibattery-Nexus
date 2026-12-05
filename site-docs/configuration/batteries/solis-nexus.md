# Zonneplan Nexus (Solis S6-EH3P10K-H-ZP)

Omnibattery controls the Zonneplan Nexus directly through the Solis inverter's local Modbus TCP interface. When using this driver, Omnibattery takes over battery dispatch: do not leave Zonneplan Powerplay or another controller issuing competing charge/discharge commands.

## Before you start

- Confirm that your inverter is the **Solis S6-EH3P10K-H-ZP** used with the Zonneplan Nexus.
- Enable the inverter's local Modbus TCP interface and confirm Home Assistant can reach its IP address on TCP port `502`.
- Check the Modbus slave ID configured on the inverter (commonly `1`).
- Give the inverter a stable local IP address.
- Ensure no other Modbus client is simultaneously writing control registers.
- Make a Home Assistant backup before changing battery control ownership.

## Add the battery

1. Open **Settings → Devices & services → Add integration** and select **Omnibattery**.
2. Select **Zonneplan Nexus (Solis)** as the battery brand.
3. Enter a name, inverter IP address, Modbus TCP port and slave ID.
4. Complete the common maximum/minimum SOC and power limits.

The driver probes input register `33139` (battery SOC) to verify connectivity. It does not need Zonneplan cloud credentials.

## Control ownership

Omnibattery sends signed power targets using the Solis RC force registers. Positive targets mean charge; negative targets mean discharge; zero releases the RC force mode. The driver uses a 10 W command step and a one-minute RC timeout for non-zero commands.

**Important:** releasing force mode at zero is not the same as proving that the inverter remains idle. The inverter may return to its configured operating mode. Confirm this behaviour on your hardware and ensure Powerplay is no longer issuing commands before enabling automatic control.

## Telemetry

The driver exposes battery SOC and power, battery voltage/current, BMS voltage/current and charge/discharge current limits, SOH, grid and inverter active power, minimum cell temperature and the integration's `internal_temperature` metric.

The BMS current limits are used as live charge/discharge ceilings. Battery power is signed using the inverter's current-direction register. The current-direction register is an internal dependency, not a separate entity.

The previous PR mapped several adjacent load registers as overlapping 32-bit values. Those unverified load-power entities are intentionally not exposed until their actual widths and signedness are confirmed.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Connection test fails | IP address, TCP port 502, slave ID, Modbus TCP enablement and network reachability |
| Battery power has the wrong sign | Confirm the direction register's 0=charging / 1=discharging semantics on your firmware |
| A command is accepted but power does not change | Check control ownership, Powerplay, inverter operating mode, BMS current limits and RC timeout |
| Zero target does not leave the battery idle | The inverter may resume its native work mode after RC force mode is released; verify the fallback behaviour |

## Hardware validation still required

The driver implementation follows the register map and write order used by the existing Solis Modbus integration. Before relying on unattended automatic control, validate charge, discharge and zero/idle commands on the actual inverter and compare commanded power with measured battery power and SOC. In particular, verify the inverter's behaviour after force mode `0` and confirm no Zonneplan dongle or Powerplay process overwrites registers `43135`, `43136` or `43129`.
