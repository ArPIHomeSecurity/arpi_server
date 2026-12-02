# pylint: disable=raise-missing-from
import os
from typing import Annotated

from fastmcp import Context, FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

from mcp_server.elicitation import get_guard_input, request_guard_input, uses_guard_elicitation
from mcp_server.errors import ToolChangesNotAllowed, ToolObjectNotFound
from monitor.database import get_database_session
from server.services.area import AreaService
from server.services.base import _UNSET, ConfigChangesNotAllowed, ObjectNotChanged, ObjectNotFound
from server.services.sensor import ChannelConflictError, SensorService
from server.services.zone import ZoneService
from utils.models import ChannelTypes, Sensor, SensorContactTypes, SensorEOLCount

sensor_mcp = FastMCP("ArPI - sensor service")


@sensor_mcp.resource(
    uri="sensors://list/{alerting_only}",
    name="all",
    mime_type="application/json",
)
def get_sensors(alerting_only: bool):
    """
    Retrieve all existing sensors.
    """
    sensor_service = SensorService(get_database_session())
    return [sensor.serialized for sensor in sensor_service.get_sensors(alerting=alerting_only)]


@sensor_mcp.tool(
    name="get_all_sensors",
)
def get_sensors_tool(alerting_only: bool = False):
    """
    Tool to retrieve all existing sensors.
    """
    try:
        sensor_service = SensorService(get_database_session())
        return [sensor.serialized for sensor in sensor_service.get_sensors(alerting=alerting_only)]
    except ObjectNotFound:
        raise ToolError("No sensors found")


@sensor_mcp.resource(
    uri="sensors://{sensor_id}",
    name="sensor_by_id",
    mime_type="application/json",
)
def get_sensor(sensor_id: int):
    """
    Retrieve a specific sensor by ID.
    """
    try:
        sensor_service = SensorService(get_database_session())
        sensor = sensor_service.get_sensor(sensor_id)
        return sensor.serialized if sensor else None
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")


@sensor_mcp.tool(
    name="get_sensor_by_id",
)
def get_sensor_tool(sensor_id: int):
    """
    Tool to retrieve a specific sensor by ID.

    Args:
        sensor_id: The ID of the sensor to retrieve
    """
    try:
        sensor_service = SensorService(get_database_session())
        sensor = sensor_service.get_sensor(sensor_id)
        return sensor.serialized if sensor else None
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")


@sensor_mcp.resource(
    uri="channels://list",
    name="channel_mappings",
    mime_type="application/json",
)
def get_channel_mappings():
    """
    Retrieve mapping of channel names to their IDs.
    """
    channel_count = os.environ["INPUT_NUMBER"]
    return [{"name": f"CH{i + 1:02}", "id": i} for i in range(int(channel_count))]


@sensor_mcp.tool(
    name="get_channel_mappings",
)
def get_channel_mappings_tool():
    """
    Tool to retrieve mapping of channel names to their IDs.
    """
    channel_count = os.environ["INPUT_NUMBER"]
    return [{"name": f"CH{i + 1:02}", "id": i} for i in range(int(channel_count))]


@sensor_mcp.resource(
    uri="sensorTypes://list",
    name="sensor_type_mappings",
    mime_type="application/json",
)
def get_sensor_type_mappings():
    """
    Retrieve mapping of sensor type names to their IDs.
    """
    sensor_service = SensorService(get_database_session())
    return {sensor_type.name: sensor_type.id for sensor_type in sensor_service.get_sensor_types()}


@sensor_mcp.tool(
    name="get_sensor_type_mappings",
)
def get_sensor_type_mappings_tool():
    """
    Tool to retrieve mapping of sensor type names to their IDs.
    """
    try:
        sensor_service = SensorService(get_database_session())
        return {
            sensor_type.name: sensor_type.id for sensor_type in sensor_service.get_sensor_types()
        }
    except ObjectNotFound:
        raise ToolError("No sensor types found")


@sensor_mcp.resource(
    uri="channelTypes://list",
    name="channel_type_names",
    mime_type="application/json",
)
def get_channel_type_names():
    """
    Retrieve list of channel type names.
    """
    return [
        f"Name: {channel_type.name} - value: {channel_type.value}" for channel_type in ChannelTypes
    ]


@sensor_mcp.resource(
    uri="sensorContactTypes://list",
    name="sensor_contact_type_names",
    mime_type="application/json",
)
def get_sensor_contact_type_names():
    """
    Retrieve list of sensor contact type names.
    """
    return [
        f"Name: {sensor_contact_type.name} - value: {sensor_contact_type.value}"
        for sensor_contact_type in SensorContactTypes
    ]


