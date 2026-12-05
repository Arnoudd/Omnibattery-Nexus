"""Connection and reconfigure flow for a local Solis Nexus Modbus TCP inverter."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.data_entry_flow import FlowResult

from ..const import CONF_SLAVE_ID, DEFAULT_SLAVE_ID
from .setup import DriverSetup, SetupContext

_LOGGER = logging.getLogger(__name__)
STEP_CONNECTION = "battery_connection_solis_nexus"
STEP_RECONFIGURE = "reconfigure_battery_solis_nexus"

async def _probe(host: str, port: int, slave_id: int) -> bool:
    from .solis_nexus import SolisNexusDriver
    return await SolisNexusDriver.probe(host, port, slave_id)

def _schema(current: dict, battery_num: int, *, reconfigure: bool):
    return vol.Schema({
        vol.Required(CONF_NAME, default=current.get(CONF_NAME, f"Zonneplan Nexus {battery_num}")): str,
        vol.Required(CONF_HOST, default=current.get(CONF_HOST, "") if reconfigure else ""): str,
        vol.Optional(CONF_PORT, default=current.get(CONF_PORT, 502)): int,
        vol.Required(CONF_SLAVE_ID, default=current.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)):
            vol.All(vol.Coerce(int), vol.Range(min=1, max=247)),
    })

async def _connection(flow, user_input: dict[str, Any] | None, ctx: SetupContext) -> FlowResult | dict:
    current = ctx.battery or {}
    options = ctx.kind.value == "options"
    battery_num = flow.battery_index + 1
    errors = {}
    if user_input is not None:
        host = user_input[CONF_HOST]
        port = int(user_input.get(CONF_PORT, 502))
        slave = int(user_input.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID))
        if await _probe(host, port, slave):
            return {CONF_NAME: user_input[CONF_NAME], CONF_HOST: host,
                    CONF_PORT: port, CONF_SLAVE_ID: slave, "brand": "solis_nexus"}
        errors["base"] = "cannot_connect_solis_nexus"
    return flow.async_show_form(
        step_id=STEP_CONNECTION,
        data_schema=_schema(current, battery_num, reconfigure=options),
        errors=errors,
        description_placeholders={"battery_num": str(battery_num)},
    )

async def _reconfigure(flow, user_input: dict[str, Any] | None, ctx: SetupContext) -> FlowResult | dict:
    current = ctx.battery or {}
    battery_num = flow.battery_index + 1
    errors = {}
    if user_input is not None:
        host = user_input[CONF_HOST]
        port = int(user_input.get(CONF_PORT, 502))
        slave = int(user_input.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID))
        if not await _probe(host, port, slave):
            errors["base"] = "cannot_connect_solis_nexus"
        else:
            old_host, old_port = current.get(CONF_HOST), current.get(CONF_PORT)
            if old_host and old_port and (old_host != host or int(old_port) != port):
                flow._migrate_battery_registry_ids(ctx.entry, old_host, old_port, host, port)
            return {CONF_NAME: user_input[CONF_NAME], CONF_HOST: host,
                    CONF_PORT: port, CONF_SLAVE_ID: slave, "brand": "solis_nexus"}
    return flow.async_show_form(
        step_id=STEP_RECONFIGURE,
        data_schema=_schema(current, battery_num, reconfigure=True),
        errors=errors,
        description_placeholders={"battery_num": str(battery_num)},
    )

class _SolisNexusSetup(DriverSetup):
    async def reprobe(self, hass: Any, battery_config: dict, host: str) -> bool:
        return await _probe(host, int(battery_config.get(CONF_PORT, 502)),
                            int(battery_config.get(CONF_SLAVE_ID, DEFAULT_SLAVE_ID)))
    def power_ceilings(self, battery_data: dict) -> tuple[int, int]:
        return 10000, 10000

SOLIS_NEXUS_SETUP = _SolisNexusSetup(
    steps={STEP_CONNECTION: _connection, STEP_RECONFIGURE: _reconfigure},
    entry_step=STEP_CONNECTION,
    reconfigure_entry_step=STEP_RECONFIGURE,
)
