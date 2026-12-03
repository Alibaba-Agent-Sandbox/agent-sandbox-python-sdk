"""Exercise a disposable preview Volume against a real Team and an existing OSS bucket.

Set SDK_ACCEPTANCE_READ_TEAM_ID, SDK_ACCEPTANCE_OSS_BUCKET and its SDK_ACCEPTANCE_OSS_ENDPOINT.
Only the new Volume configuration changes. The test leaves bucket contents alone.
"""

import argparse
import asyncio
import inspect
import json
import os
import uuid

from agent_sandbox_sdk import AgentSandbox, CloudApiError


async def resolve(result):
    return await result if inspect.isawaitable(result) else result


async def exercise(endpoint, direction):
    client = AgentSandbox(endpoint=endpoint, request_timeout=20)
    volume = client.AsyncVolume if direction == "async" else client.Volume
    team = os.environ["SDK_ACCEPTANCE_READ_TEAM_ID"]
    bucket = os.environ["SDK_ACCEPTANCE_OSS_BUCKET"]
    name = "sdkreview-" + uuid.uuid4().hex[:16]
    config = {"bucket_name": bucket, "bucket_path": "/input/", "read_only": True,
              "endpoint": os.environ["SDK_ACCEPTANCE_OSS_ENDPOINT"]}
    changed = {**config, "bucket_path": "/output/"}

    def record(method, effect, http):
        print(json.dumps({"direction": direction, "method": method, "effect": effect, "http": http}), flush=True)

    async def matches():
        page = volume.list(team_id=team, volume_name=name, max_results=20)
        found = []
        while page.has_next:
            found.extend(item for item in await resolve(page.next_items())
                         if item.team_id == team and item.volume_name == name)
        return found, page.last_metadata.status_code

    async def wait_for_listing(expected_ids):
        for delay in (0, 1, 2, 4, 8, 12):
            if delay:
                await asyncio.sleep(delay)
            items, status = await matches()
            if [item.volume_id for item in items] == expected_ids:
                return items, status
        raise AssertionError("the filtered Volume listing did not reflect the observed write")

    def check(item, expected_config):
        assert isinstance(item.volume_id, str) and item.volume_id
        assert (item.team_id, item.volume_name, item.storage_class) == (team, name, "OSS")
        actual = item.oss_volume_config
        assert actual.bucket_name == bucket and actual.read_only is True and actual.endpoint == config["endpoint"]
        assert actual.bucket_path == expected_config["bucket_path"]

    found, _ = await matches()
    assert not found, "test Volume name is already present"
    identity = None
    rejected = False
    try:
        try:
            created = await resolve(volume.create(name, team_id=team, oss_volume_config=config))
        except CloudApiError as error:
            rejected = isinstance(error.status_code, int) and 400 <= error.status_code < 500
            raise
        item = created.volume
        if item.team_id == team and item.volume_name == name and isinstance(item.volume_id, str) and item.volume_id:
            identity = item.volume_id
        check(created.volume, config)
        record("Volume.create", "created_with_identity_and_configuration", created.api_metadata.status_code)
        found, status = await wait_for_listing([identity])
        check(found[0], config)
        record("Volume.list", "filtered_page_contains_owned_id", status)
        queried = await resolve(volume.get_info(identity, team_id=team))
        check(queried.volume, config)
        assert queried.volume.volume_id == identity
        record("Volume.get_info", "identity_and_initial_configuration_match", queried.api_metadata.status_code)
        updated = await resolve(volume.update(identity, team_id=team, oss_volume_config=changed))
        check(updated.volume, changed)
        assert updated.volume.volume_id == identity
        verified = await resolve(volume.get_info(identity, team_id=team))
        check(verified.volume, changed)
        assert verified.volume.volume_id == identity
        record("Volume.update", "changed_path_independently_read_back", updated.api_metadata.status_code)
    finally:
        # A create may have committed even when the SDK could not decode its response.
        # Locate only the unique new configuration before deleting anything.
        if identity is None and not rejected:
            for delay in (0, 1, 2, 4, 8, 12):
                if delay:
                    await asyncio.sleep(delay)
                found, _ = await matches()
                if found:
                    assert len(found) == 1 and found[0].oss_volume_config.bucket_name == bucket
                    identity = found[0].volume_id
                    break
            if not isinstance(identity, str) or not identity:
                raise RuntimeError("Volume create outcome and cleanup could not be confirmed")
        if identity:
            owned = (await resolve(volume.get_info(identity, team_id=team))).volume
            assert (owned.volume_id, owned.team_id, owned.volume_name) == (identity, team, name)
            assert owned.oss_volume_config.bucket_name == bucket
            deleted = await resolve(volume.delete(identity, team_id=team))
            for delay in (0, 1, 2, 4, 8, 12):
                if delay:
                    await asyncio.sleep(delay)
                try:
                    await resolve(volume.get_info(identity, team_id=team))
                except CloudApiError as error:
                    if error.status_code != 404 or error.code != "VolumeNotFound":
                        raise
                    break
            else:
                raise AssertionError("deleted Volume is still visible")
            await wait_for_listing([])
            record("Volume.delete", "detail_is_VolumeNotFound_and_filtered_list_is_empty",
                   deleted.api_metadata.status_code)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--direction", choices=["sync", "async"], required=True)
    options = parser.parse_args()
    if not __debug__:
        parser.error("run without Python optimization so assertions are enabled")
    asyncio.run(exercise(options.endpoint, options.direction))