@sensor_mcp.resource(
    uri="sensorEOLCounts://list",
    name="sensor_eol_count_names",
    mime_type="application/json",
)
def get_sensor_eol_count_names():
    """
    Retrieve list of sensor end-of-line count names.
    """
    return [
        f"Name: {sensor_eol_count.name} - value: {sensor_eol_count.value}"
        for sensor_eol_count in SensorEOLCount
    ]


@sensor_mcp.tool(
    name="create",
)
async def create_sensor(
    ctx: Context,
    name: Annotated[
        str, Field(description="The name of the sensor", max_length=Sensor.NAME_LENGTH)
    ],
    description: Annotated[str, "Optional description of the sensor"] = "",
    enabled: Annotated[
        bool, "Whether the sensor is enabled and can participate in monitoring"
    ] = True,
    silent_alert: Annotated[bool, "Whether the sensor has silent alerts enabled"] = False,
    monitor_period: Annotated[
        int | None, Field(description="Monitoring period for the sensor in seconds", gt=0)
    ] = None,
    monitor_threshold: Annotated[
        int | None,
        Field(description="Monitoring threshold for the sensor in percent", gt=0, le=100),
    ] = None,
    channel_type: Annotated[ChannelTypes, "The channel type of the sensor"] = ChannelTypes.BASIC,
    sensor_contact_type: Annotated[
        SensorContactTypes, "The contact type of the sensor"
    ] = SensorContactTypes.NO,
    sensor_eol_count: Annotated[
        SensorEOLCount, "The end-of-line count of the sensor"
    ] = SensorEOLCount.SINGLE,
    area_id: Annotated[
        int | None, "The ID of the area where the sensor is located (elicited if not provided)"
    ] = None,
    zone_id: Annotated[
        int | None, "The ID of the zone where the sensor is located (elicited if not provided)"
    ] = None,
    sensor_type_id: Annotated[
        int | None, "The ID of the sensor type (elicited if not provided)"
    ] = None,
    channel: Annotated[
        int | None, "The channel number the sensor is connected to (elicited if not provided)"
    ] = None,
):
    """
    Create a new sensor in the database.

    Args:
        name: The name of the sensor
        description: Optional description of the sensor
        enabled: Whether the sensor is enabled
        silent_alert: Whether the sensor has silent alerts enabled
        monitor_period: Monitoring period for the sensor in seconds
        monitor_threshold: Monitoring threshold for the sensor in percent
        channel_type: The channel type of the sensor
        sensor_contact_type: The contact type of the sensor
        sensor_eol_count: The end-of-line count of the sensor

        area_id: The ID of the area where the sensor is located (will be elicited if not provided)
        zone_id: The ID of the zone where the sensor is located (will be elicited if not provided)
        sensor_type_id: The ID of the sensor type (will be elicited if not provided)
        channel: The channel number the sensor is connected to (will be elicited if not provided)
    """
    if uses_guard_elicitation(ctx):
        configuration = get_guard_input(ctx, "sensor_configuration")
        missing_properties = {}

        if area_id is None:
            areas = AreaService(get_database_session()).get_areas()
            missing_properties["area_id"] = {
                "type": "integer",
                "oneOf": [{"const": area.id, "title": area.name} for area in areas],
            }
        if zone_id is None:
            zones = ZoneService(get_database_session()).get_zones()
            missing_properties["zone_id"] = {
                "type": "integer",
                "oneOf": [{"const": zone.id, "title": zone.name} for zone in zones],
            }
        if sensor_type_id is None:
            sensor_types = SensorService(get_database_session()).get_sensor_types()
            missing_properties["sensor_type_id"] = {
                "type": "integer",
                "oneOf": [
                    {"const": sensor_type.id, "title": sensor_type.name}
                    for sensor_type in sensor_types
                ],
            }
        if channel is None:
            missing_properties["channel"] = {
                "type": "integer",
                "oneOf": [
                    {"const": channel_id, "title": f"CH{channel_id + 1:02}"}
                    for channel_id in range(int(os.environ["INPUT_NUMBER"]))
                ],
            }

        if missing_properties and configuration is None:
            return request_guard_input(
                "sensor_configuration",
                "Provide the missing sensor configuration.",
                missing_properties,
            )
        if configuration is not None:
            area_id = area_id if area_id is not None else configuration.get("area_id")
            zone_id = zone_id if zone_id is not None else configuration.get("zone_id")
            sensor_type_id = (
                sensor_type_id
                if sensor_type_id is not None
                else configuration.get("sensor_type_id")
            )
            channel = channel if channel is not None else configuration.get("channel")
    else:
        if area_id is None:
            area_service = AreaService(get_database_session())
            result = await ctx.elicit(
                "Which area is the sensor located in?",
                response_type=[f"{area.name} ({area.id})" for area in area_service.get_areas()],
            )
            if result.action == "accept":
                area_id = int(result.data.split("(")[-1].rstrip(")"))

        if zone_id is None:
            zone_service = ZoneService(get_database_session())
            result = await ctx.elicit(
                "Which zone is the sensor located in?",
                response_type=[f"{zone.name} ({zone.id})" for zone in zone_service.get_zones()],
            )
            if result.action == "accept":
                zone_id = int(result.data.split("(")[-1].rstrip(")"))

        if sensor_type_id is None:
            sensor_service = SensorService(get_database_session())
            result = await ctx.elicit(
                "What type of sensor is this?",
                response_type=[
                    f"{sensor_type.name} ({sensor_type.id})"
                    for sensor_type in sensor_service.get_sensor_types()
                ],
            )
            if result.action == "accept":
                sensor_type_id = int(result.data.split("(")[-1].rstrip(")"))

        if channel is None:
            result = await ctx.elicit(
                "Which channel is the sensor connected to?",
                response_type=[
                    f"CH{i + 1:02} ({i})" for i in range(int(os.environ["INPUT_NUMBER"]))
                ],
            )
            if result.action == "accept":
                channel = int(result.data.split("(")[-1].rstrip(")"))

    if area_id is None or zone_id is None or sensor_type_id is None or channel is None:
        raise ToolError("Missing required information to create sensor")

    try:
        db_session = get_database_session()
        new_sensor = SensorService(db_session).create_sensor(
            channel=channel,
            sensor_type_id=sensor_type_id,
            area_id=area_id,
            name=name,
            zone_id=zone_id,
            description=description,
            enabled=enabled,
            silent_alert=silent_alert,
            monitor_period=monitor_period,
            monitor_threshold=monitor_threshold,
            channel_type=channel_type,
            sensor_contact_type=sensor_contact_type,
            sensor_eol_count=sensor_eol_count,
        )
        return new_sensor.serialized
    except ConfigChangesNotAllowed:
        raise ToolChangesNotAllowed()
    except ChannelConflictError:
        raise ToolError("Channel conflict with existing sensors")
    except AssertionError as e:
        raise ToolError(str(e))


