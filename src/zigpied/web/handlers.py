
async def repl_console(request, websocket, console):
    await websocket.prepare(request)

    async for message in websocket:
        if message.type == 0x001: # text
            result = console.run(message.data)
            if len(result) > 0:
                await websocket.send_str(result)
        elif message.type >= 0x100: # error or closing/closed
            error = websocket.exception()
            if error is not None: raise error
            else: break

async def permit_join(request, response, controller):
    await controller.permit(60)
    response.set_status(200)

async def list_devices(request, response, controller):
    from json import dumps
    from datetime import datetime

    devices = []
    for device in controller.devices.values():
        devices.append({
            'id':           int(device.manufacturer_id),
            'address':      str(device.ieee),
            'model':        str(device.model),
            'manufacturer': str(device.manufacturer),
            'last_seen': datetime.fromtimestamp(device.last_seen).strftime('%Y-%m-%dT%H:%M:%S'),
        })

    response.set_status(200)
    response.content_type = 'application/json'
    response.text = dumps(devices)

async def device_inputs(request, response, controller):
    from json import dumps
    from zigpy.types import EUI64

    try:
        ieee = EUI64.convert(request.match_info['ieee'])
        device = controller.get_device(ieee=ieee)
    except:
        response.set_status(404)
        return

    inputs = []
    for endpoint_id, endpoint in getattr(device, 'endpoints', {}).items():
        for cluster_id, cluster in getattr(endpoint, 'in_clusters', {}).items():
            attributes = []
            missing = object()

            for attribute in cluster.AttributeDefs:
                value = cluster.get(attribute.name, missing)
                if value is not missing:
                    attributes.append({
                        'name': cluster.ep_attribute + '.' + attribute.name,
                        'value': value,
                    })

            inputs.append({
                'endpoint': int(endpoint_id),
                'cluster': int(cluster_id),
                'attributes': attributes,
            })

    response.set_status(200)
    response.content_type = 'application/json'
    response.text = dumps(inputs)

async def device_bindings(request, response, controller):
    from json import dumps
    from zigpy.zdo.types import Status
    from zigpy.types import EUI64

    try:
        ieee = EUI64.convert(request.match_info['ieee'])
        device = controller.get_device(ieee=ieee)
    except:
        response.set_status(404)
        return

    index = 0
    bindings = []

    while True:
        status, total, offset, page = await device.zdo.Mgmt_Bind_req(index)
        if status != Status.SUCCESS:
            response.set_status(500)
            return

        next_index = int(offset) + len(page)
        bindings.extend(page)

        if next_index >= int(total):
            break # request read last page
        if next_index <= index:
            break # request made no progress

        index = next_index

    result = []
    for binding in bindings:
        cluster = binding.ClusterId
        source = binding.SrcEndpoint
        destination = binding.DstAddress

        if destination.addrmode == 0x03: target = {
            'type': 'endpoint',
            'address': str(destination.ieee),
            'endpoint': int(destination.endpoint),
        }
        else: target = {
            'type': 'group',
            'address': int(destination.nwk),
        }

        result.append({
            'source': {
                'endpoint': int(source),
                'cluster': int(cluster),
            },
            'target': target,
        })

    response.set_status(200)
    response.content_type = 'application/json'
    response.text = dumps(result)

async def query_metrics(request, response, repository):
    from json import dumps
    from datetime import datetime

    address = request.rel_url.query.get('address', None)
    metric  = request.rel_url.query.get('metric',  None)
    after   = request.rel_url.query.get('after',   None)
    before  = request.rel_url.query.get('before',  None)

    try:
        if after:  after  = datetime.strptime(after,  '%Y-%m-%dT%H:%M:%S').timestamp()
        if before: before = datetime.strptime(before, '%Y-%m-%dT%H:%M:%S').timestamp()
    except:
        response.set_status(400)
        await response.prepare(request)
        await response.write_eof()
        return

    response.set_status(200)
    response.content_type = 'application/json'
    response.enable_chunked_encoding()

    await response.prepare(request)
    await response.write(b'[')

    separator = iter([b'', b','])

    for log in repository.query(address, metric, after, before):
        metric = dumps({
            'address': str(log.address),
            'metric':  str(log.metric),
            'value':   float(log.value),
            'timestamp': datetime.fromtimestamp(log.timestamp).strftime('%Y-%m-%dT%H:%M:%S'),
        })

        await response.write(next(separator, b','))
        await response.write(metric.encode('utf-8'))

    await response.write(b']')
    await response.write_eof()

async def stop_signal(request, response, event):
    event.set()
    response.set_status(200)