@sensor_mcp.tool(
    name="update",
)
def update_sensor(
    sensor_id,
    name: Annotated[
        str | None, Field(description="The new name of the sensor", max_length=Sensor.NAME_LENGTH)
    ] = _UNSET,
    description: Annotated[
        str | None, Field(description="The new description of the sensor")
    ] = _UNSET,
    channel: Annotated[
        int | None, Field(description="The new channel number for the sensor")
    ] = _UNSET,
    channel_type: Annotated[
        str | None, Field(description="The new channel type of the sensor")
    ] = _UNSET,
    sensor_contact_type: Annotated[
        str | None, Field(description="The new contact type of the sensor")
    ] = _UNSET,
    sensor_eol_count: Annotated[
        int | None, Field(description="The new end-of-line count of the sensor")
    ] = _UNSET,
    enabled: Annotated[bool | None, Field(description="Whether the sensor is enabled")] = _UNSET,
    zone_id: Annotated[
        int | None, Field(description="The new zone ID where the sensor is located")
    ] = _UNSET,
    area_id: Annotated[
        int | None, Field(description="The new area ID where the sensor is located")
    ] = _UNSET,
    type_id: Annotated[int | None, Field(description="The new type ID of the sensor")] = _UNSET,
    ui_hidden: Annotated[
        bool | None, Field(description="Whether the sensor is hidden in the UI")
    ] = _UNSET,
    monitor_period: Annotated[
        int | None, Field(description="The new monitoring period for the sensor in seconds", gt=0)
    ] = _UNSET,
    monitor_threshold: Annotated[
        int | None,
        Field(description="The new monitoring threshold for the sensor in percent", gt=0, le=100),
    ] = _UNSET,
    silent_alert: Annotated[
        bool | None, Field(description="Whether the sensor has silent alerts enabled")
    ] = _UNSET,
):
    """
    Update an existing sensor in the database.
    Attributes we don't want to update can be left as None.

    Args:
        sensor_id: The ID of the sensor to update
        name: The new name of the sensor
        description: The new description of the sensor
        channel: The new channel number for the sensor
        channel_type: The new channel type of the sensor
        sensor_contact_type: The new contact type of the sensor
        sensor_eol_count: The new end-of-line count of the sensor
        enabled: Whether the sensor is enabled
        zone_id: The new zone ID where the sensor is located
        area_id: The new area ID where the sensor is located
        type_id: The new type ID of the sensor
        ui_hidden: Whether the sensor is hidden in the UI
        monitor_period: The new monitoring period for the sensor in seconds
        monitor_threshold: The new monitoring threshold for the sensor in percent
        silent_alert: Whether the sensor has silent alerts enabled
    """
    sensor_data = {}
    params = {
        "name": name,
        "description": description,
        "channel": channel,
        "channel_type": channel_type,
        "sensor_contact_type": sensor_contact_type,
        "sensor_eol_count": sensor_eol_count,
        "zone_id": zone_id,
        "area_id": area_id,
        "type_id": type_id,
        "enabled": enabled,
        "ui_hidden": ui_hidden,
        "monitor_period": monitor_period,
        "monitor_threshold": monitor_threshold,
        "silent_alert": silent_alert,
    }

    for key, value in params.items():
        if value is not _UNSET:
            sensor_data[key] = value

    try:
        db_session = get_database_session()
        updated_sensor = SensorService(db_session).update_sensor(sensor_id=sensor_id, **sensor_data)
        return updated_sensor.serialized
    except ConfigChangesNotAllowed:
        raise ToolChangesNotAllowed()
    except ObjectNotChanged:
        raise ToolError("No changes made to the sensor")
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")
    except ChannelConflictError:
        raise ToolError("Channel conflict with existing sensors")
    except AssertionError as e:
        raise ToolError(str(e))


@sensor_mcp.tool(
    name="disable_custom_sensitivity",
)
def disable_sensor_custom_sensitivity(sensor_id: int):
    """
    Disable custom sensitivity settings for a specific sensor.

    Args:
        sensor_id: ID of the sensor to disable custom sensitivity for
    """
    sensor_data = {
        "monitor_period": None,
        "monitor_threshold": 100,
    }

    try:
        db_session = get_database_session()
        updated_sensor = SensorService(db_session).update_sensor(sensor_id=sensor_id, **sensor_data)
        return updated_sensor.serialized
    except ConfigChangesNotAllowed:
        raise ToolChangesNotAllowed()
    except ObjectNotChanged:
        raise ToolError("No changes made to the sensor")
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")
    except ChannelConflictError:
        raise ToolError("Channel conflict with existing sensors")


@sensor_mcp.tool(
    name="delete",
)
def delete_sensor(sensor_id):
    """
    Delete a sensor from the database.
    """
    try:
        SensorService(get_database_session()).delete_sensor(sensor_id=sensor_id)
        return "Success"
    except ConfigChangesNotAllowed:
        raise ToolChangesNotAllowed()
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")


@sensor_mcp.tool(
    name="reset_reference",
)
def reset_sensor_reference(sensor_id=None):
    """
    Reset the reference value for a specific sensor or all sensors if no ID is provided.

    Args:
        sensor_id: ID of the sensor to reset reference for (if None, resets all sensors)
    """
    try:
        sensor_service = SensorService(get_database_session())
        return sensor_service.reset_references(sensor_id=sensor_id)
    except ConfigChangesNotAllowed:
        raise ToolChangesNotAllowed()
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")
    except ObjectNotChanged:
        raise ToolError("No changes made to the sensor(s)")


@sensor_mcp.tool(
    name="get_sensor_alert",
)
def get_sensor_alert(sensor_id=None) -> bool:
    """
    Get the alert status of a specific sensor or all sensors.

    Args:
        sensor_id: ID of the sensor to get alert status for (if None, gets alert status for all sensors)
    """
    try:
        sensor_service = SensorService(get_database_session())
        return sensor_service.get_sensor_alert(sensor_id=sensor_id)
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")


@sensor_mcp.tool(
    name="get_sensor_error",
)
def get_sensor_error(sensor_id=None) -> bool:
    """
    Get the error status of a specific sensor or all sensors.

    Args:
        sensor_id: ID of the sensor to get error status for (if None, gets error status for all sensors)
    """
    try:
        sensor_service = SensorService(get_database_session())
        return sensor_service.get_sensor_error(sensor_id=sensor_id)
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")


@sensor_mcp.tool(
    name="get_sensor_tamper",
)
def get_sensor_tamper(sensor_id=None) -> bool:
    """
    Get the tamper status of a specific sensor or all sensors.

    Args:
        sensor_id: ID of the sensor to get tamper status for (if None, gets tamper status for all sensors)
    """
    try:
        sensor_service = SensorService(get_database_session())
        return sensor_service.get_sensor_tamper(sensor_id=sensor_id)
    except ObjectNotFound:
        raise ToolObjectNotFound("Sensor")
